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

GEMINI_API_KEY = os.environ.get(
    "GEMINI_API_KEY",
    "YOUR_GEMINI_API_KEY"
)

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


def open_desktop_app(app_name: str) -> str:
    """Opens Windows desktop apps like notepad, calculator, paint, explorer, cmd, taskmgr, chrome, edge, word, excel."""
    name = app_name.lower().strip()
    apps = {
        "notepad": ("notepad.exe", "Opened Notepad."),
        "calculator": ("calc.exe", "Opened Calculator."),
        "calc": ("calc.exe", "Opened Calculator."),
        "paint": ("mspaint.exe", "Opened Paint."),
        "explorer": ("explorer.exe", "Opened File Explorer."),
        "file explorer": ("explorer.exe", "Opened File Explorer."),
        "files": ("explorer.exe", "Opened File Explorer."),
        "cmd": ("start cmd", "Opened Command Prompt."),
        "terminal": ("start cmd", "Opened Command Prompt."),
        "task manager": ("taskmgr.exe", "Opened Task Manager."),
        "chrome": ("start chrome", "Opened Google Chrome."),
        "edge": ("start msedge", "Opened Microsoft Edge."),
        "word": ("start winword", "Opened Microsoft Word."),
        "excel": ("start excel", "Opened Microsoft Excel."),
        "powerpoint": ("start powerpnt", "Opened Microsoft PowerPoint."),
    }
    for key, (cmd, msg) in apps.items():
        if key in name:
            subprocess.Popen(cmd, shell=True)
            return msg
    return f"Could not find {app_name}."


def open_whatsapp() -> str:
    """Opens WhatsApp Web in the browser."""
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
    os.system(f"start {uris.get(sec, 'ms-settings:')}")
    return f"Opened Windows {sec} settings."


def change_volume(direction: str = "up") -> str:
    """Increases, decreases, or mutes Windows system volume."""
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
    """Instant 0ms rule engine supporting English + Tamil keywords."""
    cmd = text.lower()
    results = []

    for app_key in [
        "notepad", "calculator", "calc", "paint", "file explorer", "explorer",
        "files", "cmd", "terminal", "task manager", "chrome", "edge",
        "word", "excel", "powerpoint"
    ]:
        if app_key in cmd:
            results.append(open_desktop_app(app_key))
    if "நோட்பேட்" in cmd:
        results.append(open_desktop_app("notepad"))
    if "கால்குலேட்டர்" in cmd:
        results.append(open_desktop_app("calculator"))

    if "whatsapp" in cmd or "வாட்ஸ்அப்" in cmd:
        results.append(open_whatsapp())
    if "youtube" in cmd or "யூடியூப்" in cmd:
        q = cmd.split("youtube", 1)[1].replace("search", "").replace("for", "").strip() if "youtube" in cmd else ""
        results.append(open_youtube(q))
    if "google" in cmd or "கூகுள்" in cmd:
        q = cmd.split("google", 1)[1].replace("search", "").replace("for", "").strip() if "google" in cmd else ""
        results.append(search_google(q))
    if "gmail" in cmd or "email" in cmd or "mail" in cmd:
        results.append(open_gmail())
    if "wi-fi" in cmd or "wifi" in cmd or "வைஃபை" in cmd:
        results.append(open_windows_settings("wifi"))
    if "bluetooth" in cmd or "புளூடூத்" in cmd:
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


def ask_gemini(text: str, language: str) -> str:
    """Calls Gemini Developer API first, falling back to Vertex AI Express mode if needed."""
    config = types.GenerateContentConfig(
        system_instruction=(
            f"You are Citizen Voice, an Indian accessibility assistant. "
            f"Always reply in 1-2 short, natural spoken sentences in language code '{language}' "
            f"(en=English, ta=Tamil, hi=Hindi, te=Telugu, kn=Kannada, ml=Malayalam). "
            f"Use the provided tools whenever the user asks to open apps, search, or change settings."
        ),
        tools=[
            open_desktop_app,
            open_whatsapp,
            open_youtube,
            search_google,
            open_gmail,
            open_windows_settings,
            change_volume,
        ],
    )

    last_err = ""
    for use_vertex in (False, True):
        try:
            client = genai.Client(vertexai=True, api_key=GEMINI_API_KEY) if use_vertex else genai.Client(api_key=GEMINI_API_KEY)
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=text,
                config=config,
            )
            return (response.text or "Action completed.").strip()
        except Exception as e:
            last_err = str(e)

    return f"AI authentication error: {last_err[:120]}"


@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/api/logs")
def get_logs():
    return load_logs()


@app.post("/api/command")
def process_command(req: CommandReq):
    instant_actions = execute_instant_rules(req.text)
    if instant_actions:
        reply = " ".join(instant_actions)
    else:
        reply = ask_gemini(req.text, req.language)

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
