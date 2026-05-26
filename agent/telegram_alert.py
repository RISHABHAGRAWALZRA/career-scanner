# agent/telegram_alert.py
import requests
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID


def send_telegram(message: str) -> dict:
    """Send a message to Telegram bot"""
    if not TELEGRAM_BOT_TOKEN:
        return {"error": "TELEGRAM_BOT_TOKEN not set"}

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

    # Telegram has 4096 char limit per message — split if needed
    chunks = [message[i:i+4000] for i in range(0, len(message), 4000)]

    for chunk in chunks:
        res = requests.post(url, json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": chunk,
            "parse_mode": "Markdown"
        }, timeout=10)

        if not res.ok:
            return {"error": res.text}

    return {"success": True, "chunks_sent": len(chunks)}


def format_jobs_for_telegram(jobs: list, title: str = "Job Matches") -> str:
    """Format jobs list into clean Telegram message"""
    lines = [f"🤖 *{title}* — {len(jobs)} jobs\n"]

    for i, j in enumerate(jobs, 1):
        lines.append(f"*{i}. {j.get('company', '')} — {j.get('title', '')}*")
        if j.get("location"):
            lines.append(f"📍 {j['location']}")
        lines.append(f"🏷 {j.get('category', '')}")
        lines.append(f"🔗 {j.get('url', '')}")
        lines.append("")

    return "\n".join(lines)