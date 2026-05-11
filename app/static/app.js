(() => {
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register('/sw.js').catch(() => {});
    });
  }

  let deferredPrompt = null;
  const installBtn = $('#installPwa');
  window.addEventListener('beforeinstallprompt', (event) => {
    event.preventDefault();
    deferredPrompt = event;
    if (installBtn) installBtn.hidden = false;
  });
  installBtn?.addEventListener('click', async () => {
    if (!deferredPrompt) return;
    deferredPrompt.prompt();
    await deferredPrompt.userChoice.catch(() => null);
    deferredPrompt = null;
    installBtn.hidden = true;
  });

  $$('[data-fill]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const input = $('#chatInput') || $('input[name="text"]');
      if (input) {
        input.value = btn.getAttribute('data-fill') || '';
        input.focus();
      }
    });
  });

  const chatScreen = $('.chat-screen');
  const chatForm = $('#chatForm');
  const chatInput = $('#chatInput');
  const chatList = $('#chatList');
  const voiceBtn = $('#voiceBtn');
  const voiceStatus = $('#voiceStatus');
  const userId = chatScreen?.dataset.userId;

  function appendMessage(text, reply, intent = 'ok', confidence = 1, source = 'web') {
    if (!chatList) return;
    const empty = $('.empty', chatList);
    if (empty) empty.remove();
    const user = document.createElement('div');
    user.className = 'message user-msg';
    user.innerHTML = `${source === 'audio' ? '<span class="audio-label">🎙️ Voz</span>' : ''}${escapeHtml(text)}`;
    const bot = document.createElement('div');
    bot.className = 'message bot-msg';
    bot.innerHTML = `<span class="tag">${escapeHtml(intent)} · ${Math.round(confidence * 100)}%</span>${escapeHtml(reply)}`;
    chatList.appendChild(user);
    chatList.appendChild(bot);
    window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
  }

  function escapeHtml(text) {
    return String(text).replace(/[&<>'"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#039;', '"': '&quot;' }[ch]));
  }

  async function sendText(text, source = 'pwa') {
    if (!userId || !text.trim()) return;
    const res = await fetch('/api/chat/messages', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId, text, source })
    });
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();
    appendMessage(text, data.reply, data.intent, data.confidence, source === 'audio' ? 'audio' : 'web');
    return data;
  }

  async function sendTranscript(transcript) {
    if (!userId || !transcript.trim()) return;
    const res = await fetch('/api/audio/transcribe', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId, transcript, source: 'browser-speech' })
    });
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();
    const result = data.result;
    appendMessage(data.transcript, result.reply, result.intent, result.confidence, 'audio');
    return data;
  }

  chatForm?.addEventListener('submit', async (event) => {
    if (!window.fetch || !userId) return; // normal form fallback
    event.preventDefault();
    const text = chatInput.value.trim();
    if (!text) return;
    chatInput.value = '';
    try {
      await sendText(text, 'pwa');
    } catch (err) {
      chatInput.value = text;
      alert('No se pudo guardar. Revisa que el servidor esté activo.');
    }
  });

  function setVoiceStatus(text, show = true) {
    if (!voiceStatus) return;
    voiceStatus.textContent = text;
    voiceStatus.hidden = !show;
  }

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recognition = null;
  if (SpeechRecognition && voiceBtn) {
    recognition = new SpeechRecognition();
    recognition.lang = 'es-EC';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
      voiceBtn.classList.add('recording');
      setVoiceStatus('Escuchando... habla como si mandaras un audio.');
    };
    recognition.onerror = () => {
      voiceBtn.classList.remove('recording');
      setVoiceStatus('No pude escuchar bien. Prueba de nuevo o escribe el mensaje.', true);
      setTimeout(() => setVoiceStatus('', false), 3200);
    };
    recognition.onend = () => {
      voiceBtn.classList.remove('recording');
    };
    recognition.onresult = async (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript || '';
      setVoiceStatus(`Transcrito: ${transcript}`);
      try {
        await sendTranscript(transcript);
        setTimeout(() => setVoiceStatus('', false), 1200);
      } catch (err) {
        setVoiceStatus('Transcribí, pero no pude guardar. Revisa el servidor.', true);
        setTimeout(() => setVoiceStatus('', false), 3500);
      }
    };

    voiceBtn.addEventListener('click', () => recognition.start());
  } else if (voiceBtn) {
    voiceBtn.addEventListener('click', () => {
      setVoiceStatus('Tu navegador no soporta voz directa. Usa Chrome/Android o escribe el mensaje.', true);
      setTimeout(() => setVoiceStatus('', false), 4200);
    });
  }
})();
