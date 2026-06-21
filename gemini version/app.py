"""
app.py
------
A small Streamlit web app that translates a file's NAME and CONTENTS into a
language you choose, using the free Google Gemini API.

Run it from a terminal with:
    streamlit run app.py
"""

import os
import streamlit as st
from dotenv import load_dotenv

import translator  # our own file (translator.py) with the Gemini logic

# Load a local .env file (if you made one) so GEMINI_API_KEY is picked up.
load_dotenv()

# ---------------------------------------------------------------------------
# Languages you can translate INTO. English is first, so it's the default.
# Add or remove any you like.
# ---------------------------------------------------------------------------
LANGUAGES = [
    "English", "Spanish", "French", "German", "Italian", "Portuguese",
    "Dutch", "Russian", "Chinese (Simplified)", "Chinese (Traditional)",
    "Japanese", "Korean", "Arabic", "Hindi", "Bengali", "Turkish",
    "Vietnamese", "Thai", "Polish", "Swedish", "Greek", "Hebrew",
    "Indonesian", "Ukrainian",
]

# Free-tier-friendly Gemini models. If one ever reports "not found",
# just pick another from this dropdown.
MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-latest"]

# File types we can read as plain text.
TEXT_EXTENSIONS = ["txt", "md", "csv", "json", "py", "js", "html", "xml",
                   "yaml", "yml", "srt", "log", "tsv"]


def read_uploaded_file(uploaded_file):
    """Read an uploaded file's bytes and decode them into text."""
    raw = uploaded_file.getvalue()
    for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    # Last resort: replace any undecodable bytes so we still get readable text.
    return raw.decode("utf-8", errors="replace")


# ---------------------------------------------------------------------------
# Page layout
# ---------------------------------------------------------------------------
st.set_page_config(page_title="File Translator", page_icon="🌍", layout="wide")
st.title("🌍 File Translator")
st.caption("Translate a file's name and contents into any language — powered by the free Google Gemini API.")

# --- Sidebar: settings -----------------------------------------------------
with st.sidebar:
    st.header("⚙️ Settings")

    default_key = os.environ.get("GEMINI_API_KEY", "")
    api_key = st.text_input(
        "Gemini API key",
        value=default_key,
        type="password",
        help="Get a free key at aistudio.google.com — no credit card needed.",
    )
    st.markdown("[Get a free key →](https://aistudio.google.com/app/apikey)")

    model = st.selectbox("Model", MODELS, index=0)
    target_language = st.selectbox("Translate into", LANGUAGES, index=0)

# --- Main area: file upload ------------------------------------------------
uploaded_file = st.file_uploader("Upload a text file to translate", type=TEXT_EXTENSIONS)

translate_clicked = st.button(
    "Translate", type="primary", disabled=(uploaded_file is None)
)

if translate_clicked:
    if not api_key:
        st.error("Please paste your Gemini API key in the sidebar first.")
        st.stop()

    original_text = read_uploaded_file(uploaded_file)
    original_name = uploaded_file.name

    try:
        client = translator.make_client(api_key)

        with st.spinner("Detecting language..."):
            source_language = translator.detect_language(client, model, original_text)

        with st.spinner(f"Translating into {target_language}..."):
            translated_text = translator.translate_text(
                client, model, original_text, target_language
            )
            translated_name = translator.translate_filename(
                client, model, original_name, target_language
            )
    except Exception as error:
        st.error(f"Something went wrong talking to Gemini:\n\n{error}")
        st.stop()

    # --- Show the results ---------------------------------------------------
    st.success(
        f"Detected source language: **{source_language}**  →  "
        f"translated into **{target_language}**"
    )

    st.subheader("File name")
    name_left, name_right = st.columns(2)
    name_left.write("**Original**")
    name_left.code(original_name, language=None)
    name_right.write("**Translated**")
    name_right.code(translated_name, language=None)

    st.subheader("Contents")
    text_left, text_right = st.columns(2)
    with text_left:
        st.write("**Original**")
        st.text_area("Original text", original_text, height=400,
                     label_visibility="collapsed")
    with text_right:
        st.write("**Translated**")
        st.text_area("Translated text", translated_text, height=400,
                     label_visibility="collapsed")

    st.download_button(
        "⬇️ Download translated file",
        data=translated_text.encode("utf-8"),
        file_name=translated_name,
        mime="text/plain",
    )
