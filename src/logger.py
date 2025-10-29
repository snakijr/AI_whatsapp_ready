# src/logger.py
import os
import json
from datetime import datetime, timedelta

LOG_DIR = "data/logs"
LOG_FILE = os.path.join(LOG_DIR, "actions.log")
ENABLE_LOGGING = os.getenv("ENABLE_LOGGING", "True").lower() == "true"
RETENTION_DAYS = int(os.getenv("LOG_RETENTION_DAYS", 30))


def log_action(user_id: str, action: str):
    """Записывает действие пользователя в лог."""
    if not ENABLE_LOGGING:
        return

    os.makedirs(LOG_DIR, exist_ok=True)
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "user_id": user_id,
        "action": action
    }

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")

    cleanup_logs()


def cleanup_logs():
    """Очищает старые записи в логах."""
    if not os.path.exists(LOG_FILE):
        return

    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()

        threshold = datetime.now() - timedelta(days=RETENTION_DAYS)
        filtered = []
        for line in lines:
            try:
                entry = json.loads(line)
                if datetime.fromisoformat(entry["timestamp"]) > threshold:
                    filtered.append(line)
            except Exception:
                continue

        with open(LOG_FILE, "w", encoding="utf-8") as f:
            f.writelines(filtered)
    except Exception:
        pass
