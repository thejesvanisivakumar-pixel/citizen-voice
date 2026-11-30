# Citizen Voice — Universal Accessibility AI Assistant

Citizen Voice is a lightweight, multilingual accessibility and OS-control assistant designed for elderly, visually impaired, and deaf/mute users. Built with **FastAPI**, **Google Gemini 2.5 Flash**, **Web Speech API**, and **MediaPipe Hands**, it runs smoothly on standard laptops without external GPUs.

## Key Features
- **Multilingual Voice Assistant:** Supports English (India), Tamil, Hindi, Telugu, Kannada, and Malayalam with conversational AI and spoken responses.
- **Live Sign-to-Speech Camera:** Real-time browser-based hand-landmark detection maps sign gestures directly to voice & OS commands.
- **Simultaneous Multi-Task OS Control:** Execute multiple actions at once (e.g., *"Open WhatsApp, open YouTube, and check Wi-Fi settings"*).
- **Persistent Activity Logs:** Tracks all voice and sign interactions locally in `activity_logs.json`.

## Quick Start
1. Install the dependencies:
   ```bash
   pip install -r requirements.txt