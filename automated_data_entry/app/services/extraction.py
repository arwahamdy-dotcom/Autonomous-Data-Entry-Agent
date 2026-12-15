import os
import json
import tempfile
from pathlib import Path
from dotenv import load_dotenv
from gradio_client import Client, handle_file

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = BASE_DIR / ".env"

# Cache Gradio clients by (model_name, url) so startup never crashes if Colab is offline
_clients: dict[str, tuple[str, Client]] = {}


def _get_model_url(model_name: str) -> str:
    load_dotenv(ENV_PATH, override=True)
    env_key = "QWEN25_API_URL" if model_name == "qwen25" else "QWEN3_API_URL"
    url = (os.getenv(env_key) or "").strip()
    if not url:
        raise ConnectionError(f"{env_key} is missing from .env")
    return url


def _get_client(model_name: str) -> Client:
    if model_name not in ("qwen25", "qwen3"):
        raise ValueError(f"Unknown model: {model_name}")

    url = _get_model_url(model_name)
    cached = _clients.get(model_name)
    if cached and cached[0] == url:
        return cached[1]

    try:
        client = Client(url)
    except Exception as exc:
        env_key = "QWEN25_API_URL" if model_name == "qwen25" else "QWEN3_API_URL"
        raise ConnectionError(
            f"Could not connect to {model_name} at {url}. "
            f"The Colab Gradio link may be expired — update {env_key} in .env. ({exc})"
        ) from exc

    _clients[model_name] = (url, client)
    return client


def parse_model_result(result):
    """Convert a Gradio result into a Python dictionary."""
    if isinstance(result, dict):
        return result

    if isinstance(result, str):
        text = result.strip()
        # Strip optional markdown code fences if a model wraps JSON in ```json ... ```
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
            raise ValueError(f"Expected JSON object, got {type(parsed).__name__}")
        except json.JSONDecodeError as exc:
            raise ValueError(f"Model returned invalid JSON: {result}") from exc

    raise ValueError(f"Unexpected model response type: {type(result).__name__}")


def read_invoice(image_path: str, model_name: str):
    client = _get_client(model_name)
    try:
        result = client.predict(
            handle_file(image_path),
            api_name="/extract",
        )
    except Exception as exc:
        # Evict cached client in case the Colab session restarted/expired
        _clients.pop(model_name, None)
        raise ConnectionError(
            f"Model '{model_name}' request failed: {exc}"
        ) from exc

    return parse_model_result(result)


def extract_both(image_bytes: bytes, filename: str):
    """Send the same invoice image to both models."""
    suffix = Path(filename).suffix or ".jpg"

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp_file:
        temp_file.write(image_bytes)
        image_path = temp_file.name

    try:
        # Qwen2.5 extracts all invoice fields
        full_result = read_invoice(image_path, "qwen25")

        # Qwen3 extracts the invoice date
        date_result = read_invoice(image_path, "qwen3")

        return {
            "full_result": full_result,
            "date_result": date_result,
        }
    finally:
        if os.path.exists(image_path):
            os.remove(image_path)
