# src/memory.py
import os
import json
from datetime import datetime

DATA_PATH = "data/chat_memory.json"
MEMORY_LIMIT = int(os.getenv("MEMORY_LIMIT_MESSAGES", 200))


class ChatMemory:
    """Хранит историю сообщений по пользователям (до 200 последних)."""

    def __init__(self):
        os.makedirs("data", exist_ok=True)
        if not os.path.exists(DATA_PATH):
            with open(DATA_PATH, "w", encoding="utf-8") as f:
                json.dump({}, f)

    def _load(self) -> dict:
        try:
            with open(DATA_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _save(self, data: dict):
        with open(DATA_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def add_message(self, user_id: str, message: dict):
        """Добавляет сообщение в память."""
        data = self._load()
        if user_id not in data:
            data[user_id] = []
        data[user_id].append({
            "timestamp": datetime.now().isoformat(),
            **message
        })
        # ограничиваем историю
        if len(data[user_id]) > MEMORY_LIMIT:
            data[user_id] = data[user_id][-MEMORY_LIMIT:]
        self._save(data)

    def get_history(self, user_id: str) -> list:
        """Возвращает историю сообщений пользователя."""
        data = self._load()
        return data.get(user_id, [])

    def has_history(self, user_id: str) -> bool:
        """Проверяет, есть ли история у пользователя."""
        data = self._load()
        return bool(data.get(user_id))
