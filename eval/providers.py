"""Multi-provider model runner adapters for AmharicEval (stdlib only).

Providers: OpenRouter, HuggingFace Inference (router chat completions),
Google Gemini, and Groq. All calls go through ``urllib``; there are no
third-party dependencies.

Safety rules enforced here:

- API keys are read only from environment variables. They are never
  printed, logged, returned in a result record, or embedded in an error
  message (error text is scrubbed of the key before it is raised).
- ``dry_run=True`` (or provider ``"mock"``) never touches the network and
  needs no key; it returns a clearly labelled deterministic placeholder
  or a caller-supplied mock response. Tests must use this mode or inject
  a fake ``transport``.
- Temperature defaults to 0, per the headline-run protocol in
  ``docs/methodology.md``.

Every call returns a record with the provider, requested and returned
model id, UTC date, latency, attempt count, and the raw output text, so
a run can be reproduced and audited later.

Usage:
    python3 eval/providers.py --provider mock --model demo \
        --data data/dev.jsonl --out preds.jsonl
    OPENROUTER_API_KEY=... python3 eval/providers.py \
        --provider openrouter --model <model-id> --out preds.jsonl
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# provider -> (env vars tried in order, endpoint template)
PROVIDERS: dict[str, dict] = {
    "openrouter": {
        "env_vars": ("OPENROUTER_API_KEY",),
        "endpoint": "https://openrouter.ai/api/v1/chat/completions",
        "style": "openai",
    },
    "groq": {
        "env_vars": ("GROQ_API_KEY",),
        "endpoint": "https://api.groq.com/openai/v1/chat/completions",
        "style": "openai",
    },
    "huggingface": {
        "env_vars": ("HF_TOKEN", "HUGGINGFACE_API_KEY", "HF_API_KEY"),
        "endpoint": "https://router.huggingface.co/v1/chat/completions",
        "style": "openai",
    },
    "gemini": {
        "env_vars": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        "endpoint": ("https://generativelanguage.googleapis.com/v1beta/"
                     "models/{model}:generateContent"),
        "style": "gemini",
    },
    "mock": {"env_vars": (), "endpoint": None, "style": "mock"},
}

# Aliases accepted on the CLI / API.
ALIASES = {"hf": "huggingface", "google": "gemini", "dry-run": "mock"}

RETRYABLE_STATUSES = {408, 429, 500, 502, 503, 504}
DEFAULT_TEMPERATURE = 0.0
DEFAULT_MAX_TOKENS = 1024
DEFAULT_TIMEOUT = 60.0
DEFAULT_MAX_RETRIES = 3
DEFAULT_BASE_DELAY = 1.0
MAX_DELAY = 30.0


class ProviderError(Exception):
    """A provider call failed. Messages never contain the API key."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def canonical_provider(provider: str) -> str:
    name = ALIASES.get(str(provider).strip().lower(),
                       str(provider).strip().lower())
    if name not in PROVIDERS:
        raise ProviderError(
            f"unknown provider {provider!r}; choose from "
            f"{sorted(PROVIDERS)} (aliases: {sorted(ALIASES)})")
    return name


def get_api_key(provider: str, env: dict | None = None) -> str | None:
    """Key for *provider* from the environment, or None. Never logged."""
    env = os.environ if env is None else env
    for var in PROVIDERS[canonical_provider(provider)]["env_vars"]:
        value = env.get(var)
        if value:
            return value
    return None


def _scrub(text: str, key: str | None) -> str:
    if key:
        text = text.replace(key, "[redacted]")
    return text


def build_request(provider: str, model: str, prompt: str,
                  temperature: float = DEFAULT_TEMPERATURE,
                  max_tokens: int = DEFAULT_MAX_TOKENS,
                  system: str | None = None) -> tuple[str | None, dict]:
    """(url, JSON payload) for a call. Contains no credentials."""
    name = canonical_provider(provider)
    spec = PROVIDERS[name]
    if spec["style"] == "openai":
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {"model": model, "messages": messages,
                   "temperature": temperature, "max_tokens": max_tokens}
        return spec["endpoint"], payload
    if spec["style"] == "gemini":
        payload = {
            "contents": [{"role": "user",
                          "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature,
                                 "maxOutputTokens": max_tokens},
        }
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        url = spec["endpoint"].format(
            model=urllib.parse.quote(model, safe=""))
        return url, payload
    return None, {"model": model, "prompt": prompt,
                  "temperature": temperature, "max_tokens": max_tokens}


def _auth_headers(provider: str, key: str) -> dict:
    headers = {"Content-Type": "application/json"}
    if PROVIDERS[provider]["style"] == "gemini":
        # Header auth keeps the key out of URLs (and therefore out of logs).
        headers["x-goog-api-key"] = key
    else:
        headers["Authorization"] = f"Bearer {key}"
    if provider == "openrouter":
        headers["X-Title"] = "AmharicEval"
    return headers


def parse_response(provider: str, body) -> dict:
    """Extract {text, model_id, usage, finish_reason} from a response body."""
    name = canonical_provider(provider)
    if not isinstance(body, dict):
        raise ProviderError(f"{name}: response was not a JSON object")
    if PROVIDERS[name]["style"] == "gemini":
        candidates = body.get("candidates") or []
        if not candidates:
            raise ProviderError(f"{name}: response had no candidates")
        parts = (candidates[0].get("content") or {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts
                       if isinstance(p, dict))
        return {"text": text,
                "model_id": body.get("modelVersion"),
                "usage": body.get("usageMetadata"),
                "finish_reason": candidates[0].get("finishReason")}
    # OpenAI-compatible (OpenRouter / Groq / HuggingFace router), with a
    # fallback for classic HF inference "generated_text" payloads.
    choices = body.get("choices") or []
    if choices:
        message = choices[0].get("message") or {}
        text = message.get("content")
        if text is None:
            text = choices[0].get("text", "")
        return {"text": text or "", "model_id": body.get("model"),
                "usage": body.get("usage"),
                "finish_reason": choices[0].get("finish_reason")}
    if isinstance(body.get("generated_text"), str):
        return {"text": body["generated_text"], "model_id": body.get("model"),
                "usage": None, "finish_reason": None}
    raise ProviderError(f"{name}: could not find output text in response")


def _urllib_transport(url: str, headers: dict, payload: dict,
                      timeout: float) -> tuple[int, object]:
    """Default transport. Returns (status, parsed JSON or raw text)."""
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", "replace")
            return response.status, _maybe_json(raw)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        return exc.code, _maybe_json(raw)


def _maybe_json(raw: str):
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return raw


def _error_detail(body, key: str | None) -> str:
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            detail = str(err.get("message") or err)
        elif err:
            detail = str(err)
        else:
            detail = json.dumps(body, ensure_ascii=False)
    else:
        detail = str(body)
    return _scrub(detail, key)[:300]


def generate(provider: str, model: str, prompt: str,
             temperature: float = DEFAULT_TEMPERATURE,
             max_tokens: int = DEFAULT_MAX_TOKENS,
             system: str | None = None,
             dry_run: bool = False,
             mock_responses=None,
             transport=None,
             env: dict | None = None,
             timeout: float = DEFAULT_TIMEOUT,
             max_retries: int = DEFAULT_MAX_RETRIES,
             base_delay: float = DEFAULT_BASE_DELAY,
             sleep=time.sleep,
             clock=time.monotonic) -> dict:
    """Run one prompt and return an auditable record (see module docstring).

    ``transport(url, headers, payload, timeout) -> (status, body)`` is
    injectable for tests. ``mock_responses`` (dict prompt->text, or a
    callable prompt->text) is used in dry-run/mock mode.
    """
    name = canonical_provider(provider)
    if not model or not str(model).strip():
        raise ProviderError("a model id is required")
    if not 0.0 <= temperature <= 2.0:
        raise ProviderError(f"temperature must be within [0, 2]: {temperature}")
    started = clock()
    record = {
        "provider": name,
        "requested_model": model,
        "model_id": model,
        "date": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "temperature": temperature,
        "max_tokens": max_tokens,
        "dry_run": bool(dry_run or name == "mock"),
        "attempts": 0,
        "latency_ms": None,
        "raw_output": None,
        "usage": None,
        "finish_reason": None,
    }
    if record["dry_run"]:
        if callable(mock_responses):
            text = mock_responses(prompt)
        elif isinstance(mock_responses, dict) and prompt in mock_responses:
            text = mock_responses[prompt]
        else:
            text = f"[dry-run:{name}:{model}] no model was called."
        record.update(raw_output=str(text), attempts=0,
                      latency_ms=round((clock() - started) * 1000, 3))
        return record

    key = get_api_key(name, env)
    if not key:
        vars_ = " or ".join(PROVIDERS[name]["env_vars"])
        raise ProviderError(
            f"no API key for {name}: set {vars_} in the environment "
            f"(keys are never read from files or arguments)")
    url, payload = build_request(name, model, prompt, temperature,
                                 max_tokens, system)
    headers = _auth_headers(name, key)
    send = transport or _urllib_transport
    last_error: ProviderError | None = None
    for attempt in range(max_retries + 1):
        record["attempts"] = attempt + 1
        try:
            status, body = send(url, headers, payload, timeout)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = ProviderError(
                _scrub(f"{name}: network error: {exc}", key))
            status = None
        else:
            if status == 200:
                parsed = parse_response(name, body)
                record.update(
                    raw_output=parsed["text"],
                    model_id=parsed["model_id"] or model,
                    usage=parsed["usage"],
                    finish_reason=parsed["finish_reason"],
                    latency_ms=round((clock() - started) * 1000, 3))
                return record
            last_error = ProviderError(
                f"{name}: HTTP {status}: {_error_detail(body, key)}",
                status=status)
            if status not in RETRYABLE_STATUSES:
                break
        if attempt < max_retries:
            sleep(min(MAX_DELAY, base_delay * (2 ** attempt)))
    assert last_error is not None
    raise last_error


def run_tasks(tasks: list[dict], provider: str, model: str,
              on_error: str = "record", **kwargs) -> list[dict]:
    """Run every task prompt; rows are run_eval-compatible predictions.

    With ``on_error="record"`` (default) a failed call becomes a row with
    an empty prediction and a scrubbed ``error`` field, so one failure
    does not lose the whole run; ``"raise"`` aborts on first failure.
    """
    if on_error not in ("record", "raise"):
        raise ProviderError(f"on_error must be 'record' or 'raise': {on_error!r}")
    rows = []
    for task in tasks:
        try:
            record = generate(provider, model, task["prompt"], **kwargs)
        except ProviderError as exc:
            if on_error == "raise":
                raise
            rows.append({"id": task["id"], "prediction": "",
                         "provider": canonical_provider(provider),
                         "requested_model": model, "model_id": model,
                         "date": datetime.now(timezone.utc).isoformat()
                         .replace("+00:00", "Z"),
                         "temperature": kwargs.get(
                             "temperature", DEFAULT_TEMPERATURE),
                         "dry_run": bool(kwargs.get("dry_run")
                                         or canonical_provider(provider)
                                         == "mock"),
                         "error": str(exc)})
            continue
        rows.append({"id": task["id"],
                     "prediction": record["raw_output"], **record})
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run AmharicEval prompts through a model provider.")
    parser.add_argument("--provider", required=True,
                        choices=sorted(PROVIDERS) + sorted(ALIASES))
    parser.add_argument("--model", required=True, help="exact model id")
    parser.add_argument("--data", default=str(REPO_ROOT / "data" / "dev.jsonl"))
    parser.add_argument("--out", help="predictions JSONL path (default stdout)")
    parser.add_argument("--dry-run", action="store_true",
                        help="no network, no key; labelled placeholder output")
    parser.add_argument("--temperature", type=float,
                        default=DEFAULT_TEMPERATURE)
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    parser.add_argument("--max-retries", type=int,
                        default=DEFAULT_MAX_RETRIES)
    parser.add_argument("--system", help="optional system prompt")
    args = parser.parse_args(argv)
    try:
        tasks = [json.loads(line) for line in
                 Path(args.data).read_text(encoding="utf-8").splitlines()
                 if line.strip()]
        rows = run_tasks(tasks, args.provider, args.model,
                         temperature=args.temperature,
                         max_tokens=args.max_tokens, system=args.system,
                         dry_run=args.dry_run, max_retries=args.max_retries)
    except (OSError, json.JSONDecodeError, KeyError, ProviderError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        failed = sum(1 for row in rows if "error" in row)
        print(f"{len(rows)} predictions written to {args.out} "
              f"({failed} errors)")
    else:
        sys.stdout.write(text)
    return 1 if any("error" in row for row in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
