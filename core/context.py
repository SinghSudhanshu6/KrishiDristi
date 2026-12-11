from . import i18n
from .ui_strings import js_strings
import json


def ui_lang_of(request):
    lang = request.session.get("ui_lang", "en") if hasattr(request, "session") else "en"
    return lang if lang in i18n.UI_LANGS else "en"


def site(request):
    from . import engine
    from .models import Crop
    lang = ui_lang_of(request)
    key = "kd_ticker_" + lang
    from django.core.cache import cache
    ticker = cache.get(key)
    if ticker is None:
        ticker = []
        for c in Crop.objects.all():
            tr = engine.trend(c)
            price = int(round(engine.current_price(c)))
            nm = c.name if lang == "en" else c.name_hi
            ticker.append(dict(emoji=c.emoji, label=f"{nm}", price=f"{price:,}", change_pct=tr["change_pct"],
                               below_msp=bool(c.msp and price < float(c.msp))))
        cache.set(key, ticker, 300)
    return dict(ui_lang=lang, ticker=ticker, js_strings=json.dumps(js_strings(lang), ensure_ascii=False))
