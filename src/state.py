# src/state.py
import os
import json

STATE_PATH = "data/chat_state.json"


def _load_state() -> dict:
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _save_state(data: dict):
    os.makedirs("data", exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def is_user_active(user_id: str) -> bool:
    """Возвращает True, если пользователь активен (ИИ отвечает)."""
    data = _load_state()
    return data.get(user_id, True)


def set_user_state(user_id: str, active: bool):
    """Устанавливает статус активности пользователя."""
    data = _load_state()
    data[user_id] = active
    _save_state(data)


def toggle_user_state(user_id: str) -> bool:
    """Инвертирует состояние пользователя (используется для /start и /stop)."""
    data = _load_state()
    new_state = not data.get(user_id, True)
    data[user_id] = new_state
    _save_state(data)
    return new_state
