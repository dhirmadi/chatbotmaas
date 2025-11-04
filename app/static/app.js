const chat = document.getElementById('chat');
const form = document.getElementById('chat-form');
const input = document.getElementById('chat-input');
const debugContent = document.getElementById('debug-content');
const toggleDebug = document.getElementById('toggle-debug');
const uploadBtn = document.getElementById('upload-btn');
const fileInput = document.getElementById('file-input');
const uploadStatus = document.getElementById('upload-status');

function addBubble(role, text, sources=[]) {
  const wrap = document.createElement('div');
  wrap.className = `bubble ${role}`;
  wrap.textContent = text;
  chat.appendChild(wrap);

  if (role === 'bot' && sources.length > 0) {
    const s = document.createElement('div');
    s.className = 'sources';
    const label = document.createTextNode('Sources: ');
    s.appendChild(label);
    sources.forEach((src, idx) => {
      const link = document.createElement('a');
      link.href = '#';
      link.title = src;
      link.textContent = src.split('/').pop();
      s.appendChild(link);
      if (idx < sources.length - 1) s.appendChild(document.createTextNode(', '));
    });
    chat.appendChild(s);
  }

  chat.scrollTop = chat.scrollHeight;
}

function addTyping() {
  const wrap = document.createElement('div');
  wrap.className = 'bubble bot';
  const t = document.createElement('span');
  t.className = 'typing';
  t.innerHTML = '<span class="dot"></span><span class="dot"></span><span class="dot"></span>';
  wrap.appendChild(t);
  chat.appendChild(wrap);
  chat.scrollTop = chat.scrollHeight;
  return wrap;
}

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const msg = input.value.trim();
  if (!msg) return;
  addBubble('user', msg);
  input.value = '';

  const typing = addTyping();
  try {
    const started = Date.now();
    const res = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: msg }),
    });
    const data = await res.json();
    chat.removeChild(typing);
    if (!res.ok) {
      const errMsg = (data.detail || (data.debug && data.debug.llm_error) || 'Request failed');
      addBubble('bot', 'LLM error: ' + errMsg);
    } else {
      addBubble('bot', data.answer || 'No answer', data.sources || []);
    }

    // update debug panel
    const elapsed = Date.now() - started;
    const debug = data.debug || {};
    const llm = debug.llm || {};
    const req = debug.request || {};
    const retr = debug.retrieval || {};
    const debugObj = {
      sent_at: new Date().toISOString(),
      elapsed_ms: elapsed,
      llm_mode: llm.mode,
      llm_endpoint: llm.request && llm.request.endpoint,
      model: llm.request && llm.request.model,
      temperature: llm.request && llm.request.temperature,
      max_tokens: llm.request && llm.request.max_tokens,
      llm_error: debug.llm_error,
      question_chars: req.question_chars,
      context_chars: req.context_chars,
      retrieved_chunks: retr.num_chunks,
      sources: retr.sources,
    };
    debugContent.textContent = JSON.stringify(debugObj, null, 2);
  } catch (err) {
    chat.removeChild(typing);
    const errorMsg = (err && err.message) ? err.message : 'Network error. Please check your connection.';
    addBubble('bot', `Error: ${errorMsg}`);
    console.error('Chat error:', err);
  }
});

toggleDebug && toggleDebug.addEventListener('click', () => {
  const panel = toggleDebug.closest('.debug-panel');
  if (!panel) return;
  if (panel.style.display === 'none') {
    panel.style.display = '';
    toggleDebug.textContent = 'Hide';
  } else {
    panel.style.display = 'none';
    toggleDebug.textContent = 'Show';
  }
});

async function pollJob(jobId) {
  for (let i = 0; i < 60; i++) { // up to ~60s
    const r = await fetch(`/api/upload/${jobId}`);
    const d = await r.json();
    if (d.status === 'done') {
      uploadStatus.textContent = `Ingested ${d.report && d.report.ingested_chunks ? d.report.ingested_chunks : 0} chunks for ${d.namespace}`;
      return;
    }
    if (d.status === 'error') {
      uploadStatus.textContent = `Upload failed: ${d.error || 'unknown error'}`;
      return;
    }
    await new Promise(res => setTimeout(res, 1000));
  }
  uploadStatus.textContent = 'Job timed out. Check server logs.';
}

uploadBtn && uploadBtn.addEventListener('click', async () => {
  const files = fileInput && fileInput.files ? Array.from(fileInput.files) : [];
  if (!files.length) {
    uploadStatus.textContent = 'Select up to 5 files (.md, .txt, .pdf, .docx).';
    return;
  }
  if (files.length > 5) {
    uploadStatus.textContent = 'Too many files (max 5).';
    return;
  }
  const tooBig = files.find(f => f.size > 20 * 1024 * 1024);
  if (tooBig) {
    uploadStatus.textContent = `File too large: ${tooBig.name}`;
    return;
  }
  const fd = new FormData();
  files.forEach(f => fd.append('files', f));
  uploadStatus.textContent = 'Uploading...';
  try {
    const res = await fetch('/api/upload', { method: 'POST', body: fd });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      uploadStatus.textContent = `Upload failed: ${err.detail || res.statusText}`;
      return;
    }
    const data = await res.json();
    uploadStatus.textContent = `Queued job ${data.jobId} for ${data.accepted.length} files...`;
    pollJob(data.jobId);
  } catch (e) {
    uploadStatus.textContent = 'Network error during upload.';
  }
});


