#!/usr/bin/env python3
"""Run the fine-tuned Qwen3-VL-8B invoice extractor on an image or folder.

The adapter must contain PEFT's adapter_config.json and adapter_model.safetensors.
The base model is downloaded from Hugging Face on first use. This script uses the
same prompt, image pixel budget, and 4-bit base-model loading setup as the Qwen3
fine-tuning notebook. A CUDA GPU is required.

Example:
    python infer_qwen3.py invoice.jpg --adapter ./qwen3vl8b_invoice_lora_best
    python infer_qwen3.py ./invoices --adapter ./qwen3vl8b_adapters --checkpoint best
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import torch
from PIL import Image, ImageOps

BASE_MODEL = "Qwen/Qwen3-VL-8B-Instruct"
FIELDS = ("invoice_number", "date", "supplier", "total")
MIN_PIXELS = 128 * 28 * 28
MAX_PIXELS = 256 * 28 * 28
PROMPT = (
    "Extract these fields from the invoice image and answer with JSON only: "
    "invoice_number, date, supplier, total. "
    "Preserve the original language and script for invoice_number, supplier, and total. "
    "Return date as DD/MM/YYYY using Western digits when a date is present. "
    "Use null if a field is missing. Do not invent values."
)
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
EMPTY_FIELDS = {field: None for field in FIELDS}


def resolve_adapter(adapter_arg: Path, checkpoint: str) -> Path:
    """Accept either a checkpoint directory or the extracted ZIP's parent folder."""
    if (adapter_arg / "adapter_config.json").is_file():
        adapter_dir = adapter_arg
    else:
        adapter_dir = adapter_arg / f"qwen3vl8b_invoice_lora_{checkpoint}"
    if not (adapter_dir / "adapter_config.json").is_file():
        raise FileNotFoundError(
            f"No adapter_config.json found. Checked: {adapter_dir}. "
            "Pass the checkpoint directory itself, or the extracted adapter ZIP root."
        )
    if not (adapter_dir / "adapter_model.safetensors").is_file():
        raise FileNotFoundError(f"No adapter_model.safetensors found in {adapter_dir}.")
    return adapter_dir


def load_model(adapter_dir: Path):
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for this 4-bit inference setup. Run on a CUDA GPU.")
    try:
        from peft import PeftModel
        from transformers import AutoProcessor, BitsAndBytesConfig, Qwen3VLForConditionalGeneration
    except ImportError as exc:
        raise RuntimeError(
            "Missing inference dependencies. Install a recent Transformers build, PEFT, "
            "bitsandbytes, and accelerate in a CUDA-enabled environment."
        ) from exc

    processor = AutoProcessor.from_pretrained(
        BASE_MODEL, min_pixels=MIN_PIXELS, max_pixels=MAX_PIXELS, trust_remote_code=True
    )
    quant_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16,
    )
    base = Qwen3VLForConditionalGeneration.from_pretrained(
        BASE_MODEL,
        quantization_config=quant_config,
        torch_dtype=torch.float16,
        device_map={"": 0},
        attn_implementation="sdpa",
        trust_remote_code=True,
    )
    model = PeftModel.from_pretrained(base, str(adapter_dir), is_trainable=False)
    model.eval()
    model.config.use_cache = True
    return model, processor


def parse_json_object(raw: str) -> tuple[dict[str, Any], bool]:
    """Parse a JSON object, tolerating surrounding explanatory text/fences."""
    match = re.search(r"\{.*\}", raw, flags=re.S)
    if not match:
        return EMPTY_FIELDS.copy(), False
    try:
        parsed = json.loads(match.group(0))
    except json.JSONDecodeError:
        return EMPTY_FIELDS.copy(), False
    if not isinstance(parsed, dict):
        return EMPTY_FIELDS.copy(), False
    return {field: parsed.get(field) for field in FIELDS}, True


def extract_one(image_path: Path, model, processor):
    with Image.open(image_path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    messages = [{
        "role": "user",
        "content": [
            {"type": "image"},
            {"type": "text", "text": PROMPT},
        ],
    }]
    prompt_text = processor.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    inputs = processor(text=[prompt_text], images=[image], return_tensors="pt").to("cuda:0")
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
        generated = model.generate(
            **inputs, max_new_tokens=160, do_sample=False, use_cache=True
        )
    generated_tokens = generated[:, inputs["input_ids"].shape[1]:]
    raw = processor.batch_decode(generated_tokens, skip_special_tokens=True)[0]
    fields, parsed = parse_json_object(raw)
    return fields, raw, parsed


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract invoice fields with the fine-tuned Qwen3-VL-8B model."
    )
    parser.add_argument("input", help="Path to one invoice image or a folder of images (non-recursive).")
    parser.add_argument(
        "--adapter", required=True,
        help="Checkpoint directory, or extracted adapter ZIP root containing best/last folders.",
    )
    parser.add_argument(
        "--checkpoint", choices=("best", "last"), default="best",
        help="Checkpoint to select when --adapter points to the ZIP's parent folder (default: best).",
    )
    parser.add_argument("--output", default="predictions_qwen3.jsonl", help="Output JSONL path.")
    args = parser.parse_args()

    input_path = Path(args.input).expanduser()
    adapter_root = Path(args.adapter).expanduser()
    if input_path.is_file():
        images = [input_path]
    elif input_path.is_dir():
        images = sorted(
            p for p in input_path.iterdir()
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        )
    else:
        parser.error(f"Input path does not exist: {input_path}")
    if not images:
        parser.error("No supported images found in the input path.")

    try:
        adapter_dir = resolve_adapter(adapter_root, args.checkpoint)
        model, processor = load_model(adapter_dir)
    except Exception as exc:
        print(f"Model loading failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

    output_path = Path(args.output).expanduser()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    failures = 0
    with output_path.open("w", encoding="utf-8") as output:
        for index, image_path in enumerate(images, 1):
            try:
                fields, raw, parsed = extract_one(image_path, model, processor)
                record = {
                    "image": image_path.name, "parsed": parsed,
                    "fields": fields, "raw_output": raw,
                }
                if not parsed:
                    failures += 1
            except Exception as exc:
                failures += 1
                record = {
                    "image": image_path.name, "parsed": False,
                    "fields": EMPTY_FIELDS.copy(),
                    "error": f"{type(exc).__name__}: {exc}",
                }
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
            output.flush()
            print(
                f"[{index}/{len(images)}] {image_path.name}: "
                f"{'OK' if record['parsed'] else 'NEEDS REVIEW'}"
            )

    print(f"Saved {len(images)} predictions to {output_path} ({failures} need review).")
    return 1 if failures == len(images) else 0


if __name__ == "__main__":
    sys.exit(main())
