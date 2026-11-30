import os
import json
import subprocess
import webbrowser
import urllib.parse
from datetime import datetime
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from google.genai import types

# Optional: Paste your Gemini API key here for full AI conversation.
# Even without an API key, all Windows & browser actions below work immediately!
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY")

app = FastAPI(title="Citizen Voice Backend")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

LOG_FILE = "activity_logs.json"


def load_logs() -> list:
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def save_log(entry: dict):
    logs = load_logs()
    logs.insert(0, entry)
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(logs[:100], f, indent=2, ensure_ascii=False)


class CommandReq(BaseModel):
    text: str
    language: str = "en"


# --- REAL WINDOWS & BROWSER ACTION TOOLS ---
def open_whatsapp() -> str:
    """Opens WhatsApp Web in the default browser."""
    webbrowser.open("https://web.whatsapp.com")
    return "Opened WhatsApp Web."


def open_youtube(query: str = "") -> str:
    """Opens YouTube or searches for a video on YouTube."""
    if query:
        webbrowser.open(f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}")
        return f"Opened YouTube for {query}."
    webbrowser.open("https://www.youtube.com")
    return "Opened YouTube."


def search_google(query: str = "") -> str:
    """Opens Google Search in the browser."""
    if query:
        webbrowser.open(f"https://www.google.com/search?q={urllib.parse.quote(query)}")
        return f"Searched Google for {query}."
    webbrowser.open("https://www.google.com")
    return "Opened Google."


def open_gmail() -> str:
    """Opens Gmail in the browser."""
    webbrowser.open("https://mail.google.com")
    return "Opened Gmail."


def open_windows_settings(section: str = "main") -> str:
    """Opens Windows Settings (wifi, bluetooth, display, sound, notifications, or main)."""
    sec = section.lower().strip()
    uris = {
        "wifi": "ms-settings:network-wifi",
        "wi-fi": "ms-settings:network-wifi",
        "bluetooth": "ms-settings:bluetooth",
        "display": "ms-settings:display",
        "brightness": "ms-settings:display",
        "sound": "ms-settings:sound",
        "volume": "ms-settings:sound",
        "notifications": "ms-actioncenter:",
    }
    target = uris.get(sec, "ms-settings:")
    os.system(f"start {target}")
    return f"Opened Windows {sec} settings."


def change_volume(direction: str = "up") -> str:
    """Increases, decreases, or mutes Windows system volume using native Windows keys."""
    d = direction.lower()
    key = "175" if "up" in d else "174" if "down" in d else "173"
    repeats = 1 if key == "173" else 5
    for _ in range(repeats):
        subprocess.run(
            ["powershell", "-c", f"(New-Object -ComObject WScript.Shell).SendKeys([char]{key})"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    return f"Volume {direction}."


def execute_instant_rules(text: str) -> list[str]:
    """Instant 0ms multi-task rule engine (runs even offline or without API key)."""
    cmd = text.lower()
    results = []

    if "whatsapp" in cmd:
        results.append(open_whatsapp())
    if "youtube" in cmd:
        q = cmd.split("youtube", 1)[1].replace("search", "").replace("for", "").strip()
        results.append(open_youtube(q))
    if "google" in cmd:
        q = cmd.split("google", 1)[1].replace("search", "").replace("for", "").strip()
        results.append(search_google(q))
    if "gmail" in cmd or "email" in cmd or "mail" in cmd:
        results.append(open_gmail())
    if "wi-fi" in cmd or "wifi" in cmd:
        results.append(open_windows_settings("wifi"))
    if "bluetooth" in cmd:
        results.append(open_windows_settings("bluetooth"))
    if "brightness" in cmd or "display" in cmd:
        results.append(open_windows_settings("display"))
    if "notification" in cmd or "alert" in cmd:
        results.append(open_windows_settings("notifications"))
    if "volume up" in cmd or "increase volume" in cmd:
        results.append(change_volume("up"))
    elif "volume down" in cmd or "decrease volume" in cmd:
        results.append(change_volume("down"))
    elif "mute" in cmd:
        results.append(change_volume("mute"))

    return results


@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/api/logs")
def get_logs():
    return load_logs()


@app.post("/api/command")
def process_command(req: CommandReq):
    # 1. Run instant multi-task Windows/browser rules first (supports "Open WhatsApp and YouTube" together)
    instant_actions = execute_instant_rules(req.text)
    if instant_actions:
        reply = " ".join(instant_actions)
    else:
        # 2. If it's a general question or complex command, use Gemini 2.5 Flash with automatic tool calling
        if GEMINI_API_KEY and GEMINI_API_KEY != "YOUR_GEMINI_API_KEY":
            try:
                client = genai.Client(api_key=GEMINI_API_KEY)
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=req.text,
                    config=types.GenerateContentConfig(
                        system_instruction=(
                            f"You are Citizen Voice, an Indian accessibility assistant. "
                            f"Always reply in 1-2 short, natural spoken sentences in language code '{req.language}' "
                            f"(en=English, ta=Tamil, hi=Hindi, te=Telugu, kn=Kannada, ml=Malayalam). "
                            f"Use the provided tools whenever the user asks to open apps, search, or change settings."
                        ),
                        tools=[
                            open_whatsapp,
                            open_youtube,
                            search_google,
                            open_gmail,
                            open_windows_settings,
                            change_volume,
                        ],
                    ),
                )
                reply = (response.text or "Action completed.").strip()
            except Exception as e:
                reply = f"AI service error: {str(e)}"
        else:
            reply = "Action not matched locally. Add your Gemini API key in app.py to answer general questions in any Indian language."

    entry = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "language": req.language.upper(),
        "input": req.text,
        "reply": reply,
    }
    save_log(entry)
    return {"reply": reply, "log": entry}


if __name__ == "__main__":
    import uvicorn
    print("Citizen Voice Backend running at http://127.0.0.1:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)