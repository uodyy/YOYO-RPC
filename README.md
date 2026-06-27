# Termux Discord Rich Presence

Sets your Discord profile to a **Streaming** status showing Termux activity, 24/7.

## What it shows on your profile

| Field | Value |
|---|---|
| Activity | 🟣 Streaming — Termux |
| Line 1 | Coding in terminal |
| Line 2 | Termux - Terminal Emulator |
| Image | Termux logo |
| Timer | Green elapsed timer |

---

## Deploy on Railway

### 1. Push to GitHub

Make sure your repo contains these files:
```
main.py
alive.py
requirements.txt
Procfile
static/termux_logo.png
```

### 2. Create a Railway project

1. Go to [railway.app](https://railway.app) and sign in
2. Click **New Project** → **Deploy from GitHub repo**
3. Select your repository
4. Railway will auto-detect `requirements.txt` and `Procfile`

### 3. Add Environment Variables

Go to your Railway project → **Variables** tab → add the following:

| Variable | Value | Notes |
|---|---|---|
| `TOKEN` | Your Discord account token | **Never share this with anyone** |
| `APP_DOMAIN` | Your Railway app domain | e.g. `myapp.up.railway.app` |

> **How to find your Railway domain:**
> Go to your project → **Settings** → **Domains** → copy the generated domain

### 4. Deploy

Click **Deploy**. Railway will install dependencies and run `python main.py` automatically.

---

## Discord Settings (required for status to show)

In Discord, go to:
**Settings → Activity Privacy → Display current activity as a status message → ON**

Without this toggled on, no rich presence will appear on your profile.

---

## Environment Variables Reference

| Variable | Required | Description |
|---|---|---|
| `TOKEN` | Yes | Your Discord account token |
| `APP_DOMAIN` | Yes | The public domain where this app is hosted (for image serving) |

---

## Files

| File | Purpose |
|---|---|
| `main.py` | Main bot script |
| `alive.py` | Flask keep-alive web server |
| `requirements.txt` | Python dependencies |
| `Procfile` | Tells Railway how to run the app |
| `static/termux_logo.png` | Termux logo served as rich presence image |

---

## Customising Your Status

Open `main.py` and edit the config block at the top:

```python
ACTIVITY_TYPE = "streaming"           # streaming | playing | watching | listening
STREAM_URL    = "https://twitch.tv/termux"
STATUS_NAME   = "Termux"
DETAILS       = "Coding in terminal"
STATE         = "Termux - Terminal Emulator"
```
