import requests
import os
from dotenv import load_dotenv
from database import get_top_jobs_for_notification, mark_as_notified

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def send_message(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML"
    }
    response = requests.post(url, json=payload)
    return response.ok


def notify():
    jobs = get_top_jobs_for_notification()

    if not jobs:
        print("No hay ofertas nuevas para notificar.")
        send_message("🔍 <b>Job Hunter AI</b>\n\nNo hay ofertas nuevas que superen el umbral hoy.")
        return

    header = f"🎯 <b>Job Hunter AI — Top ofertas del día</b>\n{len(jobs)} ofertas recomendadas\n"
    send_message(header)

    for job in jobs:
        message = (
            f"⭐ <b>Score: {job['score_claude']}/100</b>\n"
            f"📌 <b>{job['title']}</b>\n"
            f"🏢 {job.get('company')}\n"
            f"💡 {job.get('score_claude_justification')}\n"
            f"🔗 <a href='{job.get('url')}'>Ver oferta</a>"
        )
        sent = send_message(message)
        if sent:
            mark_as_notified(job['id'])
            print(f"✓ Notificado: {job['title']} - {job.get('company')}")
        else:
            print(f"✗ Error enviando: {job['title']}")


if __name__ == "__main__":
    notify()