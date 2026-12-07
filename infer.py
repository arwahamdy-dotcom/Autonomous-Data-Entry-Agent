#!/usr/bin/env python3
"""Run the fine-tuned Qwen2.5-VL invoice extractor on one image or a folder.

The adapter directory must contain the PEFT adapter files (adapter_config.json
and adapter_model.safetensors). The base model is downloaded from Hugging Face.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import torch
from PIL import Image
from peft import PeftModel
from transformers import AutoProcessor, BitsAndBytesConfig, Qwen2_5_VLForConditionalGeneration

BASE_MODEL = "Qwen/Qwen2.5-VL-3B-Instruct"
PROMPT = (
    "Extract these fields from the invoice image and answer with JSON only: "
    "invoice_number, date, supplier, total. "
    "Preserve the original language and script for invoice_number, supplier, and total. "
    "Return the date in DD/MM/YYYY format using Western digits. "
    "Convert Arabic-Indic digits in dates when needed. "
    "Use null if a field is missing. Do not invent values."
)
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def load_model(adapter_dir: Path):
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for this 4-bit inference setup. Run on a CUDA GPU.")
    if not (adapter_dir / "adapter_config.json").is_file():
        raise FileNotFoundError(
            f"No adapter_config.json found in {adapter_dir}. "
            "Extract the Qwen adapter backup and point --adapter to qwen_invoice_lora_best."
        )

    processor = AutoProcessor.from_pretrained(
        BASE_MODEL, min_pixels=128 * 28 * 28, max_pixels=640 * 28 * 28
    )
    quant_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16,
    )
    base = Qwen2_5_VLForConditionalGeneration.from_pretrained(
        BASE_MODEL,
        quantization_config=quant_config,
        torch_dtype=torch.float16,
        device_map={"": 0},
        attn_implementation="sdpa",
    )
    model = PeftModel.from_pretrained(base, str(adapter_dir), is_trainable=False)
    model.eval()
    model.config.use_cache = True
    return model, processor


def extract_one(image_path: Path, model, processor):
    image = Image.open(image_path).convert("RGB")
    messages = [{
        "role": "user",
        "content": [
            {"type": "image", "image": image},
            {"type": "text", "text": PROMPT},
        ],
    }]
    prompt_text = processor.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    inputs = processor(text=[prompt_text], images=[image], return_tensors="pt").to("cuda")
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
        generated = model.generate(
            **inputs, max_new_tokens=128, do_sample=False, use_cache=True
        )
    generated_tokens = generated[:, inputs["input_ids"].shape[1]:]
    raw = processor.batch_decode(generated_tokens, skip_special_tokens=True)[0]
    match = re.search(r"\{.*\}", raw, flags=re.S)
    if not match:
        return {"invoice_number": None, "date": None, "supplier": None, "total": None}, raw, False
    try:
        parsed = json.loads(match.group(0))
    except json.JSONDecodeError:
        return {"invoice_number": None, "date": None, "supplier": None, "total": None}, raw, False

    result = {key: parsed.get(key) for key in ("invoice_number", "date", "supplier", "total")}
    return result, raw, True


def main():
    parser = argparse.ArgumentParser(description="Extract invoice fields with fine-tuned Qwen2.5-VL.")
    parser.add_argument("input", help="Path to one receipt/invoice image or a folder of images")
    parser.add_argument("--adapter", required=True, help="Path to qwen_invoice_lora_best adapter directory")
    parser.add_argument("--output", default="predictions.jsonl", help="Output JSONL path")
    args = parser.parse_args()

    input_path = Path(args.input)
    adapter_dir = Path(args.adapter)
    if input_path.is_file():
        images = [input_path]
    elif input_path.is_dir():
        images = sorted(p for p in input_path.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS)
    else:
        parser.error(f"Input path does not exist: {input_path}")
    if not images:
        parser.error("No supported images found in the input path.")

    model, processor = load_model(adapter_dir)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    failures = 0
    with output_path.open("w", encoding="utf-8") as output:
        for index, image_path in enumerate(images, 1):
            try:
                fields, raw, parsed = extract_one(image_path, model, processor)
                record = {"image": image_path.name, "parsed": parsed, "fields": fields, "raw_output": raw}
                if not parsed:
                    failures += 1
            except Exception as exc:
                failures += 1
                record = {
                    "image": image_path.name,
                    "parsed": False,
                    "fields": {"invoice_number": None, "date": None, "supplier": None, "total": None},
                    "error": f"{type(exc).__name__}: {exc}",
                }
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(f"[{index}/{len(images)}] {image_path.name}: {'OK' if record['parsed'] else 'NEEDS REVIEW'}")

    print(f"Saved {len(images)} predictions to {output_path} ({failures} need review).")
    return 1 if failures == len(images) else 0


if __name__ == "__main__":
    sys.exit(main())
