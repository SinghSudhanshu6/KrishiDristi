"""Parse the Krishi Drishti synthetic data sheet PDF into small CSV files.
Usage: python tools/parse_sheet.py path/to/Krishi_Drishti_Synthetic_Data_Sheet.pdf
Needs the `pdftotext` command (poppler-utils)."""
import re, subprocess, sys, csv, pathlib

pdf = sys.argv[1]
out = pathlib.Path(__file__).resolve().parent.parent / "core" / "data"
txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout

# 1. monthly median modal prices (section 4)
crops = ["arhar", "maize", "mustard", "onion", "paddy", "potato", "tomato", "wheat"]
with open(out / "monthly_medians.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["month"] + crops)
    for line in txt.splitlines():
        m = re.match(r"^\s*(20\d\d-\d\d)\s+((?:\d+\s+){7}\d+)\s*$", line)
        if m: w.writerow([m.group(1)] + m.group(2).split())

# 2. sample records (section 5): last 3 trading days
rows = []
pat = re.compile(r"^\s*(2026-11-1[234])\s+(\w+)\s+(\w+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+(\d)\s*(\d*)\s*$")
for line in txt.splitlines():
    m = pat.match(line)
    if m: rows.append(m.groups())
with open(out / "sample_records.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date","district","crop","min_price","modal_price","max_price","arrivals_qtl","rain_7d_mm","temp_max_c","festival_window","msp_rs_qtl"])
    w.writerows(rows)
print("monthly rows:", sum(1 for _ in open(out/"monthly_medians.csv"))-1, "sample rows:", len(rows))
