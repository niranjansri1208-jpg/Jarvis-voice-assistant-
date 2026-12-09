# J.A.R.V.I.S. — Fish Audio Voice Engine Setup Guide

J.A.R.V.I.S. now supports a **multi-provider Text-to-Speech (TTS) architecture** with **Fish Audio** integrated alongside **Edge TTS**, **OpenAI TTS**, **Gemini TTS**, and **Local System TTS (pyttsx3)**. You can switch providers live in Settings without restarting J.A.R.V.I.S.

---

## 1. Install Dependencies

Run `setup_windows11.bat` or install inside your virtual environment:

```bat
pip install -r requirements.txt
```

This installs the official `fish-audio-sdk>=1.0.0` package (J.A.R.V.I.S. also supports the official Fish Audio v1 REST API directly over HTTPS as a zero-friction fallback).

---

## 2. Configure Your Fish Audio API Key

1. Create or copy your API key from the Fish Audio dashboard:
   - https://fish.audio/app/api-keys
   - Official documentation: https://docs.fish.audio/

2. Choose either secure configuration method:
   - **Recommended (Settings UI → OS Keyring):**
     1. Open J.A.R.V.I.S. and click **⚙ SETTINGS**.
     2. Open the **🎙 Voice Engine (TTS)** tab.
     3. Select **Fish Audio (Expressive Neural)** as the TTS Provider.
     4. Paste your key into **Fish Audio API Key** and click **Save Settings**.
     Your key is stored in Windows Credential Manager (never written to `settings.json`, never exported to `os.environ`, and never printed in logs).
   - **Environment Variable (`.env`):**
     Copy `.env.example` to `.env` and set:
     ```env
     FISH_API_KEY=your_fish_audio_api_key_here
     ```

---

## 3. Select Model & Voice ID (`reference_id`)

- **Available Fish Audio Models:**
  - `s2.1-pro` (default flagship expressive speech)
  - `s2.1-pro-free` (free developer tier)
  - `s2-pro` (high-expressiveness S2 Pro)
  - `s3-pro` (latest S3 Pro model)
  - `drama-3` (expressive dramatic delivery)
- **Voice ID (`reference_id`):**
  - Leave blank to use the selected model's default voice, **or** paste an 8–64 character voice model ID from the Fish Audio Voice Library (e.g., `9a9cf47702da476aa4629e2506d4a857`).
  - J.A.R.V.I.S. validates voice IDs before sending API requests.

---

## 4. Test Speech & Automatic Fallback

1. Inside **Settings → 🎙 Voice Engine (TTS)**, click **🔊 Test Speech**.
2. J.A.R.V.I.S. runs an asynchronous authentication + synthesis + playback test and updates the **Connection Status** indicator live without freezing the HUD.
3. Configure **Fallback TTS Provider** (default: `pyttsx3` local offline SAPI5, or `edge-tts`). If your internet disconnects, your API key is missing, or Fish Audio returns a transient error, J.A.R.V.I.S. automatically falls back so speech never stops working.
