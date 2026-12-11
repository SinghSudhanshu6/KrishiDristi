"""KrishiDristi views: pages (template contexts built from the database) + JSON API."""
import json
from collections import Counter
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Count, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from . import chat, dialects, engine, i18n, ivr
from .i18n import inr
from .models import Crop, Farmer, GroupPool, Mandi, Query
from .ratelimit import rate_limit

def ui_lang(request):
    l = request.session.get("ui_lang", "en")
    return l if l in i18n.UI_LANGS else "en"


def districts():
    return list(Mandi.objects.values_list("district", flat=True))


def session_district(request):
    d = request.GET.get("district") or request.session.get("district") or "Lucknow"
    if d not in districts():
        d = "Lucknow"
    request.session["district"] = d
    return d


def num(request, key, default, cast=float, lo=None, hi=None):
    try:
        v = cast(request.GET.get(key, default))
    except (TypeError, ValueError):
        v = default
    if lo is not None: v = max(lo, v)
    if hi is not None: v = min(hi, v)
    return v


def cards(request, district=None):
    lang, district = ui_lang(request), district or session_district(request)
    return [engine.crop_card(c, district, lang) for c in Crop.objects.all()]


def card_for(cs, code):
    return next((c for c in cs if c["id"] == code), cs[0])


def adv_ctx(adv, lang):
    return dict(decision=i18n.decision_label(adv["code"], lang, adv["hold_days"]), color=adv["color"],
                reason=i18n.reason_text(adv, lang), net_hold_gain=int(adv["net_hold_gain"]),
                expected_future_price=int(adv["expected_future_price"]), storage_cost=int(adv["storage_cost"]),
                spoilage_loss=int(adv["spoilage_loss"]), trend_slope=adv["trend"]["slope"], code=adv["code"])


def mandi_item(r):
    m = r["mandi"]
    r = dict(r)
    r["mandi"] = dict(name=m.name, district=m.district, market_fee_pct=m.market_fee_pct)
    return r


# ----------------------------------------------------------------------------- pages
def set_language(request, code):
    if code in i18n.UI_LANGS:
        request.session["ui_lang"] = code
    nxt = request.GET.get("next") or request.META.get("HTTP_REFERER") or "/"
    if not nxt.startswith("/"):
        nxt = "/"
    return redirect(nxt)


def index(request):
    lang, district = ui_lang(request), session_district(request)
    cs = cards(request, "Lucknow")
    # "proof" block: Lucknow farmer, 40 qtl - the crop where driving to another mandi pays most (else potato)
    best = None
    for c in Crop.objects.all():
        ranked = engine.rank_mandis(c, 40, engine.DEFAULT_RATE, "Lucknow")
        a = next(r for r in ranked if r["is_origin"])
        b = next((r for r in ranked if not r["is_origin"]), None)
        if b and (best is None or b["diff_vs_nearest"] > best["b"]["diff_vs_nearest"]):
            best = dict(crop=c, a=a, b=b)
    proof = dict(qty=40, crop_name=best["crop"].name if lang == "en" else best["crop"].name_hi,
                 a=mandi_item(best["a"]), b=mandi_item(best["b"]), extra=best["b"]["diff_vs_nearest"],
                 price_diff=best["b"]["mandi_price"] - best["a"]["mandi_price"])
    since = timezone.now() - timedelta(days=30)
    q30 = Query.objects.filter(created_at__gte=since)
    gain = q30.aggregate(s=Sum("est_gain"))["s"] or 0
    qty30 = q30.filter(est_gain__gt=0).aggregate(s=Sum("quantity"))["s"] or 1
    stats = dict(farmers_reached=f"{Farmer.objects.count():,}+", up_mandis_tracked=Mandi.objects.count(),
                 total_extra_income_crores=_crore(gain), avg_gain_per_qtl=inr(gain / qty30) + "/qtl")
    return render(request, "core/index.html", dict(
        title="KrishiDristi (कृषि दृष्टि) - Farmer Market Price Intelligence", crops=cs, mandis=list(Mandi.objects.all()),
        selected_crop=cs[0], stats=stats, proof=proof, data_date=engine.latest_date()))


def _crore(x):
    if x >= 1e7: return f"₹{x/1e7:.2f} Cr"
    if x >= 1e5: return f"₹{x/1e5:.2f} Lakh"
    return inr(x)


def advisor_view(request):
    lang, district = ui_lang(request), session_district(request)
    cs = cards(request, district)
    crop_id = request.GET.get("crop", "potato")
    crop = Crop.objects.filter(code=crop_id).first() or Crop.objects.first()
    card = card_for(cs, crop.code)
    quantity = num(request, "quantity", 40, float, 1, 5000)
    distance = num(request, "distance", 25, float, 0, 600)
    hold_days = num(request, "hold_days", 10, int, 0, 90)
    adv = engine.evaluate_sell_hold(crop, quantity, hold_days, district, price=card["current_modal_price"])
    ser = engine.daily_series(crop, 30)
    chart = {}
    for k, n in (("7d", 7), ("15d", 15), ("30d", 30)):
        chart[k] = dict(labels=[d.strftime("%d %b") for d, _ in ser[-n:]], data=[int(round(p)) for _, p in ser[-n:]])
    seasonal = {str(d): round(engine.seasonal_gain(crop, d) * 100, 2) for d in range(0, 50, 5) if d}
    seasonal["0"] = 0
    fee = Mandi.objects.get(code="M01").market_fee_pct
    advisor_json = dict(chart=chart, seasonal=seasonal, spoilage_pct_month=crop.spoilage_pct_month)
    return render(request, "core/advisor.html", dict(
        title=f"Advisory Engine: {card['name_hi']} | KrishiDristi", crop=card, crops=cs, quantity=quantity, distance=distance,
        hold_days=hold_days, advice=adv_ctx(adv, lang), fee_pct=fee, advisor_json=advisor_json,
        ranked_mandis=[mandi_item(r) for r in engine.rank_mandis(crop, quantity, engine.DEFAULT_RATE, district)]))


def mandi_finder_view(request):
    district = session_district(request)
    cs = cards(request, district)
    crop = Crop.objects.filter(code=request.GET.get("crop", "potato")).first() or Crop.objects.first()
    quantity = num(request, "quantity", 40, float, 1, 5000)
    rate = num(request, "rate_km", engine.DEFAULT_RATE, float, 0.1, 5)
    ranked = [mandi_item(r) for r in engine.rank_mandis(crop, quantity, rate, district)]
    return render(request, "core/mandi_finder.html", dict(
        title="Best Mandi Net Profit Finder | KrishiDristi", crop=card_for(cs, crop.code), crops=cs, quantity=int(quantity),
        rate_km=rate, ranked_mandis=ranked, best_mandi=ranked[0], districts=districts(), district=district,
        fee_pct=Mandi.objects.get(code="M01").market_fee_pct))


def msp_schemes_view(request):
    lang, district = ui_lang(request), session_district(request)
    cs = cards(request, district)
    for c in cs:
        if c["msp"]:
            c["msp_gap"] = c["msp"] - c["current_modal_price"]
            c["price_gap"] = c["current_modal_price"] - c["msp"]
    return render(request, "core/msp_schemes.html", dict(
        title="MSP & Govt Procurement Windows | KrishiDristi", crops=cs, procurement_centres=_centres(district, lang)))


def _centres(district, lang="en", open_only=False):
    out = []
    for c in engine.centres_for(None, district):
        o = c["obj"]
        if open_only and c["status"] != "open":
            continue
        days = (o.open_date - (engine.latest_date() + timedelta(days=1))).days
        status = {"open": "Active & Procuring", "upcoming": f"Opens in {days} days", "closed": "Window closed"}[c["status"]]
        out.append(dict(name=o.name, district=o.district, location=o.location, scheme=o.scheme, status=status,
                        distance_km=c["distance_km"], open_date=i18n.fmt_date(o.open_date, lang), close_date=i18n.fmt_date(o.close_date, lang),
                        payment_mode=o.payment_mode, contact=o.contact, supported_crops=o.supported_crops))
    return out


def simulator_view(request):
    f = chat.web_farmer(request.session)
    lang = f.language
    welcome = {}
    ex = {"hi": "आलू 40 क्विंटल, आज बेचूं या रुकूं?", "en": "40 quintal potato, sell today or wait?",
          "aw": "आलू 40 क्विंटल बा, आज बेचि दीं कि रुकी जाई?", "bh": "आलू 40 क्विंटल बा, आज बेच दीं कि रुकीं?"}
    ask = {"hi": "अपनी फसल का नाम, मात्रा (क्विंटल) और जिला बताएं, या नीचे बोलकर वॉइस नोट भेजें:",
           "en": "Tell me your crop, quantity (quintals) and district, or send a voice note below:",
           "aw": "आपन फसल क नाम, मात्रा (क्विंटल) अउर जिला बतावौ, या नीचे बोलि कै वॉइस नोट भेजौ:",
           "bh": "आपन फसल के नाम, मात्रा (क्विंटल) आ जिला बताईं, भा नीचे बोल के वॉइस नोट भेजीं:"}
    for l in i18n.LANGS:
        welcome[l] = dict(greeting=i18n.pick("welcome_web", l), ask=ask[l], example=f"\"{ex[l]}\"")
    chat_json = dict(
        lang=lang, welcome=welcome, tts=i18n.TTS_LOCALE, stt={"hi": "hi-IN", "en": "en-IN", "aw": "hi-IN", "bh": "hi-IN"},
        placeholder={"hi": "हिन्दी / English में संदेश लिखें...", "en": "Type message in Hindi / English...",
                     "aw": "अवधी / हिन्दी में संदेश लिखौ...", "bh": "भोजपुरी / हिन्दी में संदेश लिखीं..."},
        listen={"hi": "सुनिए (Listen)", "en": "Listen", "aw": "सुनौ (Listen)", "bh": "सुनीं (Listen)"},
        thinking={"hi": "कृषि दृष्टि सोच रहा है...", "en": "KrishiDristi is thinking...", "aw": "कृषि दृष्टि सोचत ह...", "bh": "कृषि दृष्टि सोचत बा..."},
        voice_note={"hi": "वॉइस नोट (0:08)", "en": "Voice Note (0:08)", "aw": "वॉइस नोट (0:08)", "bh": "वॉइस नोट (0:08)"},
        samples={"hi": ["आलू बेचन आज या रुक जाई? 40 क्विंटल आलू बा।", "सरसों 50 क्विंटल बा, कौन मंडी मा सबसे नीक भाव मिली?", "धान का सरकारी रेट (MSP) कितना चल रहा है?"],
                 "en": ["Should I sell my 40 quintal potato today or wait?", "50 quintal mustard, which mandi is best?", "What is the MSP of paddy?"],
                 "aw": ["आलू 40 क्विंटल बा, बेचीं कि रुकी?", "सरसों 50 क्विंटल बा, कौन मंडी म नीक भाव मिली?", "धान क सरकारी रेट का ह?"],
                 "bh": ["आलू 40 क्विंटल बा, बेचीं कि रुकीं?", "सरसों 50 क्विंटल बा, कौन मंडी में बढ़िया भाव मिली?", "धान के MSP कतना बा?"]})
    return render(request, "core/simulator.html", dict(
        title="WhatsApp & IVR Voice Advisor Simulator | KrishiDristi", crops=cards(request), mandis=list(Mandi.objects.all()),
        dialects=dialects.dictionary(), chat_json=chat_json))


def dashboard_stats():
    now = timezone.now()
    day = Query.objects.filter(created_at__gte=now - timedelta(days=1))
    week = Query.objects.filter(created_at__gte=now - timedelta(days=7))
    voice = day.exclude(channel="web").filter(channel="ivr").count()
    fb = Query.objects.exclude(helpful=None)
    sat = round(100 * fb.filter(helpful=True).count() / fb.count(), 1) if fb.count() else 0
    gain = Query.objects.filter(created_at__gte=now - timedelta(days=30)).aggregate(s=Sum("est_gain"))["s"] or 0
    return dict(farmers=f"{Farmer.objects.count():,}", farmers_week=Farmer.objects.filter(registered_on__gte=now - timedelta(days=7)).count(),
                uplift=_crore(gain), queries_today=f"{day.count():,}", voice_pct=round(100 * voice / max(1, day.count())),
                satisfaction=sat)


def dashboard_view(request):
    if getattr(settings, "DASHBOARD_REQUIRE_LOGIN", False) and not request.user.is_staff:
        return redirect(f"{settings.LOGIN_URL}?next={request.path}")
    lang = ui_lang(request)
    now = timezone.now()
    last = Query.objects.filter(created_at__gte=now - timedelta(days=1))
    rows = []
    names = {"hi": "हिन्दी", "en": "English", "aw": "अवधी", "bh": "भोजपुरी"}
    for m in Mandi.objects.all():
        qs = last.filter(district=m.district)
        n = qs.count()
        crops = [Crop.objects.get(code=c).name for c, _ in Counter(qs.values_list("crop", flat=True)).most_common(2) if c]
        langs = Counter(qs.values_list("language", flat=True)).most_common(2)
        fb = qs.exclude(helpful=None)
        rows.append(dict(district=m.district, queries_today=n, top_crop=" / ".join(crops) or "-",
                         dominant_dialect=" / ".join(names[l] for l, _ in langs) or "-",
                         pct_satisfied=round(100 * fb.filter(helpful=True).count() / fb.count()) if fb.count() else 0))
    rows.sort(key=lambda r: -r["queries_today"])
    lc = Counter(Query.objects.filter(created_at__gte=now - timedelta(days=7)).values_list("language", flat=True))
    tot = sum(lc.values()) or 1
    colors = {"hi": "#10b981", "aw": "#f59e0b", "bh": "#3b82f6", "en": "#8b5cf6"}
    lang_stats = [dict(name={"hi": "Hindi (Standard)", "en": "English", "aw": "Awadhi Dialect", "bh": "Bhojpuri Dialect"}[l],
                       pct=round(100 * lc.get(l, 0) / tot), color=colors[l]) for l in ("hi", "aw", "bh", "en")]
    potato, wheat = Crop.objects.get(code="potato"), Crop.objects.get(code="wheat")
    ms = list(Mandi.objects.all())
    pp, wp = engine.mandi_prices(potato), engine.mandi_prices(wheat)
    chart_json = dict(mandis=[m.district for m in ms], potato=[int(pp[m.id][0]) if m.id in pp else 0 for m in ms],
                      wheat=[int(wp[m.id][0]) if m.id in wp else 0 for m in ms], potato_label="Potato (₹/qtl)", wheat_label="Wheat (₹/qtl)",
                      lang_labels=[l["name"] for l in lang_stats], lang_values=[l["pct"] for l in lang_stats],
                      lang_colors=[l["color"] for l in lang_stats])
    pools = []
    for p in GroupPool.objects.select_related("crop", "target_mandi"):
        origin = engine.get_mandi_for_district(p.district)
        km = engine.distance(origin, p.target_mandi)
        saved = round((0.65 - 0.30) * km, 0)
        pools.append(dict(id=p.id, district=p.district, crop=f"{p.crop.name} ({p.crop.name_hi})", target_mandi=p.target_mandi.name,
                          farmers_joined=p.farmers_count, total_quantity_qtl=int(p.total_quantity_qtl), vehicle_type=p.vehicle_type,
                          transport_cost_saved_per_qtl=int(saved), total_collective_savings=int(saved * p.total_quantity_qtl),
                          status=p.get_status_display()))
    return render(request, "core/dashboard.html", dict(
        title="FPO & District Agriculture Officer Dashboard | KrishiDristi", stats=dashboard_stats(), heatmaps=rows,
        group_pools=pools, lang_stats=lang_stats, chart_json=chart_json))


def voice_hub_view(request):
    return render(request, "core/voice_hub.html", dict(title="Dialect & Voice Accessibility Hub | KrishiDristi",
                                                       dialect_dictionary=dialects.dictionary()))


def weekly_brief(lang="en"):
    lines = []
    for c in Crop.objects.all():
        adv = engine.evaluate_sell_hold(c, 40, 10, "Lucknow", auto_best_days=True)
        lines.append((c, adv))
    rising = [(c, a) for c, a in lines if a["trend"]["label"] == "rising"]
    below = [(c, a) for c, a in lines if a["msp"]["below"]]
    parts = []
    if rising:
        parts.append("Prices are rising for " + ", ".join(f"{c.name} ({a['trend']['change_pct']:+.1f}% in 10 days)" for c, a in rising) + ".")
    for c, a in below:
        parts.append(f"{c.name}: open mandi rate (₹{int(a['price']):,}/qtl) is ₹{int(a['msp']['gap']):,} below MSP (₹{int(a['msp']['msp']):,}); "
                     "FPOs should direct farmers to open procurement centres.")
    hold = [c.name for c, a in lines if a["code"] == "HOLD"]
    if hold:
        parts.append("Hold advice: <strong>" + ", ".join(hold) + "</strong>.")
    return " ".join(parts) or "Prices are broadly stable this week."


def report_print_view(request):
    cs = cards(request, "Lucknow")
    ms = []
    for m in Mandi.objects.all():
        arr = sum(engine.mandi_prices(c).get(m.id, (0, 0, 0, 0))[3] for c in Crop.objects.all())
        ms.append(dict(name=m.name, district=m.district, market_fee_pct=m.market_fee_pct, avg_daily_arrivals_tons=int(arr)))
    return render(request, "core/report_print.html", dict(
        title="Weekly Mandi Advisory Intelligence Report - Uttar Pradesh", crops=cs, mandis=ms,
        centres=_centres("Lucknow", "en"), generation_time=i18n.fmt_date(engine.latest_date() + timedelta(days=1)),
        brief=weekly_brief()))


def report_pdf_view(request):
    from .reports import build_pdf
    resp = HttpResponse(build_pdf(), content_type="application/pdf")
    resp["Content-Disposition"] = 'attachment; filename="krishidristi_weekly_report.pdf"'
    return resp


# ----------------------------------------------------------------------------- JSON API
def _body(request):
    if request.method == "POST":
        try:
            return json.loads(request.body.decode("utf-8") or "{}")
        except Exception:
            return request.POST.dict()
    return request.GET.dict()


def api_prices(request):
    district = request.GET.get("district", "Lucknow")
    return JsonResponse(dict(status="success", date=str(engine.latest_date()), source="Agmarknet-format data (simulated)",
                             crops=[{k: v for k, v in c.items() if k != "history_dates_30d"} | {"data_date": str(c["data_date"])}
                                    for c in [engine.crop_card(c, district) for c in Crop.objects.all()]],
                             mandis=[dict(code=m.code, name=m.name, district=m.district, lat=m.lat, lng=m.lng, fee_pct=m.market_fee_pct)
                                     for m in Mandi.objects.all()]))


@csrf_exempt
@rate_limit(60)
def api_advise(request):
    b = _body(request)
    crop = Crop.objects.filter(code=b.get("crop", "potato")).first() or Crop.objects.first()
    try:
        qty, rate, hold = float(b.get("quantity", 40)), float(b.get("rate", engine.DEFAULT_RATE)), int(b.get("hold_days", 10))
    except (TypeError, ValueError):
        return JsonResponse(dict(status="error", error="invalid number"), status=400)
    district = b.get("district", "Lucknow")
    adv = engine.evaluate_sell_hold(crop, qty, hold, district)
    ranked = engine.rank_mandis(crop, qty, rate, district)
    lang = b.get("language", "en") if b.get("language") in i18n.LANGS else "en"
    return JsonResponse(dict(status="success", decision=adv["code"], decision_label=i18n.decision_label(adv["code"], lang, adv["hold_days"]),
                             reason=i18n.reason_text(adv, lang), price=adv["price"], trend=adv["trend"], net_hold_gain=adv["net_hold_gain"],
                             hold_days=adv["hold_days"], ranked_mandis=[dict(mandi=r["mandi"].name, price=r["mandi_price"], km=r["distance_km"], **r["calc"],
                                                                              diff_vs_nearest=r["diff_vs_nearest"]) for r in ranked],
                             data_date=str(engine.latest_date())))


@csrf_exempt
@rate_limit(30)
def api_chat(request):
    b = _body(request)
    text = (b.get("text") or "")[:500]
    if not text.strip():
        return JsonResponse(dict(status="error", error="empty message"), status=400)
    f = chat.web_farmer(request.session)
    lang = b.get("language") if b.get("language") in i18n.LANGS else None
    res = chat.handle_query(f, text, channel="ivr" if b.get("channel") == "ivr" else "web", lang=lang)
    q = Query.objects.filter(farmer=f).first()
    res["query_id"] = q.id if q and res.get("intent") not in ("language_menu", "language_set", "greeting", "help") else None
    request.session["kd_chat_lang"] = f.language
    return JsonResponse(dict(status="success", query=text, result=res))


@csrf_exempt
@require_http_methods(["POST"])
def api_chat_language(request):
    b = _body(request)
    l = b.get("language")
    if l not in i18n.LANGS:
        return JsonResponse(dict(status="error", error="unknown language"), status=400)
    f = chat.web_farmer(request.session)
    chat.set_language(f, l)
    request.session["kd_chat_lang"] = l
    return JsonResponse(dict(status="success", language=l))


@csrf_exempt
@require_http_methods(["POST"])
def api_feedback(request):
    b = _body(request)
    f = chat.web_farmer(request.session)
    n = Query.objects.filter(id=b.get("query_id"), farmer=f).update(helpful=bool(b.get("helpful")))
    return JsonResponse(dict(status="success" if n else "error"))


@csrf_exempt
@rate_limit(60)
def api_ivr(request):
    b = _body(request)
    f = chat.web_farmer(request.session)
    lang = b.get("language") if b.get("language") in i18n.LANGS else f.language
    path = "".join(ch for ch in str(b.get("path", "")) if ch in "0123456789*")[:6]
    res = ivr.step(f, path, lang)
    return JsonResponse(res | dict(language=res.get("lang", lang), language_changed=res.get("lang_changed", False)))


@csrf_exempt
@require_http_methods(["POST"])
def api_missedcall(request):
    """Web simulator version of the missed-call callback: returns the greeting the farmer hears."""
    b = _body(request)
    f = chat.web_farmer(request.session)
    lang = b.get("language") if b.get("language") in i18n.LANGS else f.language
    res = ivr.step(f, "", lang)
    return JsonResponse(res | dict(language=lang, title="Call Connected"))


def api_fair_price(request):
    crop = Crop.objects.filter(code=request.GET.get("crop", "potato")).first() or Crop.objects.first()
    try:
        offer = float(request.GET.get("offer", 0))
    except ValueError:
        return JsonResponse(dict(status="error", error="invalid offer"), status=400)
    c = engine.check_fair_price(crop, offer, request.GET.get("district", "Lucknow"))
    c["crop"] = crop.code
    return JsonResponse(dict(status="success", check=c))


@csrf_exempt
@require_http_methods(["POST"])
@rate_limit(20)
def api_pool_join(request):
    b = _body(request)
    phone = "".join(ch for ch in str(b.get("phone", "")) if ch.isdigit())[-10:]
    if len(phone) != 10:
        return JsonResponse(dict(status="error", error="Enter a valid 10-digit mobile number"), status=400)
    try:
        qty = float(b.get("quantity", 0)); assert 0 < qty <= 5000
        pool = GroupPool.objects.get(id=int(b.get("pool_id")))
    except Exception:
        return JsonResponse(dict(status="error", error="Invalid pool or quantity"), status=400)
    f, _ = Farmer.objects.get_or_create(phone=phone)
    if pool.members.filter(id=f.id).exists():
        return JsonResponse(dict(status="error", error="You are already in this pool"), status=400)
    pool.members.add(f)
    pool.farmers_count += 1
    pool.total_quantity_qtl += qty
    if pool.total_quantity_qtl >= 400:
        pool.status = "ready"
    pool.save()
    return JsonResponse(dict(status="success", message=f"Joined! Pool now has {pool.farmers_count} farmers, {pool.total_quantity_qtl:g} qtl."))
