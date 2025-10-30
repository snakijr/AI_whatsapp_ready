# src/prompt.py
import os

PROMPT_PATH = "data/prompt.txt"
CONTEXT_SIZE = int(os.getenv("MEMORY_CONTEXT_SIZE", 30))


def build_prompt(history: list) -> str:
    """Формирует текст промпта для GPT из истории сообщений."""
    system_prompt = _load_prompt()
    if not history:
        return system_prompt

    last_messages = history[-CONTEXT_SIZE:]
    dialog_text = "\n".join(
        [f"{m['role'].capitalize()}: {m['content']}" for m in last_messages]
    )
    return f"{system_prompt}\n\nИстория диалога:\n{dialog_text}"


def _load_prompt() -> str:
    """Всегда загружает системный промпт из файла. Без запасных вариантов."""
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read().strip()
