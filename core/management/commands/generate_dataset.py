"""
Rebuilds core/data/krishi_drishti_mandi_prices.csv (the training file named in the data sheet).

The sheet only prints monthly medians and the last three trading days, so the
daily file is re-created to match them: every month's median modal price equals
the sheet's table, mandi price levels come from the 12-14 Nov sample rows, and
those last three days are copied exactly. 71,598 rows, Sundays closed, ~3% missing,
~0.15% deliberate typos/spikes. Pure python, fixed seed. Usage:
    python manage.py generate_dataset
"""
import csv, math, random, statistics
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from django.core.management.base import BaseCommand

from core import master

DATA = Path(__file__).resolve().parent.parent.parent / "data"


def month_key(d):
    return f"{d.year}-{d.month:02d}"


class Command(BaseCommand):
    help = "Generate the synthetic mandi price CSV from the data sheet's tables"

    def handle(self, *a, **o):
        rnd = random.Random(20261114)
        crops = [c[0] for c in master.CROPS]
        mandis = master.MANDIS
        msp = {c[0]: c[9] for c in master.CROPS}

        # monthly medians from the sheet
        targets = {}
        with open(DATA / "monthly_medians.csv") as f:
            for r in csv.DictReader(f):
                for c in crops:
                    targets[(r["month"], c)] = float(r[c])
        months = sorted({m for m, _ in targets})

        # sample rows (exact copy for last 3 days) + mandi price level vs crop median
        sample = list(csv.DictReader(open(DATA / "sample_records.csv")))
        name_to_code = {m[2]: m[0] for m in mandis}
        by_day_crop = defaultdict(list)
        for r in sample:
            p = float(r["modal_price"])
            by_day_crop[(r["date"], r["crop"].lower())].append(p)
        ratio_acc = defaultdict(list)
        for r in sample:
            c = r["crop"].lower()
            med = statistics.median(by_day_crop[(r["date"], c)])
            p = float(r["modal_price"])
            if 0.5 < p / med < 2:  # skip the sheet's deliberate typo rows
                ratio_acc[(name_to_code[r["district"]], c)].append(p / med)
        ratio = {k: sum(v) / len(v) for k, v in ratio_acc.items()}

        # smooth anchor price: linear interpolation between mid-month targets
        anchors = []
        for m in months:
            y, mo = map(int, m.split("-"))
            mid = date(y, mo, 15) if m != "2026-11" else date(2026, 11, 7)
            anchors.append((mid, m))

        def base_price(c, d):
            if d <= anchors[0][0]:
                return targets[(anchors[0][1], c)]
            if d >= anchors[-1][0]:
                return targets[(anchors[-1][1], c)]
            for (d0, m0), (d1, m1) in zip(anchors, anchors[1:]):
                if d0 <= d <= d1:
                    t = (d - d0).days / (d1 - d0).days
                    return targets[(m0, c)] * (1 - t) + targets[(m1, c)] * t

        start, end = date.fromisoformat(master.DATA_START), date.fromisoformat(master.DATA_END)
        days = [start + timedelta(n) for n in range((end - start).days + 1)]
        days = [d for d in days if d.weekday() != 6]  # Sundays closed

        fest = [date.fromisoformat(x) for x in master.FESTIVALS]
        def festival(d):
            return int(any(0 <= (f - d).days <= 7 for f in fest))

        # weather: one rain process per district, seasonal temperature
        districts = [m[2] for m in mandis]
        rain = {dist: {} for dist in districts}
        wet = {dist: 0.0 for dist in districts}
        common = 0.0
        day_all = [start + timedelta(n) for n in range((end - start).days + 1)]
        daily_rain = {dist: [] for dist in districts}
        for d in day_all:
            season = 1.0 if d.month in (6, 7, 8, 9) else (0.25 if d.month in (10, 5) else 0.06)
            common = 0.7 * common + 0.3 * rnd.random()
            for dist in districts:
                p = season * (0.35 + 0.5 * common)
                daily_rain[dist].append(rnd.expovariate(1 / 14) if rnd.random() < p else 0.0)
        for dist in districts:
            for i, d in enumerate(day_all):
                rain[dist][d] = round(sum(daily_rain[dist][max(0, i - 6): i + 1]), 1)
        def tmax(d, dist_off):
            doy = d.timetuple().tm_yday
            return round(31 + 10 * math.sin((doy - 100) / 365 * 2 * math.pi) + dist_off + rnd.gauss(0, 2.2) ), 1)
        toff = {dist: rnd.uniform(-1, 1) for dist in districts}
        temp = {(dist, d): tmax(d, toff[dist]) for dist in districts for d in days}

        # price series with smooth noise
        rows = []
        for (code, mname, dist, lat, lng, size, fee) in mandis:
            for c in crops:
                level = ratio.get((code, c), 1.0 + rnd.uniform(-0.02, 0.02))
                noise = 0.0
                for d in days:
                    noise = 0.85 * noise + rnd.gauss(0, 0.006)
                    modal = base_price(c, d) * level * (1 + noise + rnd.gauss(0, 0.007))
                    rows.append([d, code, mname, dist, c, modal])

        # one correction pass so each month's median equals the sheet's table
        buckets = defaultdict(list)
        for r in rows:
            buckets[(month_key(r[0]), r[4])].append(r[5])
        corr = {k: targets[k] / statistics.median(v) for k, v in buckets.items()}
        arr_mean = {c: master.AVG_ARRIVALS[c] for c in crops}
        out = []
        for d, code, mname, dist, c, modal in rows:
            if rnd.random() < 0.03:
                continue  # ~3% missing
            modal *= corr[(month_key(d), c)]
            modal = round(modal / 10) * 10
            lo = round(modal * (1 - rnd.uniform(0.02, 0.06)) / 10) * 10
            hi = round(modal * (1 + rnd.uniform(0.02, 0.07)) / 10) * 10
            size = next(m[5] for m in mandis if m[0] == code)
            arrivals = max(20, round(arr_mean[c] * size / 1.19 * rnd.uniform(0.6, 1.4)))
            out.append([d.isoformat(), code, mname, dist, c.capitalize(), lo, modal, hi, arrivals,
                        rain[dist][d], temp[(dist, d)], festival(d), msp[c] if msp[c] else ""])

        # last 3 trading days: exact sample rows
        sample_days = {"2026-11-12", "2026-11-13", "2026-11-14"}
        out = [r for r in out if r[0] not in sample_days]
        code_by_dist = {m[2]: (m[0], m[1]) for m in mandis}
        for r in sample:
            code, mname = code_by_dist[r["district"]]
            out.append([r["date"], code, mname, r["district"], r["crop"], int(r["min_price"]), int(r["modal_price"]),
                        int(r["max_price"]), int(r["arrivals_qtl"]), float(r["rain_7d_mm"]), float(r["temp_max_c"]),
                        int(r["festival_window"]), int(r["msp_rs_qtl"]) if r["msp_rs_qtl"] else ""])
        protected = {(r[0], r[2], r[4]) for r in out if r[0] in sample_days}

        # trim to exactly the sheet's row count
        out.sort(key=lambda r: (r[0], r[1], r[4]))
        extra = len(out) - master.TOTAL_ROWS
        if extra > 0:
            cand = [i for i, r in enumerate(out) if (r[0], r[2], r[4]) not in protected]
            drop = set(rnd.sample(cand, extra))
            out = [r for i, r in enumerate(out) if i not in drop]

        # ~0.15% deliberate typos / spikes (not in the sample days)
        cand = [i for i, r in enumerate(out) if r[0] not in sample_days]
        for i in rnd.sample(cand, round(0.0015 * len(out))):
            r = out[i]
            kind = rnd.choice(["x10", "spike", "drop"])
            if kind == "x10": r[6] = r[6] * 10; r[7] = max(r[7], r[6]); r[5] = min(r[5], r[6])
            elif kind == "spike": r[6] = round(r[6] * rnd.uniform(1.8, 2.6) / 10) * 10; r[7] = max(r[7], r[6])
            else: r[6] = round(r[6] * rnd.uniform(0.25, 0.45) / 10) * 10; r[5] = min(r[5], r[6])

        path = DATA / "krishi_drishti_mandi_prices.csv"
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "mandi_id", "mandi", "district", "crop", "min_price", "modal_price", "max_price",
                        "arrivals_qtl", "rain_7d_mm", "temp_max_c", "festival_window", "msp_rs_qtl"])
            w.writerows(out)
        self.stdout.write(self.style.SUCCESS(f"wrote {len(out)} rows to {path}"))
