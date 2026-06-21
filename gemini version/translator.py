"""
translator.py
-------------
All the Gemini-powered translation logic lives here, kept separate from the
Streamlit user interface so each piece is easy to read on its own.

We use Google's `google-genai` SDK to talk to the free Gemini API.
Every function takes a `client` (your authenticated connection to Gemini)
and a `model` (which Gemini model to use), then sends a small prompt.
"""

import os
from google import genai


def make_client(api_key):
    """Create an authenticated Gemini client from your API key."""
    return genai.Client(api_key=api_key)


def _ask(client, model, prompt):
    """Send one prompt to Gemini and return its reply as plain text."""
    response = client.models.generate_content(model=model, contents=prompt)
    return (response.text or "").strip()


def detect_language(client, model, text):
    """Ask Gemini which language the text is written in."""
    sample = text[:2000]  # a short sample is enough to detect the language
    prompt = (
        "Identify the language of the text below. "
        "Reply with ONLY the English name of the language (for example: 'Spanish'). "
        "Do not add any other words.\n\n"
        f"TEXT:\n{sample}"
    )
    return _ask(client, model, prompt)


def translate_text(client, model, text, target_language):
    """Translate the full contents of a file into `target_language`."""
    prompt = (
        f"You are a professional translator. Translate the text below into {target_language}.\n"
        "Rules:\n"
        "- Preserve the original formatting, line breaks, markdown, and any code.\n"
        "- Do NOT translate code keywords, variable names, file paths, or URLs.\n"
        "- Output ONLY the translated text, with no explanations or extra commentary.\n\n"
        f"TEXT TO TRANSLATE:\n{text}"
    )
    return _ask(client, model, prompt)


def translate_filename(client, model, filename, target_language):
    """Translate just the file's name, keeping its extension (e.g. .txt) intact."""
    stem, ext = os.path.splitext(filename)
    prompt = (
        f'Translate this file name into {target_language}: "{stem}"\n'
        "Reply with ONLY the translated file name (no extension, no quotes, "
        "no explanation). If it has multiple words, join them with underscores."
    )
    translated_stem = _ask(client, model, prompt)
    translated_stem = _sanitize_filename(translated_stem) or stem
    return f"{translated_stem}{ext}"


def _sanitize_filename(name):
    """Remove characters that aren't allowed in file names."""
    forbidden = '<>:"/\\|?*\n\r\t'
    cleaned = "".join(char for char in name if char not in forbidden).strip()
    return cleaned
