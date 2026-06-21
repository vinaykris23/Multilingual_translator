"""
app_local.py
------------
The LOCAL version of the Streamlit app. Same idea as app.py, but translation
runs on YOUR machine using Meta's NLLB-200 model instead of the Gemini cloud
API. No API key needed, and it works fully offline once the model is downloaded.

Run it with:
    streamlit run app_local.py

The FIRST run downloads the model (~2.4 GB) and may take a few minutes.
After that it's cached on disk and starts quickly.
"""

import streamlit as st

import translator_local as engine


@st.cache_resource(show_spinner="Loading the translation model (first run downloads ~2.4 GB)...")
def get_model():
    """
    Load the model ONCE and reuse it.

    Streamlit re-runs this whole script top-to-bottom on every interaction.
    @st.cache_resource makes sure we don't reload 2.4 GB of weights each time.
    This is the local-model equivalent of "reusing a connection" — and a key
    difference from the API version, where there was nothing heavy to cache.
    """
    return engine.load_model()


TEXT_EXTENSIONS = ["txt", "md", "csv", "json", "py", "js", "html", "xml",
                   "yaml", "yml", "srt", "log", "tsv"]


def read_uploaded_file(uploaded_file):
    raw = uploaded_file.getvalue()
    for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


st.set_page_config(page_title="File Translator (Local)", page_icon="💻", layout="wide")
st.title("💻 File Translator — Local Model")
st.caption("Runs Meta's NLLB-200 model on your own machine. No API key, fully offline.")

with st.sidebar:
    st.header("⚙️ Settings")
    target_name = st.selectbox("Translate into", list(engine.LANGUAGES.keys()), index=0)

    # Unlike the LLM version, NLLB MUST be told the source language. We offer
    # auto-detect (via langdetect) plus a manual override for when it's wrong.
    source_choice = st.selectbox(
        "Source language",
        ["Auto-detect"] + list(engine.LANGUAGES.keys()),
        index=0,
        help="NLLB needs to know the source language. Auto-detect usually works, "
             "but set it manually if the detection is wrong.",
    )

uploaded_file = st.file_uploader("Upload a text file to translate", type=TEXT_EXTENSIONS)
translate_clicked = st.button("Translate", type="primary", disabled=(uploaded_file is None))

if translate_clicked:
    original_text = read_uploaded_file(uploaded_file)
    original_name = uploaded_file.name
    tgt_code = engine.LANGUAGES[target_name]

    # Work out the source language code.
    if source_choice == "Auto-detect":
        src_code = engine.detect_flores_code(original_text)
        if src_code is None:
            st.error("Couldn't auto-detect the language. Please pick the source "
                     "language manually in the sidebar and try again.")
            st.stop()
    else:
        src_code = engine.LANGUAGES[source_choice]

    source_name = engine.FLORES_TO_NAME.get(src_code, src_code)

    tokenizer, model = get_model()  # cached after the first call

    progress_bar = st.progress(0.0, text="Translating...")
    try:
        translated_text = engine.translate_text(
            tokenizer, model, original_text, src_code, tgt_code,
            progress=lambda fraction: progress_bar.progress(fraction, text="Translating..."),
        )
        translated_name = engine.translate_filename(
            tokenizer, model, original_name, src_code, tgt_code
        )
    except Exception as error:
        st.error(f"Something went wrong during translation:\n\n{error}")
        st.stop()
    finally:
        progress_bar.empty()

    st.success(f"Source: **{source_name}**  →  translated into **{target_name}**")

    st.subheader("File name")
    n_left, n_right = st.columns(2)
    n_left.write("**Original**")
    n_left.code(original_name, language=None)
    n_right.write("**Translated**")
    n_right.code(translated_name, language=None)

    st.subheader("Contents")
    t_left, t_right = st.columns(2)
    with t_left:
        st.write("**Original**")
        st.text_area("Original text", original_text, height=400,
                     label_visibility="collapsed")
    with t_right:
        st.write("**Translated**")
        st.text_area("Translated text", translated_text, height=400,
                     label_visibility="collapsed")

    st.download_button(
        "⬇️ Download translated file",
        data=translated_text.encode("utf-8"),
        file_name=translated_name,
        mime="text/plain",
    )
