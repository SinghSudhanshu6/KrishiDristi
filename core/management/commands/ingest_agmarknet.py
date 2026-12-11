"""
Daily price refresh from the Agmarknet open API on data.gov.in (PDR F1 / section 9). Needs an API key:
    DATA_GOV_API_KEY=... python manage.py ingest_agmarknet --state "Uttar Pradesh" [--limit 1000]
Records are mapped to the same columns as the data sheet (min/modal/max price per quintal, arrivals). Existing days are updated.
Also: python manage.py ingest_agmarknet --csv path/to/file.csv   (columns: date,district,crop,min_price,modal_price,max_price,arrivals_qtl)
NOTE: the live API call could not be tested offline - check the resource id / field names against data.gov.in.
"""
import csv, json, os, urllib.parse, urllib.request
from datetime import datetime

from django.core.management.base import BaseCommand, CommandError

from core import engine
from core.models import Crop, Mandi, PriceRecord

RESOURCE = "9ef84268-d588-465a-a308-a864a43d0070"  # Current daily price of commodities (Agmarknet)
NAME_MAP = {"potato": "potato", "onion": "onion", "tomato": "tomato", "wheat": "wheat", "paddy(dhan)(common)": "paddy", "paddy": "paddy",
            "mustard": "mustard", "maize": "maize", "arhar (tur/red gram)(whole)": "arhar", "arhar": "arhar"}


class Command(BaseCommand):
    help = "Load daily mandi prices from data.gov.in (Agmarknet) or a CSV"

    def add_arguments(self, p):
        p.add_argument("--state", default="Uttar Pradesh")
        p.add_argument("--limit", type=int, default=1000)
        p.add_argument("--csv")

    def handle(self, *a, **o):
        rows = []
        if o["csv"]:
            with open(o["csv"], newline="") as f:
                rows = [dict(date=r["date"], district=r["district"], crop=r["crop"], lo=r["min_price"], mo=r["modal_price"], hi=r["max_price"], arr=r.get("arrivals_qtl", 0)) for r in csv.DictReader(f)]
        else:
            key = os.environ.get("DATA_GOV_API_KEY")
            if not key:
                raise CommandError("Set DATA_GOV_API_KEY (free key from data.gov.in)")
            url = f"https://api.data.gov.in/resource/{RESOURCE}?" + urllib.parse.urlencode(
                {"api-key": key, "format": "json", "limit": o["limit"], "filters[state]": o["state"]})
            data = json.loads(urllib.request.urlopen(url, timeout=30).read().decode())
            for r in data.get("records", []):
                rows.append(dict(date=datetime.strptime(r["arrival_date"], "%d/%m/%Y").date().isoformat(), district=r["district"],
                                 crop=r["commodity"], lo=r["min_price"], mo=r["modal_price"], hi=r["max_price"], arr=0))
        crops = {c.code: c for c in Crop.objects.all()}
        mandis = {m.district.lower(): m for m in Mandi.objects.all()}
        n = 0
        for r in rows:
            code = NAME_MAP.get(r["crop"].strip().lower())
            m = mandis.get(r["district"].strip().lower())
            if not code or not m:
                continue
            PriceRecord.objects.update_or_create(mandi=m, crop=crops[code], date=r["date"], defaults=dict(
                min_price=float(r["lo"]), modal_price=float(r["mo"]), max_price=float(r["hi"]), arrivals_qtl=float(r["arr"] or 0), source="agmarknet"))
            n += 1
        engine.clear_cache()
        self.stdout.write(self.style.SUCCESS(f"{n} price rows saved"))
