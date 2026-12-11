"""
Missed-call + IVR webhooks (PDR 7.3). Responses use Twilio-style TwiML XML, which Exotel's
"Connect to a URL / Gather" applets and most Indian providers can mimic. Adapt the XML here for your provider.

  POST /webhooks/missedcall/   provider sends caller number -> we register the farmer and ask provider to call back
  GET/POST /ivr/start/         call answered -> greeting + menu
  GET/POST /ivr/menu/?path=..  digits pressed -> next prompt
Env: IVR_CALLBACK_URL (provider outbound-call API), IVR_API_KEY. Unset = callback is only logged.
"""
import json
import os
import urllib.request
from xml.sax.saxutils import escape

from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .. import chat, i18n, ivr
from ..models import Farmer

LANG_TAG = {"hi": "hi-IN", "en": "en-IN", "aw": "hi-IN", "bh": "hi-IN"}


def _xml(body):
    return HttpResponse(f'<?xml version="1.0" encoding="UTF-8"?><Response>{body}</Response>', content_type="text/xml")


def _caller(request):
    num = request.POST.get("From") or request.GET.get("From") or request.POST.get("CallFrom") or request.GET.get("caller") or ""
    return "".join(c for c in num if c.isdigit())[-10:]


@csrf_exempt
def missed_call(request):
    phone = _caller(request)
    if len(phone) != 10:
        return JsonResponse({"status": "error", "error": "no caller number"}, status=400)
    farmer, _ = Farmer.objects.get_or_create(phone=phone)
    sent = False
    url = os.environ.get("IVR_CALLBACK_URL")
    if url:
        try:
            req = urllib.request.Request(url, data=json.dumps({"to": phone}).encode(),
                                         headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("IVR_API_KEY", "")})
            urllib.request.urlopen(req, timeout=15)
            sent = True
        except Exception:
            sent = False
    return JsonResponse({"status": "ok", "farmer": farmer.id, "callback_requested": sent})


def _speak(res):
    tag = LANG_TAG.get(res.get("lang", "hi"), "hi-IN")
    return f'<Say language="{tag}">{escape(res["speech"])}</Say>'


@csrf_exempt
def start(request):
    phone = _caller(request) or "0000000000"
    farmer, _ = Farmer.objects.get_or_create(phone=phone)
    if not farmer.language_chosen:  # first call: ask language, then continue the normal menu
        res = ivr.step(farmer, "*", farmer.language)
        return _xml(f'<Gather numDigits="1" action="/ivr/menu/?path=*&amp;From={phone}" method="POST">{_speak(res)}</Gather>')
    res = ivr.step(farmer, "", farmer.language)
    return _xml(f'<Gather numDigits="1" action="/ivr/menu/?path=&amp;From={phone}" method="POST">{_speak(res)}</Gather>')


@csrf_exempt
def menu(request):
    phone = _caller(request) or "0000000000"
    farmer, _ = Farmer.objects.get_or_create(phone=phone)
    digit = (request.POST.get("Digits") or request.GET.get("Digits") or "")[:1]
    path = "".join(c for c in request.GET.get("path", "") if c in "0123456789*")[:6]
    if digit == "9":
        path = request.GET.get("last", "")
    else:
        path += digit
    res = ivr.step(farmer, path, farmer.language)
    if res.get("lang_changed") or (path[:1] == "*" and len(path) == 2):
        farmer.language_chosen = True
        farmer.save(update_fields=["language_chosen"])
    if res["end"]:
        return _xml(_speak(res) + "<Hangup/>")
    nxt = "" if res["done"] else path
    last = path if res["done"] else request.GET.get("last", "")
    return _xml(f'<Gather numDigits="1" action="/ivr/menu/?path={nxt}&amp;last={last}&amp;From={phone}" method="POST">{_speak(res)}</Gather>')
