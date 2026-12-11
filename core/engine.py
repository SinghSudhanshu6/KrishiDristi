"""
KrishiDristi - advisory engine (PDR section 8). Everything is read from the database,
every number is computed by a transparent rule, nothing is invented.

  8.1 best mandi        net_profit = modal_price*qty - transport - mandi_fee
  8.2 sell / hold       trend (10-day MA slope), seasonal gain, storage cost, spoilage
  8.3 MSP check         modal price vs MSP + open procurement centres
  8.4 fair-price check  30-day min-max band from nearby mandis
"""
import statistics
from collections import defaultdict
from datetime import date, timedelta

from django.core.cache import cache
from django.db.models import Max

from .models import Crop, Mandi, MandiDistance, PriceRecord, ProcurementCentre

DEFAULT_RATE = 0.65          # Rs per quintal per km (farmer-adjustable)
HOLD_THRESHOLD = 0.05        # PDR 8.2 example: 5% of sale value
RAIN_RISK_MM = 40.0          # 7-day rain above this counts as "high rain risk"
HOLD_CANDIDATES = (7, 10, 15, 21, 30, 45)


# ---------------------------------------------------------------- basics
def latest_date():
    d = cache.get("kd_latest_date")
    if d is None:
        d = PriceRecord.objects.aggregate(m=Max("date"))["m"] or date.today()
        cache.set("kd_latest_date", d, 300)
    return d


def clear_cache():
    cache.clear()


def get_crop(code):
    return Crop.objects.filter(code=code).first() or Crop.objects.first()


def get_mandi_for_district(district):
    if district:
        m = Mandi.objects.filter(district__iexact=district).first() or Mandi.objects.filter(name__icontains=district).first()
        if m:
            return m
    return Mandi.objects.get(code="M01")


def clean_qs(crop=None):
    qs = PriceRecord.objects.filter(is_outlier=False)
    return qs.filter(crop=crop) if crop else qs


def daily_series(crop, days=60, upto=None):
    """[(date, median modal across mandis)] for the last `days` trading days (clean rows only)."""
    upto = upto or latest_date()
    key = f"kd_series_{crop.code}_{days}_{upto}"
    s = cache.get(key)
    if s is not None:
        return s
    since = upto - timedelta(days=int(days * 1.25) + 8)
    by_day = defaultdict(list)
    for d, p in clean_qs(crop).filter(date__gte=since, date__lte=upto).values_list("date", "modal_price"):
        by_day[d].append(p)
    s = [(d, statistics.median(v)) for d, v in sorted(by_day.items())][-days:]
    cache.set(key, s, 300)
    return s


def current_price(crop):
    """Price today: median over mandis of the most recent trading day (falls back to last 3 days)."""
    s = daily_series(crop, 5)
    return s[-1][1] if s else 0.0


def local_price(crop, district="Lucknow"):
    """Latest clean modal price at the mandi of `district` (falls back to the state median)."""
    m = get_mandi_for_district(district)
    p = mandi_prices(crop).get(m.id)
    return p[0] if p else current_price(crop)


def mandi_prices(crop):
    """{mandi_id: (modal, min, max, arrivals, date)} latest clean row of each mandi (within 7 days)."""
    out = {}
    since = latest_date() - timedelta(days=7)
    for r in clean_qs(crop).filter(date__gte=since).order_by("date").select_related("mandi"):
        out[r.mandi_id] = (r.modal_price, r.min_price, r.max_price, r.arrivals_qtl, r.date)
    return out


# ---------------------------------------------------------------- trend & season
def trend(crop):
    """Slope of the 10-day moving average of modal price + 10-day % change (PDR 8.2)."""
    s = [p for _, p in daily_series(crop, 40)]
    if len(s) < 16:
        return dict(slope=0.0, change_pct=0.0, label="stable", ma=s[-1] if s else 0)
    ma = [sum(s[i - 9:i + 1]) / 10 for i in range(9, len(s))]
    slope = (ma[-1] - ma[-6]) / 5.0
    pct_of_price = slope * 10 / ma[-1] * 100 if ma[-1] else 0   # 10-day change implied by the MA slope
    label = "rising" if pct_of_price > 1.2 else ("falling" if pct_of_price < -1.2 else "stable")
    return dict(slope=round(slope, 2), change_pct=round(pct_of_price, 1), label=label, ma=round(ma[-1], 1))


def seasonal_gain(crop, days):
    """Historical average price change over the next `days` days from this time of year (prior years)."""
    key = f"kd_seas_{crop.code}_{days}_{latest_date()}"
    g = cache.get(key)
    if g is not None:
        return g
    today = latest_date()
    ratios = []
    full = dict(daily_series(crop, 1200))
    dates = sorted(full)
    if not dates:
        return 0.0

    def avg_near(d):
        vals = [full[x] for x in dates if abs((x - d).days) <= 3]
        return sum(vals) / len(vals) if vals else None

    for yrs in (1, 2, 3):
        try:
            d0 = today.replace(year=today.year - yrs)
        except ValueError:
            d0 = today - timedelta(days=365 * yrs)
        d1 = d0 + timedelta(days=days)
        if d0 < dates[0] or d1 > dates[-1]:
            continue
        a, b = avg_near(d0), avg_near(d1)
        if a and b:
            ratios.append(b / a - 1)
    g = sum(ratios) / len(ratios) if ratios else 0.0
    cache.set(key, g, 600)
    return g


def rain_info(mandi):
    r = clean_qs().filter(mandi=mandi, date=latest_date()).values_list("rain_7d_mm", flat=True).first()
    if r is None:
        r = PriceRecord.objects.filter(mandi=mandi).order_by("-date").values_list("rain_7d_mm", flat=True).first() or 0
    return dict(rain_7d_mm=r, high=r >= RAIN_RISK_MM)


# ---------------------------------------------------------------- 8.1 best mandi
def calculate_net_profit(price, qty, km, rate=DEFAULT_RATE, fee_pct=2.0):
    gross = price * qty
    transport = km * rate * qty
    fee = fee_pct / 100.0 * gross
    net = gross - transport - fee
    return dict(gross_revenue=round(gross, 2), transport_cost=round(transport, 2), mandi_fee=round(fee, 2),
                net_profit=round(net, 2), net_profit_per_qtl=round(net / qty, 2) if qty else 0)


def distance(origin, dest):
    if origin.id == dest.id:
        return 0.0
    d = MandiDistance.objects.filter(origin=origin, destination=dest).values_list("km", flat=True).first()
    return float(d) if d is not None else 0.0


def rank_mandis(crop, qty=40, rate=DEFAULT_RATE, district="Lucknow"):
    origin = get_mandi_for_district(district)
    prices = mandi_prices(crop)
    avg = current_price(crop)
    res = []
    for m in Mandi.objects.all():
        p = prices.get(m.id)
        price = p[0] if p else avg
        km = distance(origin, m)
        calc = calculate_net_profit(price, qty, km, rate, m.market_fee_pct)
        res.append(dict(mandi=m, mandi_price=int(round(price)), distance_km=int(km), calc=calc,
                        arrivals=p[3] if p else None, price_date=p[4] if p else None, is_origin=(m.id == origin.id)))
    res.sort(key=lambda r: r["calc"]["net_profit"], reverse=True)
    base = next(r for r in res if r["is_origin"])
    for r in res:
        r["diff_vs_nearest"] = round(r["calc"]["net_profit"] - base["calc"]["net_profit"], 2)
        r["diff_per_qtl_vs_nearest"] = round(r["calc"]["net_profit_per_qtl"] - base["calc"]["net_profit_per_qtl"], 2)
        r["is_best"] = r is res[0]
    return res


# ---------------------------------------------------------------- 8.3 MSP + centres
def centre_status(c, today=None):
    today = today or latest_date() + timedelta(days=1)  # "today" = day after last data day
    if c.open_date <= today <= c.close_date:
        return "open"
    return "upcoming" if today < c.open_date else "closed"


def centres_for(crop_code, district="Lucknow", open_only=False):
    origin = get_mandi_for_district(district)
    out = []
    for c in ProcurementCentre.objects.all():
        if crop_code and crop_code not in c.supported_crops.split(","):
            continue
        st = centre_status(c)
        if open_only and st != "open":
            continue
        dm = Mandi.objects.filter(district__iexact=c.district).first()
        km = distance(origin, dm) if dm else 0
        out.append(dict(obj=c, status=st, distance_km=int(km)))
    out.sort(key=lambda x: (x["status"] != "open", x["distance_km"]))
    return out


def msp_check(crop, district="Lucknow", price=None):
    price = price or current_price(crop)
    msp = float(crop.msp) if crop.msp else None
    cs = centres_for(crop.code, district) if msp else []
    open_cs = [c for c in cs if c["status"] == "open"]
    return dict(has_msp=msp is not None, msp=msp, price=price, below=(msp is not None and price < msp),
                gap=(msp - price) if msp else 0, centres=cs, nearest_open=open_cs[0] if open_cs else None,
                next_centre=cs[0] if cs else None)


# ---------------------------------------------------------------- 8.2 sell / hold
def evaluate_sell_hold(crop, qty=40, hold_days=10, district="Lucknow", price=None, auto_best_days=False):
    origin = get_mandi_for_district(district)
    price = price or current_price(crop)
    tr = trend(crop)
    rain = rain_info(origin)
    msp = msp_check(crop, district, price)
    max_days = max(1, crop.storable_days)

    def hold_calc(n):
        n = min(n, max_days)
        sg = seasonal_gain(crop, n)
        gain = price * sg * qty
        storage = crop.storage_cost_per_qtl_month / 30.0 * n * qty
        spoil = crop.spoilage_pct_month / 100.0 * (n / 30.0) * price * qty
        return dict(days=n, seasonal_gain=sg, gross=gain, storage=storage, spoilage=spoil, net=gain - storage - spoil,
                    future_price=price * (1 + sg))

    days = hold_days
    hc = hold_calc(days)
    if auto_best_days and not crop.perishable:
        cands = [hold_calc(n) for n in HOLD_CANDIDATES if n <= max_days]
        if cands:
            hc = max(cands, key=lambda c: c["net"])
            days = hc["days"]
    sale_value = price * qty
    threshold = HOLD_THRESHOLD * sale_value

    if crop.perishable or crop.storable_days <= 10:
        code, color, reason = "SELL_NOW", "amber", "perishable"
    elif rain["high"]:
        code, color, reason = "SELL_NOW", "amber", "rain"
    elif msp["below"] and msp["nearest_open"]:
        code, color, reason = "SELL_MSP", "blue", "msp"
    elif hc["net"] > threshold and tr["label"] != "falling":
        code, color, reason = "HOLD", "emerald", "hold"
    elif tr["label"] == "rising" or (hc["net"] > 0 and tr["label"] != "falling"):
        code, color, reason = "WAIT", "teal", "wait"
    else:
        code, color, reason = "SELL_NOW", "teal", "default"

    return dict(code=code, color=color, reason_key=reason, crop=crop, price=round(price, 0), qty=qty,
                hold_days=days, expected_future_price=round(hc["future_price"], 0),
                seasonal_gain_pct=round(hc["seasonal_gain"] * 100, 1), storage_cost=round(hc["storage"], 0),
                spoilage_loss=round(hc["spoilage"], 0), net_hold_gain=round(hc["net"], 0),
                gross_hold_gain=round(hc["gross"], 0), threshold=round(threshold, 0),
                trend=tr, rain=rain, msp=msp, target_alert=int(round(price * 1.03 / 10) * 10))


# ---------------------------------------------------------------- 8.4 fair price
def fair_band(crop, district="Lucknow", n_nearby=4):
    origin = get_mandi_for_district(district)
    near = sorted(Mandi.objects.all(), key=lambda m: distance(origin, m))[:n_nearby]
    since = latest_date() - timedelta(days=30)
    qs = clean_qs(crop).filter(mandi__in=near, date__gte=since)
    lows = list(qs.values_list("min_price", flat=True))
    highs = list(qs.values_list("max_price", flat=True))
    if not lows:
        p = current_price(crop)
        return round(p * 0.95), round(p * 1.05)
    return int(round(statistics.median(lows) / 10) * 10), int(round(statistics.median(highs) / 10) * 10)


def check_fair_price(crop, offer, district="Lucknow"):
    lo, hi = fair_band(crop, district)
    return dict(crop=crop, trader_offer=offer, fair_min=lo, fair_max=hi, modal_avg=current_price(crop),
                is_underpaid=offer < lo, is_premium=offer > hi, difference=round(offer - lo, 2))


# ---------------------------------------------------------------- template-shaped crop cards
def history(crop, n):
    return [int(round(p)) for _, p in daily_series(crop, n)]


def crop_card(crop, district="Lucknow", lang="en"):
    """Dictionary shaped like the original front-end sample data, built from the database."""
    from . import i18n
    tr = trend(crop)
    price = current_price(crop)
    lo, hi = fair_band(crop, district)
    adv = evaluate_sell_hold(crop, 40, 10, district)
    s = daily_series(crop, 1)
    day_rows = clean_qs(crop).filter(date=s[0][0]) if s else []
    mins = [r.min_price for r in day_rows]
    maxs = [r.max_price for r in day_rows]
    msp = float(crop.msp) if crop.msp else None
    return dict(
        id=crop.code, name=crop.name, name_hi=f"{crop.name_hi} ({crop.name})", emoji=crop.emoji, category=crop.category,
        aliases=[a.strip() for a in crop.aliases.split(",") if a.strip()], perishable=crop.perishable,
        perishability_level=("High (Highly Perishable)" if crop.perishable else ("Medium" if crop.spoilage_pct_month >= 1 else "Low")),
        storable_days=crop.storable_days, cold_storage_cost_per_quintal_month=crop.storage_cost_per_qtl_month,
        spoilage_pct_month=crop.spoilage_pct_month, msp=int(msp) if msp else None,
        fair_price_min=lo, fair_price_max=hi, current_modal_price=int(round(price)),
        min_price=int(min(mins)) if mins else lo, max_price=int(max(maxs)) if maxs else hi,
        change_pct=tr["change_pct"], trend_summary=i18n.trend_summary(tr, lang),
        recommendation=i18n.decision_label(adv["code"], lang), recommendation_reason=i18n.reason_text(adv, lang),
        decision_code=adv["code"], trend_label=tr["label"],
        history_7d=history(crop, 7), history_15d=history(crop, 15), history_30d=history(crop, 30),
        history_dates_30d=[d.strftime("%d %b") for d, _ in daily_series(crop, 30)],
        data_date=latest_date(),
    )
