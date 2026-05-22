"""Optional LLM synthesis for the CUH R&D assistant.

The app keeps retrieval local by default. These helpers are only called when a
user pastes an API key into the sidebar.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Sequence
from urllib import error, request

from cuh_rd_bot import SearchResult, results_as_context


@dataclass(frozen=True)
class LLMSettings:
    provider: str
    api_key: str
    model: str
    endpoint: str = ""
    style_prompt: str = ""
    answer_length: str = "Standard"


def generate_llm_answer(query: str, results: Sequence[SearchResult], settings: LLMSettings) -> str:
    prompt = build_prompt(
        query,
        results,
        style_prompt=settings.style_prompt,
        answer_length=settings.answer_length,
    )
    if settings.provider == "Gemini":
        return call_gemini(prompt, settings)
    if settings.provider == "OpenAI-compatible":
        return call_openai_compatible(prompt, settings)
    raise ValueError(f"Unsupported provider: {settings.provider}")


def build_prompt(
    query: str,
    results: Sequence[SearchResult],
    *,
    style_prompt: str = "",
    answer_length: str = "Standard",
) -> str:
    context = results_as_context(results, max_chars=8500)
    style_instruction = style_prompt.strip() or (
        "Use a professional, warm, helpful personality suitable for NHS R&D researchers."
    )
    return f"""You are CUH R&D Bot, a navigation assistant for Cambridge University Hospitals Research and Development guidance.

Answer the user's question using only the source context below. Be concise, practical, and careful.
If the answer is not supported by the sources, say that clearly and suggest contacting CUH R&D.
Include a short "Sources" line with the most relevant section names.
Do not invent policy, deadlines, approvals, or contact details.
Tone and personality instruction:
{style_instruction}
Answer length:
{answer_length}

User question:
{query}

Source context:
{context}
"""


def call_gemini(prompt: str, settings: LLMSettings) -> str:
    model = settings.model.strip() or "gemini-2.5-flash-lite"
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 900},
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": settings.api_key,
    }
    data = post_json(endpoint, payload, headers)
    parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    text = "\n".join(part.get("text", "") for part in parts).strip()
    if not text:
        raise RuntimeError("Gemini returned no text.")
    return text


def call_openai_compatible(prompt: str, settings: LLMSettings) -> str:
    endpoint = settings.endpoint.strip() or "https://api.openai.com/v1/chat/completions"
    model = settings.model.strip()
    if not model:
        raise ValueError("Please enter a model name for the OpenAI-compatible provider.")

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "Answer only from the supplied CUH R&D source context.",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }
    headers = {
        "Authorization": f"Bearer {settings.api_key}",
        "Content-Type": "application/json",
    }
    data = post_json(endpoint, payload, headers)
    text = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
    if not text:
        raise RuntimeError("The OpenAI-compatible endpoint returned no text.")
    return text


def post_json(endpoint: str, payload: dict, headers: dict) -> dict:
    body = json.dumps(payload).encode("utf-8")
    http_request = request.Request(endpoint, data=body, headers=headers, method="POST")
    try:
        with request.urlopen(http_request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"LLM request failed with HTTP {exc.code}: {details[:500]}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"LLM request failed: {exc.reason}") from exc
