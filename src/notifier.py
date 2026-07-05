import requests
import os
from dotenv import load_dotenv
from database import get_connection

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

def get_top_jobs(min_score=60, limit=5):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT title, company, url, score_claude, score_claude_justification
        FROM jobs
        WHERE score_claude >= ?
        AND notified = 0
        ORDER BY score_claude DESC
        LIMIT ?
    ''', (min_score, limit))
    jobs = cursor.fetchall()
    conn.close()
    return jobs

def mark_as_notified(title, company):
    conn = get_connection()
    conn.execute(
        'UPDATE jobs SET notified = 1 WHERE title = ? AND company = ?',
        (title, company)
    )
    conn.commit()
    conn.close()

def notify():
    jobs = get_top_jobs()

    if not jobs:
        print("No hay ofertas nuevas para notificar.")
        send_message("🔍 <b>Job Hunter AI</b>\n\nNo hay ofertas nuevas que superen el umbral hoy.")
        return

    header = f"🎯 <b>Job Hunter AI — Top ofertas del día</b>\n{len(jobs)} ofertas recomendadas\n"
    send_message(header)

    for title, company, url, score, justification in jobs:
        message = (
            f"⭐ <b>Score: {score}/100</b>\n"
            f"📌 <b>{title}</b>\n"
            f"🏢 {company}\n"
            f"💡 {justification}\n"
            f"🔗 <a href='{url}'>Ver oferta</a>"
        )
        sent = send_message(message)
        if sent:
            mark_as_notified(title, company)
            print(f"✓ Notificado: {title} - {company}")
        else:
            print(f"✗ Error enviando: {title} - {company}")

if __name__ == "__main__":
    notify()