"""Provider adapters for AI Guard."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from focusguard.ai.prompting import Suggestions, build_prompt, parse_suggestions


class AIProviderError(RuntimeError):
    """User-facing provider error."""


@dataclass(frozen=True)
class ProviderResult:
    """Result of a provider key validation or request."""

    ok: bool
    message: str


def validate_key(provider: str, api_key: str, model: str | None = None) -> ProviderResult:
    """Validate API key by making a small provider request when possible."""
    provider = provider.lower().strip()
    _ = model  # reserved for future provider-specific validations
    try:
        if provider == "ollama":
            _ollama_ping()
            return ProviderResult(ok=True, message="Ollama reachable.")
        if provider == "openai":
            _http_get_json(
                "https://api.openai.com/v1/models",
                headers={"Authorization": f"Bearer {api_key}"},
            )
            return ProviderResult(ok=True, message="OpenAI key looks valid.")
        if provider == "anthropic":
            # Anthropic has no cheap 'models' endpoint; use a minimal messages request.
            _anthropic_minimal(api_key)
            return ProviderResult(ok=True, message="Anthropic key looks valid.")
        if provider == "gemini":
            _gemini_models(api_key)
            return ProviderResult(ok=True, message="Gemini key looks valid.")
    except AIProviderError as exc:
        return ProviderResult(ok=False, message=str(exc))
    except Exception as exc:  # noqa: BLE001
        return ProviderResult(ok=False, message=str(exc))
    return ProviderResult(ok=False, message=f"Unsupported provider: {provider}")


def suggest_blocks(provider: str, api_key: str, context: dict[str, object], model: str | None = None) -> Suggestions:
    """Call provider and parse suggestions."""
    provider = provider.lower().strip()
    prompt = build_prompt(context)
    _log_ai_event(
        {
            "event": "suggest_blocks.begin",
            "provider": provider,
            "model": model,
            "prompt": prompt,
            "context": context,
        }
    )
    if provider == "ollama":
        text = _ollama_generate(prompt, model=model)
        _log_ai_event({"event": "suggest_blocks.response_text", "provider": provider, "model": model, "text": text})
        return parse_suggestions(text)
    if provider == "openai":
        text = _openai_chat(api_key, prompt, model=model)
        _log_ai_event({"event": "suggest_blocks.response_text", "provider": provider, "model": model, "text": text})
        return parse_suggestions(text)
    if provider == "anthropic":
        text = _anthropic_message(api_key, prompt, model=model)
        _log_ai_event({"event": "suggest_blocks.response_text", "provider": provider, "model": model, "text": text})
        return parse_suggestions(text)
    if provider == "gemini":
        text = _gemini_generate(api_key, prompt, model=model)
        _log_ai_event({"event": "suggest_blocks.response_text", "provider": provider, "model": model, "text": text})
        return parse_suggestions(text)
    raise AIProviderError(f"Unsupported provider: {provider}")


def _http_json(url: str, api_key: str | None, body: dict[str, object], headers: dict[str, str] | None = None) -> dict[str, object]:
    """POST JSON helper with basic error mapping."""
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    if api_key is not None:
        # callers can override auth scheme via headers
        req_headers.setdefault("Authorization", f"Bearer {api_key}")
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=req_headers, method="POST")
    _log_ai_event(
        {
            "event": "http.post.request",
            "url": url,
            "headers": _redact_headers(req_headers),
            "body": body,
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = resp.read().decode("utf-8", errors="ignore")
            payload = json.loads(data) if data else {}
            _log_ai_event(
                {
                    "event": "http.post.response",
                    "url": url,
                    "status_code": getattr(resp, "status", None),
                    "json": payload,
                }
            )
            return payload
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        _log_ai_event(
            {
                "event": "http.post.error",
                "url": url,
                "status_code": exc.code,
                "detail": detail,
            }
        )
        msg = detail or str(exc)
        if exc.code in {401, 403}:
            raise AIProviderError("Wrong API key or access denied.") from exc
        if exc.code == 429:
            raise AIProviderError("Rate limited or insufficient balance/credits.") from exc
        raise AIProviderError(msg) from exc
    except urllib.error.URLError as exc:
        raise AIProviderError(f"Network error: {exc}") from exc


def _http_get_json(url: str, headers: dict[str, str] | None = None) -> dict[str, object]:
    """GET JSON helper."""
    req = urllib.request.Request(url, headers=headers or {}, method="GET")
    _log_ai_event({"event": "http.get.request", "url": url, "headers": _redact_headers(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = resp.read().decode("utf-8", errors="ignore")
            payload = json.loads(data) if data else {}
            _log_ai_event(
                {
                    "event": "http.get.response",
                    "url": url,
                    "status_code": getattr(resp, "status", None),
                    "json": payload,
                }
            )
            return payload
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        _log_ai_event(
            {
                "event": "http.get.error",
                "url": url,
                "status_code": exc.code,
                "detail": detail,
            }
        )
        msg = detail or str(exc)
        if exc.code in {401, 403}:
            raise AIProviderError("Wrong API key or access denied.") from exc
        if exc.code == 429:
            raise AIProviderError("Rate limited or insufficient balance/credits.") from exc
        raise AIProviderError(msg) from exc
    except urllib.error.URLError as exc:
        raise AIProviderError(f"Network error: {exc}") from exc


def _openai_chat(api_key: str, prompt: str, model: str | None = None) -> str:
    """OpenAI responses-style chat call."""
    payload = {
        "model": (model or "").strip() or "gpt-4.1-mini",
        "input": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
    }
    data = _http_json("https://api.openai.com/v1/responses", api_key, payload)
    # best-effort extract
    output = data.get("output")
    if isinstance(output, list) and output:
        first = output[0]
        if isinstance(first, dict):
            content = first.get("content")
            if isinstance(content, list) and content:
                part = content[0]
                if isinstance(part, dict) and isinstance(part.get("text"), str):
                    return part["text"]
    if isinstance(data.get("output_text"), str):
        return str(data["output_text"])
    raise AIProviderError("Unexpected OpenAI response format.")


def _anthropic_message(api_key: str, prompt: str, model: str | None = None) -> str:
    """Anthropic messages API call."""
    payload = {
        "model": (model or "").strip() or "claude-3-5-sonnet-20241022",
        "max_tokens": 600,
        "temperature": 0.2,
        "messages": [{"role": "user", "content": prompt}],
    }
    data = _http_json(
        "https://api.anthropic.com/v1/messages",
        api_key=None,
        body=payload,
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
    )
    content = data.get("content")
    if isinstance(content, list) and content:
        part = content[0]
        if isinstance(part, dict) and isinstance(part.get("text"), str):
            return part["text"]
    raise AIProviderError("Unexpected Anthropic response format.")


def _anthropic_minimal(api_key: str) -> None:
    """Minimal request for key validation."""
    _anthropic_message(api_key, "Return JSON: {\"apps\":[],\"sites\":[],\"keywords\":[],\"categories\":[]}")


def _gemini_generate(api_key: str, prompt: str, model: str | None = None) -> str:
    """Gemini generateContent call."""
    chosen = (model or "").strip() or "gemini-1.5-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{chosen}:generateContent?key={api_key}"
    payload = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
    data = _http_json(url, api_key=None, body=payload)
    candidates = data.get("candidates")
    if isinstance(candidates, list) and candidates:
        cand = candidates[0]
        if isinstance(cand, dict):
            content = cand.get("content")
            if isinstance(content, dict):
                parts = content.get("parts")
                if isinstance(parts, list) and parts:
                    part0 = parts[0]
                    if isinstance(part0, dict) and isinstance(part0.get("text"), str):
                        return part0["text"]
    raise AIProviderError("Unexpected Gemini response format.")


def _gemini_models(api_key: str) -> None:
    """Key validation request."""
    _http_get_json(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}")


def _ollama_ping() -> None:
    """Verify local Ollama server is reachable."""
    _http_get_json("http://localhost:11434/api/tags")


def _ollama_generate(prompt: str, model: str | None = None) -> str:
    """Generate using local Ollama."""
    payload = {"model": (model or "").strip() or "llama3.1", "prompt": prompt, "stream": False}
    data = _http_json("http://localhost:11434/api/generate", api_key=None, body=payload)
    if isinstance(data.get("response"), str):
        return str(data["response"])
    raise AIProviderError("Unexpected Ollama response format.")


def _redact_headers(headers: dict[str, str]) -> dict[str, str]:
    """Redact sensitive header values before logging."""
    out: dict[str, str] = {}
    for k, v in headers.items():
        if k.lower() in {"authorization", "x-api-key"}:
            out[k] = "<redacted>"
        else:
            out[k] = v
    return out


def _ai_log_path() -> Path:
    """Return AppData log file path for AI HTTP traces."""
    appdata = os.getenv("APPDATA")
    if appdata:
        return Path(appdata) / "FocusGuard" / "logs" / "ai_api_calls.jsonl"
    return Path.home() / ".focusguard" / "logs" / "ai_api_calls.jsonl"


def _log_ai_event(payload: dict[str, object]) -> None:
    """Append one JSONL event for AI requests/responses."""
    try:
        path = _ai_log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        record = {"timestamp": datetime.utcnow().isoformat() + "Z", **payload}
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        # Never break app flow because logging failed.
        return

