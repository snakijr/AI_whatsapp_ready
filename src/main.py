# src/main.py
import os
import json
import tempfile
import requests
from fastapi import FastAPI, Request
from dotenv import load_dotenv
from openai import OpenAI
from src.memory import ChatMemory
from src.prompt import build_prompt
from src.logger import log_action
from src.state import is_user_active, set_user_state

# Загружаем переменные окружения
load_dotenv()

# --- Настройки из .env ---
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_ID")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GPT_MODEL = os.getenv("GPT_MODEL", "gpt-4o-mini")
ENABLE_AUDIO = os.getenv("ENABLE_AUDIO", "True").lower() == "true"
AUDIO_SAVE_PATH = os.getenv("AUDIO_SAVE_PATH", "data/audio")
ADMIN_PHONE = os.getenv("ADMIN_PHONE", "")
LANGUAGE = os.getenv("LANGUAGE", "ru")

# --- Инициализация клиентов ---
app = FastAPI()
memory = ChatMemory()

client = OpenAI(
    base_url="https://openai.javarush.com/v1",
    api_key=OPENAI_API_KEY
)

# --- Проверка токена при подключении вебхука ---
@app.get("/webhook")
async def verify_token(request: Request):
    params = dict(request.query_params)
    if params.get("hub.verify_token") == VERIFY_TOKEN:
        return int(params.get("hub.challenge", 0))
    return {"error": "Invalid token"}


# --- Основной webhook ---
@app.post("/webhook")
async def webhook(request: Request):
    data = await request.json()
    try:
        message = data["entry"][0]["changes"][0]["value"]["messages"][0]
        sender = message["from"]
    except (KeyError, IndexError):
        return {"status": "ignored"}

    # Пропускаем, если бот выключен для пользователя
    if not is_user_active(sender):
        return {"status": "stopped"}

    # Получаем текст сообщения
    if "text" in message:
        user_text = message["text"]["body"]
    elif ENABLE_AUDIO and "audio" in message:
        user_text = transcribe_audio(message["audio"]["id"])
    else:
        user_text = "(неподдерживаемый формат)"

    log_action(sender, f"Получено: {user_text}")
    memory.add_message(sender, {"role": "user", "content": user_text})

    # Приветствие для новых пользователей
    if not memory.has_history(sender):
        greeting = (
            "👋 Привет! Я ИИ-помощник Дмитрия. "
            "Можешь пообщаться со мной или написать /stop, чтобы говорить с Дмитрием напрямую."
        )
        send_whatsapp_message(sender, greeting)
        set_user_state(sender, active=True)
        memory.add_message(sender, {"role": "assistant", "content": greeting})
        return {"status": "greeted"}

    # Генерация ответа GPT
    prompt = build_prompt(memory.get_history(sender))
    answer = generate_gpt_answer(prompt)
    send_whatsapp_message(sender, answer)
    memory.add_message(sender, {"role": "assistant", "content": answer})
    return {"status": "ok"}


# --- Whisper: распознавание голосовых ---
def transcribe_audio(media_id: str) -> str:
    try:
        url = f"https://graph.facebook.com/v19.0/{media_id}"
        headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}"}
        res = requests.get(url, headers=headers).json()
        audio_url = res.get("url")

        audio_data = requests.get(audio_url, headers=headers)
        os.makedirs(AUDIO_SAVE_PATH, exist_ok=True)
        temp_path = os.path.join(AUDIO_SAVE_PATH, f"{media_id}.ogg")

        with open(temp_path, "wb") as f:
            f.write(audio_data.content)

        with open(temp_path, "rb") as f:
            transcript = client.audio.transcriptions.create(model="whisper-1", file=f)
        os.remove(temp_path)
        return transcript.text.strip()
    except Exception as e:
        return f"[Ошибка распознавания аудио: {e}]"


# --- GPT-ответ ---
def generate_gpt_answer(prompt: str) -> str:
    try:
        response = client.chat.completions.create(
            model=GPT_MODEL,
            messages=[
                {"role": "system", "content": "Ты дружелюбный помощник Дмитрия."},
                {"role": "user", "content": prompt}
            ],
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"⚠️ Ошибка GPT: {e}"


# --- Отправка сообщений в WhatsApp ---
def send_whatsapp_message(recipient: str, text: str):
    url = f"https://graph.facebook.com/v19.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": recipient,
        "type": "text",
        "text": {"body": text}
    }
    requests.post(url, headers=headers, json=payload)


# --- Запуск напрямую через main.py ---
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)), reload=True)
