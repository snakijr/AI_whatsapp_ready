# src/setup_check.py
import os
import json

def ensure_structure():
    """Создаёт базовые папки и файлы проекта ИИ ВАТСАП."""
    paths = [
        "data",
        "data/logs",
        "data/backups",
        "data/tmp",
        "data/audio"
    ]
    for p in paths:
        os.makedirs(p, exist_ok=True)

    files = {
        "data/chat_memory.json": {},
        "data/chat_state.json": {},
        "data/logs/actions.log": "",
        "data/prompt.txt": ""
    }

    for path, default_content in files.items():
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                if isinstance(default_content, dict):
                    json.dump(default_content, f, ensure_ascii=False, indent=2)
                else:
                    f.write(default_content)

if __name__ == "__main__":
    ensure_structure()
    print("✅ Структура проекта ИИ ВАТСАП проверена и готова к работе.")
