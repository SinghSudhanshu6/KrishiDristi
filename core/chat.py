"""
handle_query(): the one shared advisory function every channel calls (PDR 7.1).
WhatsApp webhook, web simulator and (via ivr.py) the phone menu all end up here.
Prices, profits and decisions come only from engine.py - no figure is invented.
"""
import re

from . import engine, i18n, nlp
from .i18n import inr, t
from .models import Alert, ConversationState, Crop, Farmer, Mandi, Query

DEFAULT_QTY = 40
MENU_LANG = {"1": "hi", "2": "en", "3": "aw", "4": "bh"}


def plain(text):
    return re.sub(r"[*_]", "", re.sub(r"<[^>]+>", "", text))


def get_state(farmer):
    st, _ = ConversationState.objects.get_or_create(farmer=farmer)
    return st


def set_state(farmer, awaiting="", **ctx):
    st = get_state(farmer)
    st.awaiting, st.context = awaiting, ctx
    st.save()


def set_language(farmer, lang):
    farmer.language, farmer.language_chosen = lang, True
    farmer.save(update_fields=["language", "language_chosen"])


def _result(text, lang, intent, **extra):
    d = dict(text=text, speech=plain(text), language=lang, intent=intent)
    d.update(extra)
    return d


def _trend_text(adv, lang):
    return i18n.trend_summary(adv["trend"], lang)


def build_advice(farmer, crop, qty, lang, intent, offer=None, district=None, assumed=False):
    district = district or farmer.district
    origin = engine.get_mandi_for_district(district)
    if engine.current_price(crop) <= 0:
        return t("no_data", lang), {}
    ranked = engine.rank_mandis(crop, qty, engine.DEFAULT_RATE, district)
    best = ranked[0]
    local = next(r for r in ranked if r["is_origin"])
    adv = engine.evaluate_sell_hold(crop, qty, 10, district, price=local["mandi_price"], auto_best_days=True)
    cname = i18n.crop_name(crop.code, lang)
    price = adv["price"]
    lines = [t("title", lang), ""]
    if intent != "price":
        lines.append(t("crop_line", lang, crop=cname, qty=int(qty) if float(qty).is_integer() else qty))
        if assumed:
            lines.append(t("assume_qty", lang, qty=int(qty)))
    lines.append(t("price_line", lang, mandi=i18n.mandi_name(origin, lang), price=inr(local["mandi_price"]), trend=_trend_text(adv, lang)))
    lo_f, hi_f = engine.fair_band(crop, district)
    day_rows = engine.mandi_prices(crop).get(origin.id)
    if intent == "price":
        if day_rows:
            lines.append(t("price_detail", lang, lo=inr(day_rows[1]), hi=inr(day_rows[2]), flo=inr(lo_f), fhi=inr(hi_f)))
    if adv["rain"]["high"]:
        lines.append(t("rain_warn", lang, mm=int(adv["rain"]["rain_7d_mm"])))

    gain_est = 0.0
    if intent in ("sell_advice", "best_mandi"):
        lines.append("")
        if intent == "sell_advice":
            dec = i18n.decision_label(adv["code"], lang, adv["hold_days"])
            lines.append(t("advice_line", lang, decision=dec, reason=i18n.reason_text(adv, lang)))
            lines.append("")
        if best["is_origin"] or best["diff_vs_nearest"] <= 0:
            lines.append(t("local_best", lang, mandi=i18n.mandi_name(origin, lang)))
        else:
            gain_est = best["diff_vs_nearest"]
            lines.append(t("best_line", lang, mandi=i18n.mandi_name(best["mandi"], lang), km=best["distance_km"],
                           gain=inr(best["diff_vs_nearest"]), local=i18n.mandi_name(origin, lang)))
        if intent == "best_mandi":
            lines.append("")
            lines.append(t("top3_head", lang, qty=int(qty), crop=cname))
            for i, r in enumerate(ranked[:3], 1):
                diff = "" if r["is_origin"] else t("vs_local", lang, diff=inr(r["diff_vs_nearest"], sign=True), local=i18n.mandi_name(origin, lang))
                if r["is_origin"]:
                    diff = {"hi": "आपकी स्थानीय मंडी", "en": "your local mandi", "aw": "आपक स्थानीय मंडी", "bh": "रउआ के स्थानीय मंडी"}[lang]
                lines.append(t("top3_row", lang, i=i, mandi=i18n.mandi_name(r["mandi"], lang), km=r["distance_km"], net=inr(r["calc"]["net_profit"]), diff=diff))
    msp = adv["msp"]
    if intent in ("sell_advice", "msp"):
        lines.append("")
        if not msp["has_msp"]:
            lines.append(t("msp_none", lang, crop=cname))
        elif msp["below"]:
            lines.append(t("msp_line_below", lang, msp=inr(msp["msp"]), price=inr(price), gap=inr(msp["gap"])))
            gain_est = max(gain_est, msp["gap"] * qty)
        else:
            lines.append(t("msp_line_above", lang, msp=inr(msp["msp"]), price=inr(price)))
        if msp["has_msp"]:
            oc, nc = msp["nearest_open"], msp["next_centre"]
            if oc:
                c = oc["obj"]
                lines.append(t("centre_open", lang, name=c.name, loc=c.location, km=oc["distance_km"],
                               open=i18n.fmt_date(c.open_date, lang), close=i18n.fmt_date(c.close_date, lang),
                               pay=t("pay_dbt", lang), phone=c.contact))
                if msp["below"] or intent == "msp":
                    lines.append(t("docs_line", lang))
            elif nc:
                c = nc["obj"]
                lines.append(t("centre_upcoming", lang, name=c.name, loc=c.location, km=nc["distance_km"],
                               open=i18n.fmt_date(c.open_date, lang)))
    if offer:
        fp = engine.check_fair_price(crop, offer, district)
        lines.append("")
        if fp["is_underpaid"]:
            lines.append(t("fair_low", lang, offer=inr(offer), floor=inr(fp["fair_min"]), diff=inr(fp["fair_min"] - offer),
                           lo=inr(fp["fair_min"]), hi=inr(fp["fair_max"])))
            gain_est = max(gain_est, (fp["fair_min"] - offer) * qty)
        elif fp["is_premium"]:
            lines.append(t("fair_high", lang, offer=inr(offer), lo=inr(fp["fair_min"]), hi=inr(fp["fair_max"])))
        else:
            lines.append(t("fair_ok", lang, offer=inr(offer), lo=inr(fp["fair_min"]), hi=inr(fp["fair_max"])))
        if msp["has_msp"] and offer < msp["msp"] and msp["nearest_open"]:
            lines.append(t("msp_line_below", lang, msp=inr(msp["msp"]), price=inr(offer), gap=inr(msp["msp"] - offer)))
            gain_est = max(gain_est, (msp["msp"] - offer) * qty)
    if intent in ("sell_advice", "price"):
        lines.append("")
        lines.append(t("alert_offer", lang, crop=cname, target=inr(adv["target_alert"])))
    lines.append("")
    lines.append(t("source", lang, date=i18n.fmt_date(engine.latest_date(), lang)))
    text = "\n".join(lines).replace("\n\n\n", "\n\n")
    meta = dict(crop=crop.code, crop_name=cname, quantity=qty, decision=adv["code"],
                decision_label=i18n.decision_label(adv["code"], lang, adv["hold_days"]),
                best_mandi=i18n.mandi_name(best["mandi"], lang), extra_profit=best["diff_vs_nearest"], price=price,
                msp=msp["msp"], district=origin.district, data_date=str(engine.latest_date()),
                target_alert=adv["target_alert"], gain_est=round(gain_est))
    return text, meta


def _log(farmer, channel, raw, intent, crop, qty, answer, lang, district, gain=0):
    Query.objects.create(farmer=farmer, channel=channel, language=lang, district=district or farmer.district,
                         raw_text=raw[:500], intent=intent, crop=crop or "", quantity=qty or 0, answer=answer, est_gain=gain)


def create_alert(farmer, crop, target, direction="above", channel="whatsapp"):
    Alert.objects.filter(farmer=farmer, crop=crop, direction=direction, active=True).update(active=False)
    return Alert.objects.create(farmer=farmer, crop=crop, target_price=target, direction=direction, channel=channel)


def handle_query(farmer, text, channel="whatsapp", lang=None):
    """Main entry. Returns dict(text, speech, language, intent, ...). `lang` forces a reply language (web dropdown)."""
    text = (text or "").strip()[:500]
    if lang in i18n.LANGS and lang != farmer.language:
        set_language(farmer, lang)
    elif lang in i18n.LANGS and not farmer.language_chosen:
        set_language(farmer, lang)
    st = get_state(farmer)
    ex = nlp.extract(text)
    cur = farmer.language

    # --- first contact on a channel with no language chosen yet: ask, and answer the original question afterwards
    if not farmer.language_chosen and not ex["lang_pick"] and not (st.awaiting == "language" and ex["only_number"]):
        set_state(farmer, "language", pending=text)
        return _result(t("lang_menu", "hi"), "hi", "language_menu")

    # --- language selection (menu number, language name, or 'language' command)
    if st.awaiting == "language" and ex["only_number"] and str(int(ex["number"])) in MENU_LANG:
        new = MENU_LANG[str(int(ex["number"]))]
    else:
        new = ex["lang_pick"]
    if new:
        pending = st.context.get("pending") if st.awaiting == "language" else None
        set_language(farmer, new)
        set_state(farmer)
        out = t("lang_set", new)
        if pending:
            sub = handle_query(farmer, pending, channel)
            out += "\n\n" + sub["text"]
            sub["text"], sub["speech"] = out, plain(out)
            return sub
        return _result(out, new, "language_set")
    if ex["intent"] == "language":
        set_state(farmer, "language")
        return _result(t("lang_menu", cur), cur, "language_menu")

    district = ex["district"]
    if district and ex["intent"] != "price" and district != farmer.district:
        farmer.district = district
        farmer.save(update_fields=["district"])

    # --- follow-ups from the previous turn
    if st.awaiting == "alert_confirm":
        if ex["yes"]:
            crop = Crop.objects.get(code=st.context["crop"])
            create_alert(farmer, crop, st.context["target"], "above", "whatsapp" if channel != "ivr" else "ivr")
            set_state(farmer)
            out = t("alert_set", cur, crop=i18n.crop_name(crop.code, cur), target=inr(st.context["target"]), dir=t("dir_above", cur))
            _log(farmer, channel, text, "alert", crop.code, 0, out, cur, farmer.district)
            return _result(out, cur, "alert", crop=crop.code)
        if ex["no"]:
            set_state(farmer)
    if st.awaiting == "quantity" and (ex["only_number"] or ex["qty"]):
        ctx = st.context
        qty = ex["qty"] or ex["number"]
        set_state(farmer)
        crop = Crop.objects.get(code=ctx["crop"])
        return _finish(farmer, channel, text, crop, qty, ctx.get("intent", "sell_advice"), cur, ctx.get("offer"), district, False)

    crop = Crop.objects.filter(code=ex["crop"]).first() if ex["crop"] else None
    intent = ex["intent"]
    if ex["greet"] and not crop and not intent:
        set_state(farmer)
        return _result(t("lang_set", cur), cur, "greeting")
    if crop and not intent:
        intent = "sell_advice" if (ex["qty"] or ex["trader_offer"] or ex["offer"]) else "price"
    if ex["offer"] and ex["trader_offer"] and crop and intent in ("price", None):
        intent = "sell_advice"
    if not crop and st.awaiting != "crop" and intent and intent != "language":
        # remember intent and ask which crop
        set_state(farmer, "crop", intent=intent, qty=ex["qty"], offer=ex["offer"])
        return _result(t("which_crop", cur), cur, "ask_crop")
    if st.awaiting == "crop" and crop:
        ctx = st.context
        intent = intent or ctx.get("intent", "price")
        ex["qty"] = ex["qty"] or ctx.get("qty")
        ex["offer"] = ex["offer"] or ctx.get("offer")
        set_state(farmer)
    if not crop or not intent:
        set_state(farmer)
        return _result(t("help", cur), cur, "help")

    if intent == "alert":
        target = ex["offer"] or (ex["number"] if ex["number"] and ex["number"] >= 100 else None)
        if not target:
            set_state(farmer, "alert_price", crop=crop.code)
            return _result(t("alert_need_price", cur, crop=i18n.crop_name(crop.code, cur)), cur, "alert_ask", crop=crop.code)
        direction = "below" if ex["below"] else "above"
        create_alert(farmer, crop, target, direction, channel if channel != "web" else "whatsapp")
        set_state(farmer)
        out = t("alert_set", cur, crop=i18n.crop_name(crop.code, cur), target=inr(target), dir=t("dir_" + direction, cur))
        _log(farmer, channel, text, "alert", crop.code, 0, out, cur, farmer.district)
        return _result(out, cur, "alert", crop=crop.code, target=target)
    if st.awaiting == "alert_price" and ex["number"] and ex["number"] >= 100:
        crop = Crop.objects.get(code=st.context["crop"])
        create_alert(farmer, crop, ex["number"], "above", channel if channel != "web" else "whatsapp")
        set_state(farmer)
        out = t("alert_set", cur, crop=i18n.crop_name(crop.code, cur), target=inr(ex["number"]), dir=t("dir_above", cur))
        return _result(out, cur, "alert", crop=crop.code)

    qty = ex["qty"]
    if intent in ("sell_advice", "best_mandi") and not qty:
        if st.awaiting != "quantity_asked":
            set_state(farmer, "quantity", crop=crop.code, intent=intent, offer=ex["offer"])
            return _result(t("ask_qty", cur, crop=i18n.crop_name(crop.code, cur)), cur, "ask_qty", crop=crop.code)
    return _finish(farmer, channel, text, crop, qty, intent, cur, ex["offer"] if ex["trader_offer"] or intent == "sell_advice" else None,
                   district, qty is None)


def _finish(farmer, channel, raw, crop, qty, intent, lang, offer, district, assumed):
    qty = qty or DEFAULT_QTY
    d = district if (district and intent == "price") else farmer.district
    text, meta = build_advice(farmer, crop, qty, lang, intent, offer, d, assumed and intent in ("sell_advice", "best_mandi"))
    set_state(farmer, "alert_confirm", crop=crop.code, target=meta.get("target_alert", 0)) if intent in ("sell_advice", "price") and meta else set_state(farmer)
    _log(farmer, channel, raw, intent, crop.code, qty, text, lang, d, meta.get("gain_est", 0) if meta else 0)
    return _result(text, lang, intent, **meta)


def web_farmer(session):
    """Anonymous simulator user bound to the Django session (phone 'web-xxxx')."""
    if not session.session_key:
        session.create()
    phone = ("web" + session.session_key)[:20]
    f, _ = Farmer.objects.get_or_create(phone=phone, defaults=dict(
        name="Web demo", language=session.get("kd_chat_lang", "hi"), language_chosen=True, district="Lucknow"))
    return f
