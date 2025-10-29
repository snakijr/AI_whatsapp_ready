import os
import json
import uuid
import re
import tempfile
from pathlib import Path
import requests
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from openai import OpenAI

from src.memory import ChatMemory
from src.prompt import build_prompt
from src.logger import log_action
from src.state import is_user_active, set_user_state, toggle_user_state
from src.dashboard_html import DASHBOARD_HTML

load_dotenv()

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "verify_me")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_ID", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GPT_MODEL = os.getenv("GPT_MODEL", "gpt-4o-mini")
ENABLE_AUDIO = os.getenv("ENABLE_AUDIO", "True").lower() == "true"
DASHBOARD_PASSWORD = os.getenv("DASHBOARD_PASSWORD", "change_me")
ADMIN_PHONE = os.getenv("ADMIN_PHONE", "")

app = FastAPI()
memory = ChatMemory()
client = OpenAI(base_url="https://openai.javarush.com/v1", api_key=OPENAI_API_KEY)
_dashboard_tokens = {}


# -------------------- Утилиты --------------------
def send_whatsapp_message(recipient: str, text: str):
    url = f"https://graph.facebook.com/v19.0/{PHONE_NUMBER_ID}/messages"
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}", "Content-Type": "application/json"}
    payload = {
        "messaging_product": "whatsapp",
        "to": recipient,
        "type": "text",
        "text": {"body": text},
    }
    requests.post(url, headers=headers, json=payload, timeout=30)


def generate_gpt_answer(prompt_text: str) -> str:
    try:
        resp = client.chat.completions.create(
            model=GPT_MODEL,
            messages=[
                {"role": "system", "content": "Ты ИИ-помощник Дмитрия. Отвечай дружелюбно, кратко и по делу."},
                {"role": "user", "content": prompt_text},
            ],
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"⚠ Ошибка GPT: {e}"


def _dashboard_auth(req: Request):
    auth = req.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status_code=401)
    token = auth.split(" ", 1)[1].strip()
    if token not in _dashboard_tokens.values():
        raise HTTPException(status_code=401)


def list_all_phones() -> list[str]:
    phones = set()
    try:
        data = memory._load()
        if isinstance(data, dict):
            phones.update(data.keys())
    except Exception:
        pass
    try:
        state_path = Path("data/chat_state.json")
        if state_path.exists():
            state = json.loads(state_path.read_text(encoding="utf-8"))
            if isinstance(state, dict):
                phones.update(state.keys())
    except Exception:
        pass
    try:
        log_path = Path("data/logs/actions.log")
        if log_path.exists():
            for line in log_path.read_text(encoding="utf-8").splitlines():
                match = re.search(r"(\+?\d{7,15})", line)
                if match:
                    phones.add(match.group(1))
    except Exception:
        pass
    return sorted(list(phones))


# ---------- Голосовые: загрузка и транскрибация ----------
def _wa_media_url(media_id: str) -> str:
    """Получить URL медиа по media_id WhatsApp."""
    url = f"https://graph.facebook.com/v19.0/{media_id}"
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}"}
    r = requests.get(url, headers=headers, params={"fields": "url"}, timeout=30)
    r.raise_for_status()
    return r.json().get("url", "")


def _wa_media_bytes(url: str) -> bytes:
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}"}
    r = requests.get(url, headers=headers, timeout=120)
    r.raise_for_status()
    return r.content


def _whisper_transcribe(audio_bytes: bytes, suffix: str = ".ogg") -> str:
    """Отправить байты на Whisper и получить текст."""
    if not ENABLE_AUDIO:
        return ""
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
            f.write(audio_bytes)
            tmp_path = f.name
        with open(tmp_path, "rb") as fh:
            # Совместимо с javarush-прокси: model=whisper-1
            tr = client.audio.transcriptions.create(model="whisper-1", file=fh)
        text = (tr.text or "").strip()
        return text
    except Exception as e:
        return f"[ошибка транскрибации: {e}]"
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass


# -------------------- Webhook --------------------
@app.get("/")
async def root():
    return {"status": "ok", "message": "ИИ ВАТСАП online"}


@app.get("/webhook")
async def verify_webhook(hub_verify_token: str = "", hub_challenge: str = ""):
    if hub_verify_token != VERIFY_TOKEN:
        raise HTTPException(status_code=403)
    return PlainTextResponse(hub_challenge)


@app.post("/webhook")
async def incoming(request: Request):
    body = await request.json()
    try:
        message = body["entry"][0]["changes"][0]["value"]["messages"][0]
        sender = message["from"]
    except Exception:
        return {"status": "ignored"}

    text = ""
    # 1) Если пришёл текст
    if "text" in message and message["text"].get("body"):
        text = message["text"]["body"].strip()

    # 2) Если пришёл голос (аудио)
    elif ENABLE_AUDIO and ("audio" in message or message.get("type") == "audio"):
        try:
            media_id = message.get("audio", {}).get("id")
            if media_id:
                media_url = _wa_media_url(media_id)
                audio_bytes = _wa_media_bytes(media_url)
                text = _whisper_transcribe(audio_bytes, suffix=".ogg") or ""
                if text:
                    log_action(sender, f"VOICE→TEXT: {text}")
                else:
                    text = "[голосовое без текста]"
            else:
                text = "[не удалось получить media_id для аудио]"
        except Exception as e:
            text = f"[ошибка загрузки голосового: {e}]"

    # 3) Прочие типы — просто пометим
    else:
        text = "[неподдерживаемый тип сообщения]"
    log_action(sender, f"IN: {text}")

    cmd = (text or "").strip().lower()

    # --- Команды администратора (только /status и /reload_prompt) ---
    if str(sender).lstrip("+") == str(ADMIN_PHONE).lstrip("+") and cmd.startswith("/"):
        if cmd == "/status":
            send_whatsapp_message(sender, f"AUTO_REPLY: {'ON' if is_user_active(sender) else 'OFF'}")
        elif cmd == "/reload_prompt":
            # промпт перечитывается на лету (если реализовано в твоём prompt.py)
            try:
                from src.prompt import reload_prompt
                reload_prompt()
                send_whatsapp_message(sender, "Промпт перезагружен ✅")
            except Exception:
                send_whatsapp_message(sender, "Перезагрузка промпта не активирована в prompt.py")
        else:
            send_whatsapp_message(sender, "Команда не требуется — используйте переключатель в панели.")
        return {"status": "admin_command"}

    # --- Обычные пользователи: разрешаем только /stop ---
    if cmd == "/stop":
        set_user_state(sender, False)
        send_whatsapp_message(sender, "🛑 Автоответ отключён. Дмитрий свяжется с вами лично.")
        # Синхронизация состояния AUTO → off
        try:
            state_path = Path("data/chat_state.json")
            state_data = {}
            if state_path.exists():
                state_data = json.loads(state_path.read_text(encoding="utf-8"))
            state_data[str(sender)] = False
            state_path.write_text(json.dumps(state_data, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[SYNC] AUTO off для {sender}")
        except Exception as e:
            print(f"[WARN] Не удалось обновить состояние AUTO для {sender}: {e}")
        return {"status": "user_stop"}

    # --- Остальные команды пользователям запрещены ---
    if cmd.startswith("/"):
        send_whatsapp_message(sender, "❌ Эта команда недоступна.")
        return {"status": "forbidden"}

    # --- Если автоответ выключен — сохраняем, но не отвечаем ---
    if not is_user_active(sender):
        memory.add_message(sender, {"role": "user", "content": text})
        log_action(sender, f"IN (OFF): {text}")
        return {"status": "saved_but_inactive"}

    # --- GPT ответ ---
    if not memory.has_history(sender):
        greeting = "👋 Привет! Я ИИ-помощник Дмитрия. Напиши /stop, если хочешь отключить автоответ."
        send_whatsapp_message(sender, greeting)
        set_user_state(sender, True)
        memory.add_message(sender, {"role": "assistant", "content": greeting})
        return {"status": "greeted"}

    memory.add_message(sender, {"role": "user", "content": text})
    prompt_text = build_prompt(memory.get_history(sender))
    answer = generate_gpt_answer(prompt_text)
    send_whatsapp_message(sender, answer)
    memory.add_message(sender, {"role": "assistant", "content": answer})
    log_action(sender, f"OUT: {answer}")
    return {"status": "delivered"}


# -------------------- Dashboard --------------------
class LoginBody(BaseModel):
    password: str


@app.post("/dashboard/login")
async def login(body: LoginBody):
    if body.password != DASHBOARD_PASSWORD:
        raise HTTPException(status_code=401)
    token = str(uuid.uuid4())
    _dashboard_tokens[token] = token
    return {"token": token}


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    return HTMLResponse(content=DASHBOARD_HTML)


@app.get("/dashboard/chats")
async def chats(request: Request):
    _dashboard_auth(request)
    chats = []
    for phone in list_all_phones():
        hist = memory.get_history(phone)
        last = hist[-1] if hist else {}
        chats.append({
            "phone": phone,
            "last_text": (last.get("content") or last.get("text") or ""),
            "timestamp": last.get("timestamp", ""),
        })
    chats.sort(key=lambda x: x["timestamp"], reverse=True)
    return chats


@app.get("/dashboard/chats/{phone}")
async def chat_detail(phone: str, request: Request):
    _dashboard_auth(request)
    return {"phone": phone, "history": memory.get_history(phone), "active": is_user_active(phone)}


class ReplyBody(BaseModel):
    text: str


@app.post("/dashboard/chats/{phone}/reply")
async def reply(phone: str, body: ReplyBody, request: Request):
    _dashboard_auth(request)
    memory.add_message(phone, {"role": "assistant", "content": body.text})
    send_whatsapp_message(phone, body.text)
    log_action(phone, f"MANUAL OUT: {body.text}")
    return {"sent": True}


@app.post("/dashboard/chats/{phone}/toggle")
async def toggle(phone: str, request: Request):
    _dashboard_auth(request)
    new_state = toggle_user_state(phone)
    return {"active": new_state}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)), reload=True)
