DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>ИИ WhatsApp Dashboard</title>
<style>
  :root { --bg:#0f172a; --panel:#1e293b; --border:#334155; --text:#e5e7eb; --muted:#94a3b8; --bubble1:#1e40af; --bubble2:#0f766e; --primary:#3b82f6; }
  * { box-sizing: border-box; }
  body { margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,Ubuntu,Cantarell,'Helvetica Neue',Arial; background:var(--bg); color:var(--text); overflow:hidden; }
  .wrap { display:flex; height:100vh; width:100vw; }

  /* Левая панель */
  .sidebar { width:300px; background:var(--panel); border-right:1px solid var(--border); overflow-y:auto; flex-shrink:0; }
  .sidebar-header { padding:12px 16px; border-bottom:1px solid var(--border); font-weight:600; }
  .chatlist-item { padding:12px 16px; border-bottom:1px solid var(--border); cursor:pointer; }
  .chatlist-item:hover { background:#29324140; }
  .chatlist-item.active { background:#334155; }
  .chatlist-item .phone { font-weight:600; color:#fff; }
  .chatlist-item .last { font-size:13px; color:var(--muted); margin-top:4px; white-space:nowrap; text-overflow:ellipsis; overflow:hidden; }

  /* Правая часть */
  .main { flex:1; display:flex; flex-direction:column; min-width:0; }
  .header { padding:12px 16px; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center;}
  .header .phone { font-weight:600; color:#fff; }
  .header .auto { font-size:13px; color:var(--muted); cursor:pointer; }
  .messages { flex:1; overflow-y:auto; padding:16px; display:flex; flex-direction:column; gap:12px; }
  .bubble { max-width:70%; padding:12px 14px; border-radius:12px; font-size:14px; line-height:1.4; white-space:pre-wrap; word-wrap:break-word; overflow-wrap:anywhere; }
  .bubble.user { background:var(--bubble1); margin-right:auto; border-bottom-left-radius:4px;}
  .bubble.assistant { background:var(--bubble2); margin-left:auto; border-bottom-right-radius:4px; }
  .bubble .ts { font-size:11px; color:#d1d5db; margin-top:8px; text-align:right; }
  .composer { border-top:1px solid var(--border); padding:16px; display:flex; gap:8px; background:var(--panel); }
  .composer textarea { flex:1; background:var(--bg); color:#fff; border:1px solid var(--border); border-radius:8px; padding:10px; font-size:14px; line-height:1.4; resize:none; height:64px; }
  .composer button { background:var(--primary); color:#fff; border:0; border-radius:8px; padding:0 16px; font-size:14px; font-weight:600; cursor:pointer; }

  /* Оверлей логина */
  .login-overlay{position:fixed;inset:0;background:rgba(15,23,42,.96);display:flex;align-items:center;justify-content:center;z-index:9999;}
  .login-card{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:24px;min-width:280px;display:flex;flex-direction:column;gap:12px;color:#fff;}
  .login-card input{background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:10px;color:#fff;}
  .login-card button{background:var(--primary);color:#fff;border:0;border-radius:8px;padding:10px 16px;font-size:14px;font-weight:600;cursor:pointer;}
  .err{font-size:12px;color:#f87171;display:none}
</style>
</head>
<body>

<!-- ЛОГИН -->
<div class="login-overlay" id="login">
  <div class="login-card">
    <div style="font-weight:600;font-size:16px;">Вход в панель</div>
    <div style="font-size:13px;color:var(--muted);">Пароль администратора (DASHBOARD_PASSWORD)</div>
    <input id="pwd" type="password" placeholder="Пароль" />
    <button onclick="doLogin()">Войти</button>
    <div id="login-error" class="err">Неверный пароль</div>
  </div>
</div>

<!-- ОСНОВНОЙ ИНТЕРФЕЙС -->
<div class="wrap" id="app" style="display:none">
  <div class="sidebar">
    <div class="sidebar-header">Чаты</div>
    <div id="sidebar"></div>
  </div>
  <div class="main">
    <div class="header">
      <div>
        <div class="phone" id="chatPhone">—</div>
        <div class="auto" id="autoState">AUTO: off</div>
      </div>
    </div>
    <div class="messages" id="messages"></div>
    <div class="composer">
      <textarea id="msgInput" placeholder="Написать сообщение... (Enter — отправить, Alt+Enter / Shift+Enter — перенос)"></textarea>
      <button onclick="sendMsg()">Отправить</button>
    </div>
  </div>
</div>

<script>
let AUTH_TOKEN = '';
let currentPhone = '';

function showLogin(){ document.getElementById('login').style.display='flex'; document.getElementById('app').style.display='none'; }
function showApp(){ document.getElementById('login').style.display='none'; document.getElementById('app').style.display='flex'; }

async function api(path, opts={}){
  opts.headers = opts.headers || {};
  if (AUTH_TOKEN) opts.headers['Authorization'] = 'Bearer ' + AUTH_TOKEN;
  const res = await fetch(path, opts);
  if (res.status === 401) { showLogin(); throw new Error('401'); }
  if (!res.ok) { throw new Error('HTTP '+res.status); }
  return await res.json();
}

async function doLogin(){
  const pwd = document.getElementById('pwd').value.trim();
  const res = await fetch('/dashboard/login', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({password:pwd})
  });
  if (res.ok){
    const data = await res.json();
    AUTH_TOKEN = data.token;
    document.getElementById('login-error').style.display='none';
    showApp();
    refreshChats();
  } else {
    document.getElementById('login-error').style.display='block';
  }
}

async function refreshChats(){
  try{
    const chats = await api('/dashboard/chats');
    const sb = document.getElementById('sidebar');
    sb.innerHTML = '';
    if (chats.length === 0){
      const empty = document.createElement('div');
      empty.style.cssText='padding:12px 16px;color:var(--muted);';
      empty.textContent='Нет чатов';
      sb.appendChild(empty);
      document.getElementById('chatPhone').innerText='—';
      document.getElementById('messages').innerHTML='';
      return;
    }
    chats.forEach(ch=>{
      const div = document.createElement('div');
      div.className='chatlist-item'+(ch.phone===currentPhone?' active':'');
      div.onclick=()=>selectChat(ch.phone);
      div.innerHTML = '<div class="phone">'+ch.phone+'</div>'+
                      '<div class="last">'+(ch.last_text||'')+'</div>';
      sb.appendChild(div);
    });
    if(!currentPhone){ selectChat(chats[0].phone); }
  }catch(e){}
}

async function selectChat(phone){
  currentPhone = phone;
  try{
    const data = await api('/dashboard/chats/'+phone);
    document.getElementById('chatPhone').innerText = phone;
    document.getElementById('autoState').innerText = data.active ? 'AUTO: on' : 'AUTO: off';
    document.getElementById('autoState').onclick = toggleAuto;

    const box = document.getElementById('messages');
    const nearBottom = (box.scrollHeight - box.scrollTop - box.clientHeight) < 60;
    box.innerHTML='';
    data.history.forEach(m=>{
      const div = document.createElement('div');
      div.className='bubble '+(m.role==='user'?'user':'assistant');
      div.innerHTML = '<div>'+escapeHtml(m.content||m.text||'')+'</div>'+
                      '<div class="ts">'+(m.timestamp||'')+'</div>';
      box.appendChild(div);
    });
    if (nearBottom) box.scrollTop = box.scrollHeight;
    Array.from(document.querySelectorAll('.chatlist-item')).forEach(el=>{
      el.classList.toggle('active', el.querySelector('.phone')?.textContent===phone);
    });
  }catch(e){}
}

async function toggleAuto(){
  try{
    await api('/dashboard/chats/'+currentPhone+'/toggle', {method:'POST'});
    selectChat(currentPhone);
  }catch(e){}
}

async function sendMsg(){
  const ta = document.getElementById('msgInput');
  const txt = ta.value;
  if(!txt.trim()) return;
  ta.value = '';
  try{
    await api('/dashboard/chats/'+currentPhone+'/reply', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({text:txt})
    });
    selectChat(currentPhone);
  }catch(e){}
}

function escapeHtml(s){return (s||'').replace(/[&<>'"]/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}

// Enter — отправить; Alt+Enter или Shift+Enter — перенос строки
document.addEventListener('keydown', (e)=>{
  const ta = document.getElementById('msgInput');
  if (document.activeElement === ta){
    if (e.key === 'Enter' && !e.altKey && !e.shiftKey && !e.ctrlKey && !e.metaKey){
      e.preventDefault(); sendMsg();
    }
    if (e.key === 'Enter' && (e.altKey || e.shiftKey)){
      return; // разрешаем стандартный перенос строки
    }
  }
});

// автообновление
setInterval(()=>{
  if(currentPhone){ selectChat(currentPhone); }
  else if (AUTH_TOKEN){ refreshChats(); }
},4000);

// окно логина сразу
window.addEventListener('DOMContentLoaded', ()=>{ showLogin(); });
</script>
</body>
</html>"""
