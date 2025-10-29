# 🤖 ИИ ВАТСАП v2 (с панелью)
Полностью рабочий WhatsApp-бот на **Python + FastAPI**, интегрированный с **OpenAI GPT** и удобным **веб-интерфейсом** для чтения и управления чатами.

---

## 🚀 Возможности
- 💬 Диалоги с GPT-моделью (`gpt-4o-mini`, `gpt-4o` и др.)
- 🔁 Память до 200 сообщений на пользователя
- 🧠 Поддержка WhatsApp Cloud API от Meta
- 🕹 Веб-панель `/dashboard` для просмотра и ответов вручную
- ⚙️ Переключатель **AUTO on/off** прямо в панели
- 📴 Команда `/stop` выключает автоответ и синхронизирует AUTO → OFF
- 💾 При выключенном автоответе сообщения сохраняются, но бот молчит
- 👨‍💼 Администратор управляет только через панель, без команд

---

## 🧩 Структура проекта
src/  
├── main.py — основной сервер FastAPI  
├── memory.py — хранение истории сообщений  
├── state.py — флаги автоответа  
├── prompt.py — генерация промптов для GPT  
├── logger.py — логирование действий  
├── dashboard_html.py — HTML-код панели управления  
└── setup_check.py — проверка и создание нужных файлов  
data/  
├── chat_memory.json — история сообщений  
├── chat_state.json — состояние автоответов  
├── logs/actions.log  
└── backups/  
.env — настройки окружения  
pyproject.toml — зависимости проекта (Poetry)

---

## ⚙️ Установка и настройка
```bash
git clone https://github.com/snakijr/AI_whatsapp.git
cd AI_whatsapp
poetry install
```

Создай файл `.env` со следующим содержимым:

```ini
# === Meta / WhatsApp API ===
WHATSAPP_TOKEN=EAAXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
WHATSAPP_PHONE_ID=XXXXXXXXXXXXXXX
VERIFY_TOKEN=verify_me

# === OpenAI ===
OPENAI_API_KEY=javcgkAl********mJo=
GPT_MODEL=gpt-4o-mini

# === Admin ===
ADMIN_PHONE=7XXXXXXXXXX
DASHBOARD_PASSWORD=adminpass

# === Server ===
PORT=8000
ENABLE_AUDIO=True
```

---

## ▶️ Запуск
```bash
poetry run uvicorn src.main:app --reload --port 8000
```

После запуска открой панель управления в браузере:

👉 http://127.0.0.1:8000/dashboard  
или, если используешь ngrok:  
👉 https://<твой_ngrok_адрес>.ngrok-free.app/dashboard

---

## 🔐 Вход в панель
Введи пароль из `.env` → `DASHBOARD_PASSWORD`  
После входа появятся:  
- Список чатов (слева)  
- История сообщений (справа)  
- Переключатель **AUTO: on/off**  
- Поле ввода сообщений (Enter — отправка, Alt/Shift+Enter — перенос строки)

---

## 🧠 Команды
| Команда | Кто может | Действие |
|----------|------------|----------|
| `/stop` | Любой пользователь | Выключает автоответ и переключает AUTO → OFF |
| `/status` | Только админ | Показывает состояние автоответа |
| `/reload_prompt` | Только админ | Перечитывает system-prompt |

---

## 💡 Будущие доработки
- 🔔 Telegram-уведомления при новых сообщениях при OFF-режиме  
- 🗂 Фильтр «только неотвеченные»  
- 🧾 Группировка чатов и подсветка новых  
- 📊 Расширенная аналитика активности  

---

## 👨‍💻 Автор
**Дмитрий Колузаев**  
AI-разработчик и маркетолог  
📍 Казахстан  
GitHub: [@snakijr](https://github.com/snakijr)

---

⚡ Проект работает «как швейцарские часы».  
Версия: **ИИ ВАТСАП v2 (с панелью)** — стабильная.
