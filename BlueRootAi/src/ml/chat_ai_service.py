"""
Helper utilities for talking to Google Gemini from the Flask backend.
"""
import os
from typing import Generator, Iterable, List, Optional

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
_gemini_api_key = os.getenv("GEMINI_API_KEY")
if not _gemini_api_key:
    raise RuntimeError("GEMINI_API_KEY not set. Add it to .env or export it.")

genai.configure(api_key=_gemini_api_key)
_model = genai.GenerativeModel(GEMINI_MODEL)


def _normalize_history(history: Optional[Iterable[dict]]) -> List[dict]:
    """Ensure history matches the structure expected by Gemini SDK."""
    normalized: List[dict] = []
    if not history:
        return normalized
    for item in history:
        role = item.get("role")
        parts = item.get("parts")
        if not role or not isinstance(parts, list):
            continue
        clean_parts = []
        for part in parts:
            text = part.get("text")
            if text is not None:
                clean_parts.append({"text": str(text)})
        if clean_parts:
            normalized.append({"role": role, "parts": clean_parts})
    return normalized


def stream_gemini_response(message: str, history: Optional[Iterable[dict]] = None) -> Generator[str, None, None]:
    """
    Yields text chunks from Gemini's streaming response.
    """
    if not message:
        raise ValueError("message cannot be empty")
    chat_history = _normalize_history(history)
    chat = _model.start_chat(history=chat_history or None)
    response = chat.send_message(message, stream=True)
    for chunk in response:
        text = getattr(chunk, "text", "")
        if text:
            yield text



