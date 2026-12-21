"""Smoke test for the AI providers (spec Phase 0, step 8).

Run from the worker folder:

    python -m app.llm.smoke

It checks three things and prints PASS or FAIL for each:
  1. Gemini text returns valid JSON (uses GEMINI_MODEL_FAST).
  2. Gemini embeddings return a vector of length EMBED_DIM.
  3. Groq answers a one-word prompt (uses GROQ_MODEL).

Keys come from the environment or worker/.env (see .env.example).
The script never prints key values. Exit code 0 means all checks passed.
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable

from dotenv import load_dotenv

load_dotenv()


def _need(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is not set")
    return value


def check_gemini_text() -> str:
    """Ask Gemini for a tiny JSON object and check the fields."""
    gemini_key = _need("GEMINI_API_KEY")
    model = os.environ.get("GEMINI_MODEL_FAST", "").strip() or _need(
        "GEMINI_MODEL_FAST"
    )

    from google import genai

    client = genai.Client(api_key=gemini_key)
    schema = {
        "type": "object",
        "properties": {"ok": {"type": "boolean"}, "echo": {"type": "string"}},
        "required": ["ok", "echo"],
    }
    response = client.models.generate_content(
        model=model,
        contents='Return JSON: {"ok": true, "echo": "hi"}',
        config={
            "response_mime_type": "application/json",
            "response_json_schema": schema,
        },
    )
    text = (response.text or "").strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"reply was not valid JSON: {text[:120]!r}") from exc
    if data.get("ok") is not True or data.get("echo") != "hi":
        raise RuntimeError(f"unexpected JSON: {data}")
    return f"model={model}, reply={data}"


def check_gemini_embed() -> str:
    """Embed one short text and check the vector length."""
    gemini_key = _need("GEMINI_API_KEY")
    model = _need("GEMINI_EMBED_MODEL")
    dim = int(os.environ.get("EMBED_DIM", "768"))

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=gemini_key)
    result = client.models.embed_content(
        model=model,
        contents=["nursedeck smoke test"],
        config=types.EmbedContentConfig(
            output_dimensionality=dim,
            task_type="RETRIEVAL_DOCUMENT",
        ),
    )
    values = result.embeddings[0].values
    if len(values) != dim:
        raise RuntimeError(f"expected {dim} dimensions, got {len(values)}")
    return f"model={model}, dimensions={len(values)}"


def check_groq() -> str:
    """Ask Groq for a one-word reply."""
    groq_key = _need("GROQ_API_KEY")
    model = _need("GROQ_MODEL")

    from groq import Groq

    client = Groq(api_key=groq_key)
    completion = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "Reply with the word ok"}],
    )
    reply = (completion.choices[0].message.content or "").strip()
    if not reply:
        raise RuntimeError("empty reply")
    return f"model={model}, reply={reply[:40]!r}"


CHECKS: list[tuple[str, Callable[[], str]]] = [
    ("gemini_text", check_gemini_text),
    ("gemini_embed", check_gemini_embed),
    ("groq_chat", check_groq),
]


def main() -> int:
    failed = 0
    for name, check in CHECKS:
        try:
            detail = check()
        except Exception as exc:  # noqa: BLE001 - report every failure clearly
            failed += 1
            print(f"FAIL  {name}: {exc}", flush=True)
            if "429" in str(exc) or "rate" in str(exc).lower():
                print(
                    "      Rate limit or quota. Wait for the reset, or check "
                    "docs/free-tier-limits.md.",
                    flush=True,
                )
        else:
            print(f"PASS  {name}: {detail}", flush=True)

    if failed:
        print(f"\n{failed} of {len(CHECKS)} checks failed.", flush=True)
        return 1
    print(f"\nAll {len(CHECKS)} checks passed.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
