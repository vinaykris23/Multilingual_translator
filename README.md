# 🌍 File Translator

A Streamlit app that translates a file's **name and contents** into another language. It ships in two interchangeable flavors so you can pick whichever fits your situation:

- **☁️ Cloud version** (`app.py`) — uses the free Google Gemini API
- **💻 Local version** (`app_local.py`) — uses Meta's NLLB-200 model, fully offline, no API key needed

Upload a file, pick a target language, and download the translated result — with a side-by-side preview of the original and translated text.

## ✨ Features

- Translate plain-text files (`.txt`, `.md`, `.csv`, `.json`, `.py`, `.js`, `.html`, `.xml`, `.yaml`, `.yml`, `.srt`, `.log`, `.tsv`)
- Source-language detection (Gemini does this natively; the local version uses `langdetect` with a manual override)
- Side-by-side view of original vs. translated content
- Translated filenames, with the original extension preserved and unsafe characters stripped
- One-click download of the translated file
- Robust encoding detection on upload (UTF-8, UTF-8-SIG, CP1252, Latin-1)

## 🆚 Cloud vs. Local

| | ☁️ Cloud (`app.py`) | 💻 Local (`app_local.py`) |
|---|---|---|
| Engine | Google Gemini API (`gemini-2.5-flash` and other Flash models) | Meta NLLB-200 (`facebook/nllb-200-distilled-600M`) |
| API key required | Yes — [free key from AI Studio](https://aistudio.google.com/app/apikey) | No |
| Works offline | No | Yes (after the first download) |
| Source language | Auto-detected by Gemini, shown as a plain language name | Auto-detected via `langdetect`, mapped to a FLORES-200 code, with manual override in the sidebar |
| Preserves code/markdown/URLs untranslated | Yes (instructed via prompt) | Not guaranteed — NLLB translates whatever it's given |
| First-run setup | Instant | Downloads ~2.4 GB model |
| Long files | Sent in one request (subject to model context limits) | Automatically split into chunks and reassembled |
| Best for | Quick translations, no local setup, nuanced/instructable output | Privacy, fully offline use, no API costs, no rate limits |

## 🚀 Getting Started

### Option A — Cloud version (Gemini)

1. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

2. **Get a free Gemini API key** from [aistudio.google.com](https://aistudio.google.com/app/apikey) (no credit card needed).

3. **Provide your API key** — either paste it into the sidebar when the app runs, or set it as an environment variable so it's pre-filled:

   ```bash
   # .env file in the project root
   GEMINI_API_KEY=your-key-here
   ```

4. **Run the app**

   ```bash
   streamlit run app.py
   ```

### Option B — Local version (NLLB-200, offline)

1. **Install dependencies**

   ```bash
   pip install -r requirements_local.txt
   ```

2. **Run the app**

   ```bash
   streamlit run app_local.py
   ```

3. **First run** downloads the NLLB-200 model (~2.4 GB), which may take a few minutes. After that, it's cached on disk and on `@st.cache_resource` in memory, so subsequent runs start quickly.

## 🌍 Supported Languages

**Cloud version:** English, Spanish, French, German, Italian, Portuguese, Dutch, Russian, Chinese (Simplified & Traditional), Japanese, Korean, Arabic, Hindi, Bengali, Turkish, Vietnamese, Thai, Polish, Swedish, Greek, Hebrew, Indonesian, Ukrainian.

**Local version:** English, Spanish, French, German, Italian, Portuguese, Dutch, Russian, Chinese (Simplified & Traditional), Japanese, Korean, Arabic, Hindi, Turkish, Vietnamese, Polish, Greek, Hebrew, Ukrainian.

## 🛠 How It Works

### Cloud (Gemini)
1. Upload a file — the app reads and decodes its contents.
2. Gemini detects the source language from a text sample.
3. Gemini translates the full text in one prompt, instructed to preserve formatting, code, and URLs.
4. The filename is translated in a separate prompt and sanitized for safe use.
5. Download the result or compare it side-by-side with the original.

### Local (NLLB-200)
1. Upload a file — the app reads and decodes its contents.
2. The source language is detected with `langdetect` and mapped to a FLORES-200 code (or set manually in the sidebar).
3. The text is split into line-respecting chunks small enough for the model, and each chunk is translated with NLLB-200, forcing output into the target language.
4. The filename is translated the same way and sanitized.
5. Download the result or compare it side-by-side with the original.

## 📦 Requirements

**Cloud version** (`requirements.txt`)
```
streamlit>=1.40
google-genai>=1.0
python-dotenv>=1.0
```

**Local version** (`requirements_local.txt`)
```
streamlit>=1.40
transformers>=4.40
torch>=2.0
sentencepiece>=0.2
langdetect>=1.0.9
```

## 📁 Project Structure

```
.
├── app.py                  # Streamlit UI — Gemini API version
├── translator.py           # Translation logic — Gemini API
├── requirements.txt        # Dependencies for the cloud version
├── app_local.py            # Streamlit UI — local model version
├── translator_local.py     # Translation logic — NLLB-200
└── requirements_local.txt  # Dependencies for the local version
```

## 📝 Notes

- The cloud version's prompts explicitly instruct Gemini not to translate code keywords, variable names, file paths, or URLs — useful when translating files like READMEs or config files.
- NLLB does not follow instructions and does not auto-detect language on its own, so the local version handles detection and language codes explicitly. It also has a per-request input limit, which is why long files are chunked before translation.
- If a Gemini model in the dropdown reports "not found," just switch to another one in the sidebar — Google occasionally retires/renames model identifiers.
