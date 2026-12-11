"""
Loads everything the app needs: masters from the data sheet, the 71,598 price rows,
data cleaning, procurement centres, group pools, a demo farmer and demo query history.

    python manage.py seed_data            # full load (idempotent)
    python manage.py seed_data --no-demo-queries
"""
import csv, random, statistics
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core import master
from core.models import (Farmer, Mandi, MandiDistance, Crop, PriceRecord, Query, ProcurementCentre, GroupPool)

DATA = Path(__file__).resolve().parent.parent.parent / "data"


def flag_outliers():
    """Data cleaning (data sheet: ~0.15% deliberate typos/spikes). A row is an outlier when its
    modal price is far from the median of its neighbours in the same mandi-crop series, or when
    min <= modal <= max is violated."""
    bad = []
    series = defaultdict(list)
    for pid, mandi_id, crop_id, d, lo, mo, hi in PriceRecord.objects.order_by("date").values_list(
            "id", "mandi_id", "crop_id", "date", "min_price", "modal_price", "max_price"):
        series[(mandi_id, crop_id)].append((pid, mo, lo, hi))
    for rows in series.values():
        n = len(rows)
        for i, (pid, mo, lo, hi) in enumerate(rows):
            nb = [rows[j][1] for j in range(max(0, i - 6), min(n, i + 7)) if j != i]
            med = statistics.median(nb)
            if mo > 1.6 * med or mo < 0.6 * med or lo > mo or mo > hi:
                bad.append(pid)
    PriceRecord.objects.filter(id__in=bad).update(is_outlier=True)
    return len(bad)


class Command(BaseCommand):
    help = "Seed KrishiDristi with the data-sheet masters, price history and sample operational data"

    def add_arguments(self, p):
        p.add_argument("--no-demo-queries", action="store_true")
        p.add_argument("--no-prices", action="store_true", help="skip the 71k price rows")

    @transaction.atomic
    def handle(self, *a, **o):
        self.stdout.write("Loading masters ...")
        for code, name, dist, lat, lng, size, fee in master.MANDIS:
            Mandi.objects.update_or_create(code=code, defaults=dict(
                name=name, district=dist, lat=lat, lng=lng, size_factor=size, market_fee_pct=fee))
        mandis = {m.code: m for m in Mandi.objects.all()}
        codes = [m[0] for m in master.MANDIS]
        for i, row in enumerate(master.DIST):
            for j, km in enumerate(row):
                MandiDistance.objects.update_or_create(origin=mandis[codes[i]], destination=mandis[codes[j]],
                                                       defaults={"km": km})
        for code, name, hi, cat, emoji, perish, days, store, spoil, msp in master.CROPS:
            Crop.objects.update_or_create(code=code, defaults=dict(
                name=name, name_hi=hi, emoji=emoji, category=cat, perishable=perish, storable_days=days,
                storage_cost_per_qtl_month=store, spoilage_pct_month=spoil, msp=msp,
                aliases=", ".join(master.CROP_ALIASES[code])))
        crops = {c.code: c for c in Crop.objects.all()}

        if not o["no_prices"] and not PriceRecord.objects.exists():
            self.stdout.write("Loading price rows (this takes ~20s) ...")
            batch = []
            with open(DATA / "krishi_drishti_mandi_prices.csv", newline="") as f:
                for r in csv.DictReader(f):
                    batch.append(PriceRecord(
                        mandi=mandis[r["mandi_id"]], crop=crops[r["crop"].lower()], date=date.fromisoformat(r["date"]),
                        min_price=float(r["min_price"]), modal_price=float(r["modal_price"]), max_price=float(r["max_price"]),
                        arrivals_qtl=float(r["arrivals_qtl"]), rain_7d_mm=float(r["rain_7d_mm"]),
                        temp_max_c=float(r["temp_max_c"]), festival_window=r["festival_window"] == "1",
                        msp_rs_qtl=float(r["msp_rs_qtl"]) if r["msp_rs_qtl"] else None))
                    if len(batch) >= 5000:
                        PriceRecord.objects.bulk_create(batch, ignore_conflicts=True); batch = []
            PriceRecord.objects.bulk_create(batch, ignore_conflicts=True)
            n = flag_outliers()
            self.stdout.write(f"  {PriceRecord.objects.count()} rows loaded, {n} flagged as outliers by cleaning")

        # Procurement centres (illustrative; verify with official notices - PDR 8.3 says maintain from official sources)
        if not ProcurementCentre.objects.exists():
            C = [
                ("FCI Regional Depot & Purchase Centre", "Lucknow", "Mohanlalganj, Lucknow", "paddy,maize,wheat", "2026-10-01", "2027-01-31", "0522-2984112"),
                ("UP State Agro Procurement Hub", "Barabanki", "Masauli, Barabanki", "paddy,wheat,mustard", "2026-10-01", "2027-01-31", "05248-223491"),
                ("NAFED Cooperative Oilseed & Pulse Hub", "Kanpur", "Bilhaur, Kanpur", "mustard,arhar", "2026-11-01", "2027-01-31", "0512-2771802"),
                ("PCF Kisan Purchase Centre", "Varanasi", "Pindra, Varanasi", "paddy,wheat", "2026-10-15", "2027-01-15", "0542-2500611"),
                ("State Marketing Federation Centre", "Prayagraj", "Handia, Prayagraj", "paddy,arhar,wheat", "2026-10-01", "2027-01-31", "0532-2400318"),
                ("UP Cooperative Marketing Federation (UPPCF)", "Ayodhya", "Rudauli, Ayodhya", "paddy,maize,mustard", "2026-10-10", "2027-01-31", "05278-244120"),
                ("Rabi Procurement Depot (opens March)", "Hardoi", "Sandila, Hardoi", "wheat,mustard", "2027-03-15", "2027-06-15", "05852-263377"),
                ("Rabi Procurement Depot (opens March)", "Sitapur", "Laharpur, Sitapur", "wheat,mustard", "2027-03-15", "2027-06-15", "05862-250914"),
            ]
            for name, dist, loc, cr, od, cd, ph in C:
                ProcurementCentre.objects.create(name=name, district=dist, location=loc, supported_crops=cr,
                                                 open_date=date.fromisoformat(od), close_date=date.fromisoformat(cd), contact=ph)

        if not GroupPool.objects.exists():
            for crop, dist, mandi, veh, n, q, st in [
                ("potato", "Barabanki", "M01", "16-Ton Eicher Heavy Truck", 14, 420, "ready"),
                ("mustard", "Kanpur", "M02", "Tata 1109 LPT", 8, 210, "open"),
                ("paddy", "Sitapur", "M06", "Tata 407", 11, 330, "open")]:
                GroupPool.objects.create(crop=crops[crop], district=dist, target_mandi=mandis[mandi], vehicle_type=veh,
                                         farmers_count=n, total_quantity_qtl=q, status=st)

        Farmer.objects.get_or_create(phone="9876543210", defaults=dict(
            name="Ramesh Verma", language="aw", language_chosen=True, district="Lucknow", crops="potato,wheat"))

        if not o["no_demo_queries"] and not Query.objects.exists():
            self.stdout.write("Creating demo query history for the officer dashboard ...")
            rnd = random.Random(7)
            dists = [(m[2], m[5]) for m in master.MANDIS]
            lang_w = {"Varanasi": [0.35, 0.05, 0.1, 0.5], "Ayodhya": [0.3, 0.05, 0.55, 0.1], "Prayagraj": [0.35, 0.05, 0.45, 0.15]}
            default_w = [0.6, 0.05, 0.25, 0.1]
            crop_w = {"Lucknow": ["potato", "wheat"], "Barabanki": ["potato", "mustard"], "Kanpur": ["wheat", "mustard"],
                      "Varanasi": ["tomato", "paddy"], "Ayodhya": ["paddy", "wheat"], "Prayagraj": ["wheat", "arhar"],
                      "Hardoi": ["wheat", "potato"], "Sitapur": ["paddy", "mustard"], "Unnao": ["potato", "onion"],
                      "Raebareli": ["wheat", "maize"]}
            now = timezone.now()
            demo = {}
            for d, size in dists:
                demo[d] = [Farmer.objects.create(phone=f"demo{m[0][1:]}{i:03d}", name=f"Demo Farmer {i}", district=d,
                                                 language=rnd.choices(["hi", "en", "aw", "bh"], lang_w.get(d, default_w))[0],
                                                 language_chosen=True, crops="potato,wheat")
                           for m in master.MANDIS if m[2] == d for i in range(int(25 * size) + 10)]
            qs = []
            for d, size in dists:
                for _ in range(int(60 * size) + 40):
                    fm = rnd.choice(demo[d])
                    lang = fm.language
                    crop = rnd.choice(crop_w[d] + rnd.choice([list(crops)[:], list(crops)[:]]))
                    qs.append(Query(farmer=fm, channel=rnd.choices(["whatsapp", "ivr", "web"], [0.62, 0.3, 0.08])[0], language=lang,
                                    district=d, raw_text="(demo history)", intent=rnd.choice(["sell_advice", "price", "best_mandi", "msp", "alert"]),
                                    crop=crop, quantity=rnd.choice([10, 20, 30, 40, 50, 80]), answer="",
                                    helpful=rnd.random() < 0.9, est_gain=rnd.choice([0, 400, 900, 1500, 2600]), ))
            created = Query.objects.bulk_create(qs)
            for q in created:  # auto_now_add ignores supplied values; spread timestamps afterwards
                pass
            ids = [q.id for q in created]
            for qid in ids:
                Query.objects.filter(id=qid).update(created_at=now - (timedelta(hours=rnd.random() * 24) if rnd.random() < 0.35 else timedelta(days=rnd.random() * 14)))
        self.stdout.write(self.style.SUCCESS("Seeding complete."))
