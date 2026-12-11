"""
WhatsApp Cloud API channel (PDR 7.2): webhook verify (GET), receive text / voice notes (POST), send replies.
Env: WHATSAPP_VERIFY_TOKEN, WHATSAPP_TOKEN, WHATSAPP_PHONE_ID, WHATSAPP_APP_SECRET (signature check).
Without WHATSAPP_TOKEN the reply is stored in the Notification outbox instead of being sent (safe for local testing).
"""
import hashlib
import hmac
import json
import os
import urllib.request

from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .. import chat, i18n, speech
from ..models import Farmer, Notification

GRAPH = "https://graph.facebook.com/v19.0"


def _graph(path, payload=None, raw=False):
    token = os.environ.get("WHATSAPP_TOKEN", "")
    req = urllib.request.Request(path if path.startswith("http") else f"{GRAPH}/{path}",
                                 data=json.dumps(payload).encode() if payload is not None else None,
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        body = r.read()
        return body if raw else json.loads(body.decode())


def send_text(farmer, text):
    """Send (or queue) a WhatsApp text. Returns the Notification row."""
    n = Notification.objects.create(farmer=farmer, channel="whatsapp", text=text)
    if os.environ.get("WHATSAPP_TOKEN") and os.environ.get("WHATSAPP_PHONE_ID"):
        try:
            _graph(f"{os.environ['WHATSAPP_PHONE_ID']}/messages", {
                "messaging_product": "whatsapp", "to": farmer.phone if farmer.phone.startswith("91") else "91" + farmer.phone[-10:],
                "type": "text", "text": {"body": text[:4000]}})
            n.sent, n.detail = True, "sent"
        except Exception as e:  # outside the 24h window a template is required - see README
            n.detail = f"send failed: {e}"[:200]
        n.save()
    else:
        n.detail = "queued (WHATSAPP_TOKEN not set)"
        n.save()
    return n


def _voice_to_text(media_id, lang):
    try:
        info = _graph(media_id)
        audio = _graph(info["url"], raw=True)
        return speech.transcribe(audio, info.get("mime_type", "audio/ogg"), i18n.TTS_LOCALE.get(lang, "hi-IN"))
    except Exception:
        return None


def _valid_signature(request):
    secret = os.environ.get("WHATSAPP_APP_SECRET")
    if not secret:
        return True
    sig = request.headers.get("X-Hub-Signature-256", "")
    good = "sha256=" + hmac.new(secret.encode(), request.body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, good)


@csrf_exempt
def webhook(request):
    if request.method == "GET":  # Meta verification handshake
        if request.GET.get("hub.mode") == "subscribe" and request.GET.get("hub.verify_token") == os.environ.get("WHATSAPP_VERIFY_TOKEN", "krishidristi-verify"):
            return HttpResponse(request.GET.get("hub.challenge", ""))
        return HttpResponseForbidden("bad verify token")
    if request.method != "POST":
        return HttpResponse(status=405)
    if not _valid_signature(request):
        return HttpResponseForbidden("bad signature")
    try:
        data = json.loads(request.body.decode())
    except ValueError:
        return JsonResponse({"status": "bad json"}, status=400)
    handled = 0
    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            for msg in change.get("value", {}).get("messages", []):
                phone = msg.get("from", "")[-10:]
                if not phone:
                    continue
                farmer, _ = Farmer.objects.get_or_create(phone=phone)  # auto-register (consent captured by first message)
                kind = msg.get("type")
                if kind == "text":
                    text = msg["text"]["body"]
                elif kind == "audio":
                    text = _voice_to_text(msg["audio"]["id"], farmer.language)
                    if not text:
                        send_text(farmer, i18n.t("voice_unsupported", farmer.language))
                        continue
                elif kind == "interactive":
                    r = msg["interactive"].get("button_reply") or msg["interactive"].get("list_reply") or {}
                    text = r.get("title") or r.get("id", "")
                else:
                    continue
                res = chat.handle_query(farmer, text, channel="whatsapp")
                send_text(farmer, res["text"])
                handled += 1
    return JsonResponse({"status": "ok", "handled": handled})
