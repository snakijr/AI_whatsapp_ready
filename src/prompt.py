# src/prompt.py
import os

PROMPT_PATH = "data/prompt.txt"
CONTEXT_SIZE = int(os.getenv("MEMORY_CONTEXT_SIZE", 30))


def build_prompt(history: list) -> str:
    """Формирует единый текст промпта для GPT из истории сообщений."""
    system_prompt = _load_prompt()
    if not history:
        return system_prompt

    last_messages = history[-CONTEXT_SIZE:]
    dialog_text = "\n".join(
        [f"{m['role'].capitalize()}: {m['content']}" for m in last_messages]
    )

    return f"{system_prompt}\n\nИстория диалога:\n{dialog_text}"


def _load_prompt() -> str:
    """Загружает системный промпт из файла или возвращает дефолтный."""
    try:
        with open(PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return (
            "Поздоровайся, скажи что ты ИИ помощник Дмитрия, так как у него много дел и он часто занят.\n"
            "Если хотят пообщаться с Дмитрием, та пусть напишут команду /stop.\n"
            "Если хотят пообщаться с тобой, пусть напишут сообщение текстовое или голосовое.\n"
            "Общайся дружелюбно в деловой этике. Старайся отвечать кратко, где это возможно.\n"
            "Дмитрий занимается контекстной рекламой (Google, Yandex), "
            "таргетом в Facebook, Instagram, TikTok, "
            "а также пишет программы на Python (боты, парсеры и утилиты для бизнеса)."
        )
