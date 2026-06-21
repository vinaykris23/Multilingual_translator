"""
translator_local.py
--------------------
The LOCAL version of the translation logic. Instead of calling a cloud API,
this downloads Meta's NLLB-200 translation model and runs it on YOUR machine.

Compare this with translator.py (the Gemini version). The big differences:
  - We load the model into memory ourselves (a ~2.4 GB download the first time).
  - The model does NOT follow instructions and does NOT auto-detect language,
    so we detect the language separately and feed the model explicit codes.
  - The model has a maximum input length, so long text must be split into
    chunks and translated piece by piece.
"""

import os
import re

from langdetect import detect
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

MODEL_NAME = "facebook/nllb-200-distilled-600M"

# NLLB uses FLORES-200 codes (language + writing script), not plain names.
# Friendly name -> FLORES-200 code. This dict also fills the target dropdown.
LANGUAGES = {
    "English": "eng_Latn",
    "Spanish": "spa_Latn",
    "French": "fra_Latn",
    "German": "deu_Latn",
    "Italian": "ita_Latn",
    "Portuguese": "por_Latn",
    "Dutch": "nld_Latn",
    "Russian": "rus_Cyrl",
    "Chinese (Simplified)": "zho_Hans",
    "Chinese (Traditional)": "zho_Hant",
    "Japanese": "jpn_Jpan",
    "Korean": "kor_Hang",
    "Arabic": "arb_Arab",
    "Hindi": "hin_Deva",
    "Turkish": "tur_Latn",
    "Vietnamese": "vie_Latn",
    "Polish": "pol_Latn",
    "Greek": "ell_Grek",
    "Hebrew": "heb_Hebr",
    "Ukrainian": "ukr_Cyrl",
}

# langdetect returns ISO codes like "es"; map the common ones to FLORES codes.
ISO_TO_FLORES = {
    "en": "eng_Latn", "es": "spa_Latn", "fr": "fra_Latn", "de": "deu_Latn",
    "it": "ita_Latn", "pt": "por_Latn", "nl": "nld_Latn", "ru": "rus_Cyrl",
    "zh-cn": "zho_Hans", "zh-tw": "zho_Hant", "ja": "jpn_Jpan", "ko": "kor_Hang",
    "ar": "arb_Arab", "hi": "hin_Deva", "tr": "tur_Latn", "vi": "vie_Latn",
    "pl": "pol_Latn", "el": "ell_Grek", "he": "heb_Hebr", "uk": "ukr_Cyrl",
}

# Reverse lookup: FLORES code -> friendly name (to display the detected language).
FLORES_TO_NAME = {code: name for name, code in LANGUAGES.items()}


def load_model():
    """Download (first time) and load the NLLB model + tokenizer into memory."""
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)
    return tokenizer, model


def detect_flores_code(text):
    """Guess the source language and return its FLORES-200 code (or None)."""
    sample = text.strip()[:1000]
    try:
        iso = detect(sample)              # e.g. "es"
    except Exception:
        return None
    return ISO_TO_FLORES.get(iso)         # e.g. "spa_Latn", or None if unknown


def _translate_chunk(tokenizer, model, chunk, src_code, tgt_code):
    """Translate a single short chunk of text. This is the heart of NLLB usage."""
    tokenizer.src_lang = src_code                       # tell the tokenizer the input language
    inputs = tokenizer(chunk, return_tensors="pt", truncation=True, max_length=512)
    generated = model.generate(
        **inputs,
        # Force the model to start generating in the target language.
        # (Older tutorials use tokenizer.lang_code_to_id[...], which was REMOVED
        #  and now errors. convert_tokens_to_ids is the current way.)
        forced_bos_token_id=tokenizer.convert_tokens_to_ids(tgt_code),
        max_new_tokens=512,
        num_beams=4,
    )
    return tokenizer.batch_decode(generated, skip_special_tokens=True)[0]


def _split_into_chunks(text, max_chars=400):
    """
    Split text into chunks small enough for the model, breaking on line
    boundaries so we keep the original layout as much as possible.
    """
    chunks = []
    current = ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 > max_chars and current:
            chunks.append(current)
            current = ""
        current += line + "\n"
    if current:
        chunks.append(current)
    return chunks


def translate_text(tokenizer, model, text, src_code, tgt_code, progress=None):
    """Translate a whole document by splitting it into chunks first."""
    chunks = _split_into_chunks(text)
    translated = []
    for i, chunk in enumerate(chunks):
        if chunk.strip() == "":
            translated.append(chunk)        # keep blank lines as-is
        else:
            translated.append(_translate_chunk(tokenizer, model, chunk, src_code, tgt_code))
        if progress is not None:
            progress((i + 1) / len(chunks))  # report progress as 0.0 -> 1.0
    return "\n".join(part.rstrip("\n") for part in translated)


def translate_filename(tokenizer, model, filename, src_code, tgt_code):
    """Translate the file's name, keeping its extension intact."""
    stem, ext = os.path.splitext(filename)
    words = stem.replace("_", " ").replace("-", " ")
    translated = _translate_chunk(tokenizer, model, words, src_code, tgt_code)
    safe = re.sub(r'[<>:"/\\|?*\n\r\t]', "", translated).strip()
    safe = safe.replace(" ", "_") or stem
    return f"{safe}{ext}"
