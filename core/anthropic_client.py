# ── anthropic_client.py ────────────────────────────────────────────────────
# Shared LLM client — used by parser/resume_parser.py and
# ragx/rag_explainer.py so the request/error-handling logic lives in one
# place instead of being copy-pasted per module.
#
# Provider is picked by the LLM_PROVIDER env var ("anthropic" or "openai",
# default "anthropic"). Both providers' keys can sit side by side in .env —
# flipping providers is a one-line env change, not a code change.
# ──────────────────────────────────────────────────────────────────────────

import os
import requests

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
CLAUDE_MODEL      = "claude-haiku-4-5-20251001"

OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"
OPENAI_MODEL   = "gpt-4o-mini"


def get_provider():
    return os.environ.get("LLM_PROVIDER", "anthropic").strip().lower()


def get_api_key(api_key=None):
    provider = get_provider()
    env_var  = "OPENAI_API_KEY" if provider == "openai" else "ANTHROPIC_API_KEY"
    key = api_key or os.environ.get(env_var)
    if not key:
        raise ValueError(
            f"{env_var} not found.\n"
            f"Set it as: $env:{env_var}='your_key'  (PowerShell)\n"
            f"           export {env_var}=your_key  (Mac/Linux)\n"
            "Or add it to your .env file."
        )
    return key


def call_claude(prompt, api_key, max_tokens=600):
    """Single-turn call to the active LLM provider. Returns the text response string."""
    return call_claude_messages(
        [{"role": "user", "content": prompt}], api_key, max_tokens=max_tokens
    )


def call_claude_messages(messages, api_key, system=None, max_tokens=400, timeout=30):
    """Multi-turn call to the active LLM provider (Claude or OpenAI) with an optional system prompt."""
    if get_provider() == "openai":
        return _call_openai(messages, api_key, system=system, max_tokens=max_tokens, timeout=timeout)
    return _call_anthropic(messages, api_key, system=system, max_tokens=max_tokens, timeout=timeout)


def _call_anthropic(messages, api_key, system=None, max_tokens=400, timeout=30):
    headers = {
        "Content-Type":      "application/json",
        "x-api-key":         api_key,
        "anthropic-version": "2023-06-01"
    }
    body = {
        "model":      CLAUDE_MODEL,
        "max_tokens": max_tokens,
        "messages":   messages,
    }
    if system:
        body["system"] = system

    response = requests.post(ANTHROPIC_API_URL, headers=headers, json=body, timeout=timeout)

    if response.status_code == 401:
        raise PermissionError("Invalid Anthropic API key. Check your key at https://console.anthropic.com")
    if response.status_code == 429:
        raise RuntimeError("Anthropic API rate limit hit. Wait a moment and try again.")

    response.raise_for_status()
    return response.json()["content"][0]["text"].strip()


def _call_openai(messages, api_key, system=None, max_tokens=400, timeout=30):
    headers = {
        "Content-Type":  "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    full_messages = ([{"role": "system", "content": system}] if system else []) + messages
    body = {
        "model":      OPENAI_MODEL,
        "max_tokens": max_tokens,
        "messages":   full_messages,
    }

    response = requests.post(OPENAI_API_URL, headers=headers, json=body, timeout=timeout)

    if response.status_code == 401:
        raise PermissionError("Invalid OpenAI API key. Check your key at https://platform.openai.com/api-keys")
    if response.status_code == 429:
        raise RuntimeError("OpenAI API rate limit hit. Wait a moment and try again.")

    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"].strip()
