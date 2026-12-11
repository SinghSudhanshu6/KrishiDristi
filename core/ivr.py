"""
IVR / missed-call menu logic (PDR 7.3). One pure function walks the keys pressed so far and
returns what to say next - the same function serves the web keypad simulator and the telephony webhooks.

Keys: 1 prices, 2 best mandi, 3 MSP, 4 price alert, 9 repeat, 0 end, * change language.
After 1-4 the caller picks a crop with keys 1-8 (potato, onion, tomato, wheat, paddy, mustard, maize, arhar).
"""
from . import chat, engine, i18n
from .i18n import inr, t
from .models import Crop

CROP_KEYS = {"1": "potato", "2": "onion", "3": "tomato", "4": "wheat", "5": "paddy", "6": "mustard", "7": "maize", "8": "arhar"}


def step(farmer, path, lang=None, qty=None, channel="ivr"):
    """path = digits pressed since the main menu (e.g. '12' = best mandi, crop wheat). Returns dict:
    title, speech, done (True when an answer was given and the caller is back at the main menu), end (hang up)."""
    lang = lang or farmer.language
    district = farmer.district
    if not path:
        return dict(title=t("ivr_title_menu", lang), speech=t("ivr_welcome", lang), done=False, end=False, lang=lang)
    k = path[0]
    if k == "0":
        return dict(title=t("ivr_title_end", lang), speech=t("ivr_bye", lang), done=True, end=True, lang=lang)
    if k == "*":
        if len(path) == 1:
            return dict(title=t("ivr_title_lang", lang), speech=t("ivr_lang_menu", lang), done=False, end=False, lang=lang)
        new = chat.MENU_LANG.get(path[1])
        if not new:
            return dict(title=t("ivr_title_lang", lang), speech=t("ivr_invalid", lang), done=True, end=False, lang=lang)
        chat.set_language(farmer, new)
        return dict(title=t("ivr_title_menu", new), speech=t("ivr_welcome", new), done=True, end=False, lang=new, lang_changed=True)
    if k not in "1234":
        return dict(title=t("ivr_title_menu", lang), speech=t("ivr_invalid", lang), done=True, end=False, lang=lang)
    if len(path) == 1:
        return dict(title=t("ivr_title_crop", lang), speech=t("ivr_crop_menu", lang), done=False, end=False, lang=lang)
    code = CROP_KEYS.get(path[1])
    if not code:
        return dict(title=t("ivr_title_crop", lang), speech=t("ivr_invalid", lang) + " " + t("ivr_crop_menu", lang), done=False, end=False, lang=lang)
    crop = Crop.objects.get(code=code)
    cname = i18n.crop_name(code, lang)
    origin = engine.get_mandi_for_district(district)
    price = engine.local_price(crop, district)
    tr = engine.trend(crop)
    if k == "1":
        sp = t("ivr_price", lang, mandi=i18n.mandi_name(origin, lang), crop=cname, price=inr(price), trend=i18n.trend_summary(tr, lang))
        title = {"hi": "भाव", "en": "Live price", "aw": "भाव", "bh": "भाव"}[lang]
        chat._log(farmer, channel, f"ivr:{path}", "price", code, 0, sp, lang, district)
        return dict(title=f"{title}: {cname}", speech=sp, done=True, end=False, lang=lang)
    if k == "2":
        q = qty or chat.DEFAULT_QTY
        ranked = engine.rank_mandis(crop, q, engine.DEFAULT_RATE, district)
        best = ranked[0]
        if best["is_origin"] or best["diff_vs_nearest"] <= 0:
            sp = t("ivr_best_local", lang, qty=int(q), crop=cname, mandi=i18n.mandi_name(origin, lang))
            gain = 0
        else:
            gain = best["diff_vs_nearest"]
            sp = t("ivr_best", lang, qty=int(q), crop=cname, mandi=i18n.mandi_name(best["mandi"], lang), km=best["distance_km"], gain=inr(gain), local=i18n.mandi_name(origin, lang))
        chat._log(farmer, channel, f"ivr:{path}", "best_mandi", code, q, sp, lang, district, gain)
        return dict(title={"hi": "सबसे अच्छी मंडी", "en": "Best mandi", "aw": "नीक मंडी", "bh": "बढ़िया मंडी"}[lang] + f": {cname}",
                    speech=sp, done=True, end=False, lang=lang)
    if k == "3":
        m = engine.msp_check(crop, district)
        if not m["has_msp"]:
            sp = t("ivr_msp_none", lang, crop=cname, price=inr(price))
        else:
            oc = m["nearest_open"]
            cs = (t("ivr_centre_open", lang, name=oc["obj"].name, loc=oc["obj"].location, km=oc["distance_km"]) if oc
                  else t("ivr_centre_none", lang))
            sp = t("ivr_msp_yes", lang, crop=cname, msp=inr(m["msp"]), price=inr(price), centre=cs)
        chat._log(farmer, channel, f"ivr:{path}", "msp", code, 0, sp, lang, district)
        return dict(title="MSP: " + cname, speech=sp, done=True, end=False, lang=lang)
    # k == "4": price alert
    a, b, c = (int(round(price * f / 10) * 10) for f in (1.03, 1.06, 1.10))
    if len(path) == 2:
        return dict(title={"hi": "अलर्ट", "en": "Price alert", "aw": "अलर्ट", "bh": "अलर्ट"}[lang] + f": {cname}",
                    speech=t("ivr_alert_menu", lang, crop=cname, price=inr(price), a=a, b=b, c=c), done=False, end=False, lang=lang)
    target = {"1": a, "2": b, "3": c}.get(path[2])
    if not target:
        return dict(title=cname, speech=t("ivr_invalid", lang), done=True, end=False, lang=lang)
    chat.create_alert(farmer, crop, target, "above", "ivr")
    sp = t("ivr_alert_set", lang, crop=cname, target=target)
    chat._log(farmer, channel, f"ivr:{path}", "alert", code, 0, sp, lang, district)
    return dict(title={"hi": "अलर्ट लग गया", "en": "Alert registered", "aw": "अलर्ट लगि गा", "bh": "अलर्ट लग गइल"}[lang],
                speech=sp, done=True, end=False, lang=lang)
