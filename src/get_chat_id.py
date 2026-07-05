import requests
import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_TOKEN")
url = f"https://api.telegram.org/bot{TOKEN}/getUpdates"
response = requests.get(url)
data = response.json()

if data['result']:
    chat_id = data['result'][0]['message']['chat']['id']
    print(f"Tu chat_id es: {chat_id}")
else:
    print("No hay mensajes. Envía un mensaje al bot primero.")