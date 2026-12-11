/**
 * KrishiDristi - WhatsApp & Feature Phone IVR Simulator
 * Interactive simulation of speech-to-text, advisory rule execution,
 * Web Speech API voice synthesis, and DTMF audio tone dialing.
 */

document.addEventListener('DOMContentLoaded', function() {
    initWhatsAppSimulator();
    initIVRDialpad();
});

// Web Audio API context for DTMF beeps
let audioCtx = null;
function playDTMFTone(freq1, freq2, duration = 0.15) {
    try {
        if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        if (audioCtx.state === 'suspended') audioCtx.resume();

        const osc1 = audioCtx.createOscillator();
        const osc2 = audioCtx.createOscillator();
        const gain = audioCtx.createGain();

        osc1.frequency.value = freq1;
        osc2.frequency.value = freq2;

        gain.gain.setValueAtTime(0.12, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + duration);

        osc1.connect(gain);
        osc2.connect(gain);
        gain.connect(audioCtx.destination);

        osc1.start();
        osc2.start();
        osc1.stop(audioCtx.currentTime + duration);
        osc2.stop(audioCtx.currentTime + duration);
    } catch (e) {
        console.warn('AudioContext not allowed or supported', e);
    }
}

// DTMF standard frequencies
const DTMF_FREQS = {
    '1': [697, 1209], '2': [697, 1336], '3': [697, 1477],
    '4': [770, 1209], '5': [770, 1336], '6': [770, 1477],
    '7': [852, 1209], '8': [852, 1336], '9': [852, 1477],
    '*': [941, 1209], '0': [941, 1336], '#': [941, 1477],
};

const CHAT = (function () {
    const el = document.getElementById('chat-data');
    return el ? JSON.parse(el.textContent) : { lang: 'hi', welcome: {}, placeholder: {}, listen: {}, thinking: {}, tts: {}, stt: {}, voice_note: {} };
})();
let currentChatLang = CHAT.lang || 'hi';

function postJSON(url, body) {
    return fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
        .then(r => r.json());
}

// Speak with the browser's speech engine (Awadhi / Bhojpuri use the Hindi voice)
function speakInLang(text, lang) {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const locale = (CHAT.tts && CHAT.tts[lang]) || 'hi-IN';
    const utt = new SpeechSynthesisUtterance(text.replace(/[*_#]/g, ''));
    const voices = window.speechSynthesis.getVoices();
    const v = voices.find(x => x.lang === locale) || voices.find(x => x.lang.startsWith(locale.slice(0, 2)));
    if (v) utt.voice = v;
    utt.lang = locale;
    utt.rate = 0.95;
    window.speechSynthesis.speak(utt);
}

function escapeHtml(t) {
    return String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function initWhatsAppSimulator() {
    const chatContainer = document.getElementById('chat-messages-container');
    const inputField = document.getElementById('chat-user-input');
    const sendBtn = document.getElementById('chat-send-btn');
    const voiceBtn = document.getElementById('chat-voice-btn');
    const langSelect = document.getElementById('chat-lang-select');
    if (!chatContainer) return;

    function L(map) { return (map && (map[currentChatLang] || map.hi)) || ''; }

    function renderWelcome() {
        const w = document.getElementById('chat-welcome');
        if (!w) return;
        const msg = (CHAT.welcome || {})[currentChatLang];
        if (msg) {
            w.innerHTML = `<div class="chat-bubble-bot p-3.5 max-w-[88%] shadow-sm text-xs border border-slate-700/50">
                <p class="leading-relaxed text-slate-200">${msg.greeting}</p>
                <p class="mt-2 text-slate-300">${msg.ask}</p>
                <div class="mt-2.5 p-2 rounded-lg bg-[#111b21] text-emerald-300 text-[11px] font-mono">💡 ${msg.example}</div>
                <div class="text-[10px] text-slate-400 text-right mt-2">09:15 AM</div></div>`;
        }
        if (inputField) inputField.placeholder = L(CHAT.placeholder);
    }

    if (langSelect) {
        langSelect.value = currentChatLang;
        langSelect.addEventListener('change', async function () {
            currentChatLang = this.value;
            renderWelcome();
            try { await postJSON('/api/chat/language/', { language: currentChatLang }); } catch (e) { console.warn(e); }
        });
    }
    renderWelcome();

    function appendUserMessage(msg, isVoice = false) {
        const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        const div = document.createElement('div');
        div.className = 'flex justify-end mb-3';
        div.innerHTML = `
            <div class="chat-bubble-user p-3 max-w-[85%] shadow-sm text-xs md:text-sm">
                ${isVoice ? `
                    <div class="flex items-center gap-2 mb-1.5 pb-1 border-b border-emerald-600/50">
                        <span class="w-6 h-6 rounded-full bg-emerald-800 flex items-center justify-center text-white text-xs">🎙️</span>
                        <span class="font-medium text-[11px] text-emerald-200">${L(CHAT.voice_note)}</span>
                    </div>` : ''}
                <p class="leading-relaxed whitespace-pre-line">${escapeHtml(msg)}</p>
                <div class="text-[10px] text-emerald-200/80 text-right mt-1 flex items-center justify-end gap-1">
                    <span>${time}</span><span class="text-emerald-300">✓✓</span>
                </div>
            </div>`;
        chatContainer.appendChild(div);
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    function appendBotMessage(data) {
        const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        const div = document.createElement('div');
        div.className = 'flex justify-start mb-3';
        div.innerHTML = `
            <div class="chat-bubble-bot p-3.5 max-w-[88%] shadow-sm text-xs md:text-sm border border-slate-700/50">
                <div class="flex items-center justify-between gap-2 mb-2 pb-1.5 border-b border-slate-700 text-emerald-400 font-bold text-xs">
                    <span class="flex items-center gap-1.5"><span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>🌾 KrishiDristi Advisor</span>
                    <button class="speak-btn text-[11px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 hover:bg-emerald-900 border border-emerald-800 flex items-center gap-1">🔊 ${L(CHAT.listen)}</button>
                </div>
                <div class="leading-relaxed whitespace-pre-line text-slate-200 font-medium">${escapeHtml(data.text).replace(/\*([^*]+)\*/g, '<strong>$1</strong>')}</div>
                <div class="flex items-center justify-between mt-2">
                    <span class="fb-wrap text-[11px] text-slate-400">${data.query_id ? `<button class="fb-btn" data-v="1" title="Helpful">👍</button> <button class="fb-btn" data-v="0" title="Not helpful">👎</button>` : ''}</span>
                    <span class="text-[10px] text-slate-400">${time}</span>
                </div>
            </div>`;
        chatContainer.appendChild(div);
        chatContainer.scrollTop = chatContainer.scrollHeight;
        div.querySelector('.speak-btn').addEventListener('click', () => speakInLang(data.speech || data.text, data.language || currentChatLang));
        div.querySelectorAll('.fb-btn').forEach(b => b.addEventListener('click', async function () {
            await postJSON('/api/feedback/', { query_id: data.query_id, helpful: this.dataset.v === '1' });
            this.parentElement.innerHTML = '✓';
        }));
        speakInLang(data.speech || data.text, data.language || currentChatLang);
    }

    async function handleSend(text, isVoice = false) {
        if (!text || text.trim() === '') return;
        appendUserMessage(text, isVoice);
        if (inputField) inputField.value = '';
        const typingDiv = document.createElement('div');
        typingDiv.className = 'flex justify-start mb-3';
        typingDiv.innerHTML = `<div class="chat-bubble-bot px-4 py-2.5 rounded-2xl flex items-center gap-1.5 text-xs text-slate-400">
                <span>${L(CHAT.thinking)}</span>
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-bounce"></span>
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-bounce delay-100"></span>
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-bounce delay-200"></span></div>`;
        chatContainer.appendChild(typingDiv);
        chatContainer.scrollTop = chatContainer.scrollHeight;
        try {
            const data = await postJSON('/api/chat/', { text: text, channel: 'web', language: currentChatLang });
            typingDiv.remove();
            if (data.status === 'success' && data.result) {
                if (data.result.language && data.result.language !== currentChatLang) {   // e.g. farmer typed "English"
                    currentChatLang = data.result.language;
                    if (langSelect) langSelect.value = currentChatLang;
                    renderWelcome();
                }
                appendBotMessage(data.result);
            } else { appendBotMessage({ text: data.error || 'Error' }); }
        } catch (e) {
            typingDiv.remove();
            console.error('API Error', e);
            appendBotMessage({ text: 'Server error / सर्वर में समस्या। Please try again.' });
        }
    }

    if (sendBtn && inputField) {
        sendBtn.addEventListener('click', () => handleSend(inputField.value, false));
        inputField.addEventListener('keypress', (e) => { if (e.key === 'Enter') handleSend(inputField.value, false); });
    }

    // Voice: real speech recognition where the browser supports it, otherwise a sample voice note
    if (voiceBtn) {
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        voiceBtn.addEventListener('click', () => {
            if (SR) {
                const rec = new SR();
                rec.lang = (CHAT.stt && CHAT.stt[currentChatLang]) || 'hi-IN';
                rec.interimResults = false;
                voiceBtn.classList.add('animate-pulse');
                rec.onresult = (ev) => handleSend(ev.results[0][0].transcript, true);
                rec.onend = rec.onerror = () => voiceBtn.classList.remove('animate-pulse');
                try { rec.start(); return; } catch (e) { /* fall through */ }
            }
            const samples = (CHAT.samples && (CHAT.samples[currentChatLang] || CHAT.samples.hi)) || [];
            if (samples.length) handleSend(samples[Math.floor(Math.random() * samples.length)], true);
        });
    }

    document.querySelectorAll('.preset-query-pill').forEach(pill => {
        pill.addEventListener('click', function () { handleSend(this.dataset.query, this.dataset.voice === 'true'); });
    });
}

function initIVRDialpad() {
    const keys = document.querySelectorAll('.dialpad-key');
    const screen = document.getElementById('ivr-screen-display');
    const audioPrompt = document.getElementById('ivr-audio-prompt');
    if (!keys.length) return;
    let path = '';          // keys pressed since the main menu
    let lastAnswerPath = '';

    function show(res) {
        if (audioPrompt) audioPrompt.innerHTML = `<div class="font-bold text-emerald-800 text-xs">${escapeHtml(res.title)}</div>
            <div class="text-xs text-slate-700 mt-1">${escapeHtml(res.speech)}</div>`;
        speakInLang(res.speech, res.language || currentChatLang);
    }
    async function press(k) {
        if (k === '9') { path = lastAnswerPath || ''; }
        else if (k === '#') { path = ''; }
        else { path += k; }
        const res = await postJSON('/api/ivr/', { path: path, language: currentChatLang, channel: 'web' });
        if (screen) screen.innerText = `Key Pressed: [ ${k} ]`;
        if (res.language_changed) { currentChatLang = res.language; const ls = document.getElementById('chat-lang-select'); if (ls) ls.value = res.language; }
        show(res);
        if (res.done) { if (!res.end) lastAnswerPath = path; path = ''; }
        if (res.end) { path = ''; lastAnswerPath = ''; if (screen) screen.innerText = 'Call Terminated'; }
    }
    keys.forEach(key => key.addEventListener('click', function () {
        const d = this.dataset.digit;
        if (DTMF_FREQS[d]) playDTMFTone(DTMF_FREQS[d][0], DTMF_FREQS[d][1]);
        press(d);
    }));

    const triggerCallBtn = document.getElementById('trigger-missed-call-btn');
    if (triggerCallBtn) {
        const label = triggerCallBtn.innerHTML;
        triggerCallBtn.addEventListener('click', async function () {
            this.innerText = (window.KD ? KD.tr('calling', 'Calling Back...') : 'Calling Back...') + ' 📞';
            this.classList.add('bg-emerald-800');
            const res = await postJSON('/api/missedcall/', { language: currentChatLang });
            setTimeout(() => {
                if (screen) screen.innerText = 'Incoming Call: Kisan Advisor (UP Mandi)';
                path = '';
                show(res);
                this.innerHTML = label;
                this.classList.remove('bg-emerald-800');
            }, 1200);
        });
    }
}
