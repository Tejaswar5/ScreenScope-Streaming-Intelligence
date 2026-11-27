(() => {
  const root = document.getElementById('ai-chat-app');
  if (!root) return;
  const $ = (id) => document.getElementById(id);
  const storageKey = 'nci.aiAnalyst.conversations.v1';
  const historyList = $('chat-history-list');
  const messagesEl = $('chat-messages');
  const welcome = $('chat-welcome');
  const scroll = $('chat-scroll');
  const form = $('chat-form');
  const input = $('chat-input');
  const sendButton = $('chat-send');
  const errorEl = $('chat-error');
  const renameButton = $('rename-chat');
  const deleteButton = $('delete-chat');
  let conversations = loadConversations();
  let activeId = conversations[0]?.id || null;
  let busy = false;
  let csrfToken = '';
  const serverCreated = new Set();
  fetch('/api/csrf').then(r => r.json()).then(p => { csrfToken = p.data?.csrf_token || ''; }).catch(() => {});

  function loadConversations() {
    try {
      const stored = JSON.parse(localStorage.getItem(storageKey) || '[]');
      return Array.isArray(stored) ? stored.filter(c => c && typeof c.id === 'string' && Array.isArray(c.messages)).slice(0, 80) : [];
    } catch (_) { return []; }
  }
  function save() { try { localStorage.setItem(storageKey, JSON.stringify(conversations.slice(0, 80))); } catch (_) { showError('Browser storage is full. Delete older conversations to continue.'); } }
  function active() { return conversations.find(c => c.id === activeId) || null; }
  function newConversation() {
    const item = { id: (window.crypto?.randomUUID?.() || `${Date.now()}-${Math.random()}`), title: 'New conversation', createdAt: Date.now(), updatedAt: Date.now(), messages: [] };
    conversations.unshift(item); activeId = item.id; save(); render(); input.focus();
  }
  function safeText(value) { return String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char])); }
  // Minimal safe Markdown presentation. All raw text is escaped before formatting.
  function markdown(value) {
    const escaped = safeText(value);
    const lines = escaped.split('\n');
    let output = '', inList = false;
    for (const line of lines) {
      const match = line.match(/^\s*[-*]\s+(.+)$/);
      if (match) {
        if (!inList) { output += '<ul>'; inList = true; }
        output += `<li>${inlineFormat(match[1])}</li>`;
      } else {
        if (inList) { output += '</ul>'; inList = false; }
        if (line.trim()) output += `<p>${inlineFormat(line)}</p>`;
      }
    }
    if (inList) output += '</ul>';
    return output || '<p></p>';
  }
  function inlineFormat(text) { return text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/`([^`]+)`/g, '<code>$1</code>'); }
  function showError(message) { errorEl.textContent = message; errorEl.hidden = !message; }
  function renderHistory() {
    historyList.replaceChildren();
    if (!conversations.length) {
      const empty = document.createElement('div'); empty.className = 'chat-side-caption'; empty.textContent = 'No conversations yet'; historyList.append(empty); return;
    }
    conversations.forEach(conversation => {
      const button = document.createElement('button'); button.type = 'button'; button.className = `chat-history-item${conversation.id === activeId ? ' active' : ''}`; button.title = conversation.title;
      const span = document.createElement('span'); span.textContent = conversation.title || 'New conversation'; button.append(span);
      button.addEventListener('click', () => { activeId = conversation.id; render(); }); historyList.append(button);
    });
  }
  function addMessageNode(message, index) {
    const wrapper = document.createElement('article'); wrapper.className = `chat-message ${message.role === 'user' ? 'user' : 'assistant'}`;
    const avatar = document.createElement('div'); avatar.className = 'chat-avatar'; avatar.textContent = message.role === 'user' ? 'Y' : 'N';
    const body = document.createElement('div'); body.className = 'chat-message-body';
    const bubble = document.createElement('div'); bubble.className = 'chat-bubble'; bubble.innerHTML = markdown(message.content);
    const meta = document.createElement('div'); meta.className = 'chat-meta';
    const time = document.createElement('span'); time.textContent = new Date(message.createdAt || Date.now()).toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'}); meta.append(time);
    if (message.role !== 'user') {
      const copy = document.createElement('button'); copy.className = 'copy-response'; copy.type = 'button'; copy.textContent = 'Copy response';
      copy.addEventListener('click', async () => { try { await navigator.clipboard.writeText(message.content); copy.textContent = 'Copied'; setTimeout(() => copy.textContent = 'Copy response', 1200); } catch (_) { copy.textContent = 'Copy unavailable'; } }); meta.append(copy);
    }
    body.append(bubble, meta); wrapper.append(avatar, body); messagesEl.append(wrapper);
  }
  function render() {
    renderHistory(); messagesEl.replaceChildren();
    const conversation = active();
    welcome.hidden = Boolean(conversation?.messages?.length);
    (conversation?.messages || []).forEach(addMessageNode);
    renameButton.disabled = !conversation; deleteButton.disabled = !conversation;
    requestAnimationFrame(() => { scroll.scrollTop = scroll.scrollHeight; });
  }
  function setBusy(value) {
    busy = value; sendButton.disabled = value; input.disabled = value;
    if (value) {
      const row = document.createElement('article'); row.className = 'chat-message assistant'; row.id = 'chat-typing-row';
      const avatar = document.createElement('div'); avatar.className = 'chat-avatar'; avatar.textContent = 'N';
      const body = document.createElement('div'); body.className = 'chat-message-body';
      const bubble = document.createElement('div'); bubble.className = 'chat-bubble'; bubble.innerHTML = '<div class="chat-typing" aria-label="Assistant is typing"><i></i><i></i><i></i></div>';
      body.append(bubble); row.append(avatar, body); messagesEl.append(row); scroll.scrollTop = scroll.scrollHeight;
    } else { $('chat-typing-row')?.remove(); input.disabled = false; sendButton.disabled = false; input.focus(); }
  }
  async function sendMessage(text) {
    if (busy || !text.trim()) return;
    if (!active()) newConversation();
    const conversation = active();
    const userMessage = {role:'user', content:text.trim(), createdAt:Date.now()};
    conversation.messages.push(userMessage); conversation.updatedAt = Date.now();
    if (conversation.title === 'New conversation') conversation.title = text.trim().slice(0, 36) + (text.trim().length > 36 ? '…' : '');
    save(); render(); showError(''); setBusy(true);
    const history = conversation.messages.slice(0, -1).slice(-12).map(({role,content}) => ({role,content}));
    try {
      if (!csrfToken) { const csrf = await fetch('/api/csrf').then(r => r.json()); csrfToken = csrf.data?.csrf_token || ''; }
      if (!serverCreated.has(conversation.id)) {
        const created = await fetch('/api/conversations', {method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrfToken},body:JSON.stringify({id:conversation.id,title:conversation.title})});
        if (!created.ok) { const problem=await created.json().catch(()=>({})); throw new Error(problem.message || 'Could not save conversation.'); }
        serverCreated.add(conversation.id);
      }
      const response = await fetch('/api/chat/stream', {method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrfToken},body:JSON.stringify({conversation_id:conversation.id,title:conversation.title,message:userMessage.content,history})});
      if (!response.ok) { const problem=await response.json().catch(()=>({})); throw new Error(problem.message || `Request failed (${response.status}).`); }
      let answer = ''; let meta = {};
      const reader=response.body.getReader(); const decoder=new TextDecoder(); let buffer='';
      while(true) { const {value,done}=await reader.read(); if(done) break; buffer += decoder.decode(value,{stream:true}); const frames=buffer.split('\n\n'); buffer=frames.pop() || ''; for(const frame of frames) { const event=(frame.match(/^event: (.+)$/m)||[])[1]; const raw=(frame.match(/^data: (.+)$/m)||[])[1]; if(!raw) continue; const data=JSON.parse(raw); if(event==='delta') answer += data.text || ''; if(event==='done') meta=data; } }
      conversation.messages.push({role:'assistant', content:answer || 'I could not create a response.', createdAt:Date.now(), mode:meta.mode, sources:meta.sources || []});
      conversation.updatedAt = Date.now(); save();
      const modeLabel = meta.mode === 'ai' ? `Live AI · ${meta.provider}` : meta.mode === 'catalog_fallback' ? 'Catalog fallback' : 'Catalog intelligence';
      $('chat-subtitle').textContent = modeLabel;
    } catch (error) { showError(error.message || 'Unable to reach the assistant. Check that Flask is running and try again.'); }
    finally { setBusy(false); render(); }
  }
  form.addEventListener('submit', event => { event.preventDefault(); const text = input.value; if (!text.trim()) return; input.value = ''; input.style.height = 'auto'; sendMessage(text); });
  input.addEventListener('input', () => { input.style.height = 'auto'; input.style.height = `${Math.min(input.scrollHeight, 140)}px`; });
  input.addEventListener('keydown', event => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); form.requestSubmit(); } });
  $('new-chat').addEventListener('click', newConversation);
  $('rename-chat').addEventListener('click', async () => { const conversation = active(); if (!conversation) return; const title = window.prompt('Rename this conversation:', conversation.title); if (title && title.trim()) { conversation.title = title.trim().slice(0, 60); save(); if(serverCreated.has(conversation.id)) await fetch(`/api/conversations/${encodeURIComponent(conversation.id)}`,{method:'PATCH',headers:{'Content-Type':'application/json','X-CSRF-Token':csrfToken},body:JSON.stringify({title:conversation.title})}); renderHistory(); } });
  $('delete-chat').addEventListener('click', async () => { const conversation = active(); if (!conversation) return; if (!window.confirm(`Delete “${conversation.title}”? This removes the saved conversation.`)) return; if(serverCreated.has(conversation.id)) await fetch(`/api/conversations/${encodeURIComponent(conversation.id)}`,{method:'DELETE',headers:{'X-CSRF-Token':csrfToken}}); serverCreated.delete(conversation.id); conversations = conversations.filter(item => item.id !== activeId); activeId = conversations[0]?.id || null; save(); render(); });
  document.querySelectorAll('[data-prompt]').forEach(button => button.addEventListener('click', () => sendMessage(button.dataset.prompt || '')));
  fetch('/api/chat/status').then(response => response.json()).then(payload => { const data = payload.data || {}; $('chat-mode-label').textContent = data.mode === 'ai' ? `Live AI · ${data.provider}` : 'Catalog assistant · Local mode'; }).catch(() => { $('chat-mode-label').textContent = 'Assistant status unavailable'; });
  async function syncServerHistory() {
    try {
      const response=await fetch('/api/conversations'); if(!response.ok) return;
      const payload=await response.json();
      for (const item of (payload.data || []).slice(0,80)) {
        serverCreated.add(item.id);
        const detail=await fetch(`/api/conversations/${encodeURIComponent(item.id)}`);
        if(!detail.ok) continue;
        const data=(await detail.json()).data;
        const messages=(data.messages || []).map(m=>({role:m.role,content:m.content,createdAt:(m.created_at||0)*1000,mode:m.metadata?.mode,sources:m.metadata?.sources||[]}));
        const existing=conversations.find(c=>c.id===item.id);
        const merged={id:item.id,title:item.title,createdAt:item.created_at*1000,updatedAt:item.updated_at*1000,messages};
        if(existing) Object.assign(existing,merged); else conversations.push(merged);
      }
      conversations.sort((a,b)=>(b.updatedAt||0)-(a.updatedAt||0));
      if(!activeId && conversations.length) activeId=conversations[0].id;
      save(); render();
    } catch (_) { /* Local cached conversations remain available offline. */ }
  }
  render(); syncServerHistory();
})();
