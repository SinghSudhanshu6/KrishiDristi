"""
Speech-to-text / text-to-speech wrappers (PDR 7.4 'speech/'). The provider is swappable.
The web simulator uses the browser's built-in speech engine, so nothing is needed there.
For WhatsApp voice notes / phone calls point these env vars at your provider (e.g. a Bhashini / AI4Bharat gateway):
  STT_URL  - POST audio bytes, expects JSON {"text": "..."}   (headers: STT_API_KEY, query: lang=hi-IN)
  TTS_URL  - POST JSON {"text": "...", "lang": "hi-IN"}, returns audio bytes
If unset, transcribe() returns None and the bot politely asks for a text message.
"""
import json
import os
import urllib.parse
import urllib.request


def transcribe(audio_bytes, mime="audio/ogg", lang="hi-IN"):
    url = os.environ.get("STT_URL")
    if not url or not audio_bytes:
        return None
    try:
        req = urllib.request.Request(url + ("&" if "?" in url else "?") + urllib.parse.urlencode({"lang": lang}),
                                     data=audio_bytes, headers={"Content-Type": mime, "Authorization": "Bearer " + os.environ.get("STT_API_KEY", "")})
        with urllib.request.urlopen(req, timeout=20) as r:
            return (json.loads(r.read().decode()).get("text") or "").strip() or None
    except Exception:
        return None


def synthesize(text, lang="hi-IN"):
    url = os.environ.get("TTS_URL")
    if not url:
        return None
    try:
        req = urllib.request.Request(url, data=json.dumps({"text": text, "lang": lang}).encode(),
                                     headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("TTS_API_KEY", "")})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read()
    except Exception:
        return None
