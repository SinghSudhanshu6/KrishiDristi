"""Weekly advisory PDF made with ReportLab (PDR section 11). English text (ReportLab cannot shape Devanagari without extra fonts)."""
import io
import re
from datetime import timedelta

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import engine, i18n
from .models import Crop, Mandi, Query

GREEN = colors.HexColor("#065f46")


def _tbl(data, widths):
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), GREEN), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("FONTSIZE", (0, 0), (-1, -1), 8), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                           ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return t


def build_pdf():
    from .views import weekly_brief
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm,
                            title="KrishiDristi Weekly Mandi Advisory Report")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], textColor=GREEN, fontSize=20)
    h2 = ParagraphStyle("h2", parent=ss["Heading3"], textColor=GREEN, spaceBefore=10)
    small = ParagraphStyle("s", parent=ss["Normal"], fontSize=8, textColor=colors.HexColor("#475569"))
    body = ParagraphStyle("b", parent=ss["Normal"], fontSize=9, leading=12)
    el = [Paragraph("KrishiDristi - Weekly Mandi Advisory Report", h1),
          Paragraph(f"Uttar Pradesh | Data date: {i18n.fmt_date(engine.latest_date())} | Source: Agmarknet-format data (simulated)", small),
          Spacer(1, 6), Paragraph("Weekly brief", h2), Paragraph(re.sub(r"<(?!/?strong)[^>]+>", "", weekly_brief()).replace("strong", "b"), body),
          Paragraph("1. Modal rates and advice (Lucknow farmer, 40 qtl)", h2)]
    rows = [["Crop", "Modal Rs/qtl", "10-day trend", "MSP", "Advice"]]
    for c in Crop.objects.all():
        a = engine.evaluate_sell_hold(c, 40, 10, "Lucknow", auto_best_days=True)
        rows.append([c.name, f"{int(a['price']):,}", i18n.trend_summary(a["trend"], "en"), f"{int(c.msp):,}" if c.msp else "N/A",
                     i18n.decision_label(a["code"], "en", a["hold_days"])])
    el.append(_tbl(rows, [28 * mm, 28 * mm, 50 * mm, 22 * mm, 52 * mm]))
    el.append(Paragraph("2. Mandi price comparison (modal Rs/qtl, latest day)", h2))
    crops = list(Crop.objects.all())
    prices = {c.code: engine.mandi_prices(c) for c in crops}
    rows = [["Mandi"] + [c.name for c in crops]]
    for m in Mandi.objects.all():
        rows.append([m.district] + [f"{int(prices[c.code][m.id][0]):,}" if m.id in prices[c.code] else "-" for c in crops])
    el.append(_tbl(rows, [26 * mm] + [19.5 * mm] * 8))
    el.append(Paragraph("3. Procurement centres", h2))
    rows = [["Centre", "District", "Window", "Status"]]
    for c in engine.centres_for(None, "Lucknow"):
        o = c["obj"]
        rows.append([o.name[:42], o.district, f"{o.open_date:%d %b %Y} - {o.close_date:%d %b %Y}", c["status"]])
    el.append(_tbl(rows, [70 * mm, 26 * mm, 55 * mm, 22 * mm]))
    since = Query.objects.filter(created_at__gte=__import__("django").utils.timezone.now() - timedelta(days=7))
    el.append(Paragraph("4. Farmer queries (last 7 days)", h2))
    rows = [["Language", "Queries"]] + [[i18n.LANG_NAMES[l] if l == "en" else {"hi": "Hindi", "aw": "Awadhi", "bh": "Bhojpuri"}[l], since.filter(language=l).count()] for l in ("hi", "aw", "bh", "en")]
    el.append(_tbl(rows, [50 * mm, 30 * mm]))
    el.append(Spacer(1, 10))
    el.append(Paragraph("Every answer shows its data source and date. Advice is guidance, not a financial guarantee.", small))
    doc.build(el)
    return buf.getvalue()
