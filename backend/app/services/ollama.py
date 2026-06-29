import httpx

from app.core.config import settings


class OllamaUnavailableError(RuntimeError):
    pass


async def generate_with_ollama(prompt: str, system: str | None = None, max_tokens: int = 320) -> str:
    payload = {
        "model": settings.ollama_model,
        "prompt": prompt if not system else f"System:\n{system}\n\nUser:\n{prompt}",
        "stream": False,
        "options": {"temperature": 0.2, "num_ctx": 4096, "num_predict": max_tokens},
    }
    try:
        async with httpx.AsyncClient(timeout=240) as client:
            response = await client.post(f"{settings.ollama_base_url}/api/generate", json=payload)
            response.raise_for_status()
    except httpx.ReadTimeout as exc:
        raise OllamaUnavailableError(
            "Ollama llama3 timed out while generating. The model may still be warming up; retry the request "
            "or use a shorter query."
        ) from exc
    except httpx.HTTPError as exc:
        raise OllamaUnavailableError(
            "Ollama llama3 is not reachable. Start Ollama and run `ollama pull llama3`, "
            "then retry the request."
        ) from exc

    data = response.json()
    text = (data.get("response") or "").strip()
    if not text:
        raise OllamaUnavailableError("Ollama returned an empty response.")
    return text
