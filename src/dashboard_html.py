# src/dashboard_html.py
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <title>ИИ WhatsApp Dashboard</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    body {
      margin: 0;
      font-family: Inter, sans-serif;
      background-color: #0d1117;
      color: #e6edf3;
      display: flex;
      height: 100vh;
      overflow: hidden;
    }
    .sidebar {
      width: 280px;
      background-color: #161b22;
      border-right: 1px solid #30363d;
      display: flex;
      flex-direction: column;
      padding: 10px;
    }
    .sidebar h2 {
      margin: 10px 0;
      font-size: 18px;
      text-align: center;
    }
    .chat-list {
      flex: 1;
      overflow-y: auto;
    }
    .chat-item {
      padding: 10px;
      border-radius: 6px;
      margin-bottom: 6px;
      cursor: pointer;
      transition: background 0.2s;
    }
    .chat-item:hover {
      background: #21262d;
    }
    .chat-item.active {
      background: #238636;
    }
    .main {
      flex: 1;
      display: flex;
      flex-direction: column;
    }
    .top-bar {
      background: #161b22;
      padding: 10px;
      border-bottom: 1px solid #30363d;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .messages {
      flex: 1;
      overflow-y: auto;
      padding: 15px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .msg {
      max-width: 80%;
      padding: 10px;
      border-radius: 8px;
      white-space: pre-wrap;
      word-wrap: break-word;
    }
    .msg.user {
      align-self: flex-start;
      background: #1f6feb;
    }
    .msg.assistant {
      align-self: flex-end;
      background: #238636;
    }
    .input-bar {
      display: flex;
      border-top: 1px solid #30363d;
      padding: 10px;
      background: #161b22;
    }
    textarea {
      flex: 1;
      resize: none;
      background: #0d1117;
      border: 1px solid #30363d;
      color: #e6edf3;
      border-radius: 6px;
      padding: 8px;
      font-family: inherit;
    }
    button {
      margin-left: 8px;
      background: #238636;
      border: none;
      color: white;
      border-radius: 6px;
      padding: 8px 14px;
      cursor: pointer;
      font-weight: 600;
    }
    button:hover {
      background: #2ea043;
    }
  </style>
</head>
<body>
  <div class="sidebar">
    <h2>Чаты</h2>
    <div class="chat-list" id="chat-list"></div>
  </div>

  <div class="main">
    <div class="top-bar">
      <div id="chat-title">Выберите чат</div>
      <div>
        <button id="toggle-btn">AUTO: OFF</button>
        <button id="reload-btn">♻️ Перезагрузить промпт</button>
      </div>
    </div>
    <div class="messages" id="messages"></div>
    <div class="input-bar">
      <textarea id="msg-input" rows="2" placeholder="Написать сообщение... (Enter — отправить, Alt+Enter — перенос)"></textarea>
      <button id="send-btn">Отправить</button>
    </div>
  </div>

  <script>
    let token = "";
    let currentPhone = null;
    let autoActive = false;

    async function login() {
      const pass = prompt("Введите пароль для входа:");
      const res = await fetch("/dashboard/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password: pass })
      });
      if (!res.ok) {
        alert("Неверный пароль");
        return login();
      }
      token = (await res.json()).token;
      loadChats();
    }

    async function loadChats() {
      const res = await fetch("/dashboard/chats", { headers: { Authorization: "Bearer " + token } });
      const chats = await res.json();
      const list = document.getElementById("chat-list");
      list.innerHTML = "";
      chats.forEach(c => {
        const div = document.createElement("div");
        div.className = "chat-item";
        div.textContent = c.phone + " — " + c.last_text;
        div.onclick = () => openChat(c.phone, div);
        list.appendChild(div);
      });
    }

    async function openChat(phone, element) {
      document.querySelectorAll(".chat-item").forEach(e => e.classList.remove("active"));
      element.classList.add("active");
      currentPhone = phone;
      const res = await fetch(`/dashboard/chats/${phone}`, { headers: { Authorization: "Bearer " + token } });
      const data = await res.json();
      document.getElementById("chat-title").textContent = phone;
      autoActive = data.active;
      updateToggleBtn();
      const msgs = document.getElementById("messages");
      msgs.innerHTML = "";
      data.history.forEach(m => {
        const div = document.createElement("div");
        div.className = "msg " + m.role;
        div.textContent = m.content;
        msgs.appendChild(div);
      });
      msgs.scrollTop = msgs.scrollHeight;
    }

    async function sendMessage() {
      const input = document.getElementById("msg-input");
      const text = input.value.trim();
      if (!text || !currentPhone) return;
      input.value = "";
      await fetch(`/dashboard/chats/${currentPhone}/reply`, {
        method: "POST",
        headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" },
        body: JSON.stringify({ text })
      });
      openChat(currentPhone, document.querySelector(".chat-item.active"));
    }

    async function toggleAuto() {
      if (!currentPhone) return;
      const res = await fetch(`/dashboard/chats/${currentPhone}/toggle`, {
        method: "POST",
        headers: { Authorization: "Bearer " + token }
      });
      const data = await res.json();
      autoActive = data.active;
      updateToggleBtn();
    }

    async function reloadPrompt() {
      const confirmReload = confirm("Перезагрузить промпт и очистить память чатов?");
      if (!confirmReload) return;
      await fetch("/webhook", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ reload_prompt: true }) });
      alert("Промпт и память обновлены ✅");
    }

    function updateToggleBtn() {
      const btn = document.getElementById("toggle-btn");
      btn.textContent = "AUTO: " + (autoActive ? "ON" : "OFF");
      btn.style.background = autoActive ? "#238636" : "#6e7681";
    }

    document.getElementById("send-btn").onclick = sendMessage;
    document.getElementById("toggle-btn").onclick = toggleAuto;
    document.getElementById("reload-btn").onclick = reloadPrompt;

    document.getElementById("msg-input").addEventListener("keydown", e => {
      if (e.key === "Enter" && !e.altKey) {
        e.preventDefault();
        sendMessage();
      } else if (e.key === "Enter" && e.altKey) {
        e.preventDefault();
        const textarea = e.target;
        const start = textarea.selectionStart;
        const end = textarea.selectionEnd;
        textarea.value = textarea.value.substring(0, start) + "\\n" + textarea.value.substring(end);
        textarea.selectionStart = textarea.selectionEnd = start + 1;
      }
    });

    login();
  </script>
</body>
</html>
"""
