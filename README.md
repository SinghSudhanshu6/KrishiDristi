# 🌾 KrishiDristi (Krishi Drishti)

**Mandi price intelligence for farmers: know when and where to sell your crop.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5%2B-092E20?logo=django&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/UI-Tailwind%20CSS-06B6D4?logo=tailwindcss&logoColor=white)

KrishiDristi helps farmers in Uttar Pradesh decide **when and where to sell their crop**. It compares prices across mandis, subtracts transport cost, mandi fee, storage and spoilage, and tells the farmer whether to **Sell, Hold or Wait**, with the expected net profit shown in numbers.

It is a full-stack Django application with a web dashboard, a WhatsApp/IVR chat simulator, and webhooks for real WhatsApp and phone channels, so farmers with basic phones can use it too.

> **Note:** All price data in this repository is synthetic (built from a Synthetic Mandi Data Sheet). It can be replaced with real Agmarknet data using the included ingest command.

<!-- Add screenshots here, for example:
![Price Advisor](docs/advisor.png)
![Chat Simulator](docs/simulator.png)
-->

---

## ✨ Features

| Feature | What it does |
|---|---|
| **Price Advisor** | Finds the best mandi by net profit and gives Sell / Hold / Wait advice with a 45-day price trend chart, fair-price band and trader-offer check |
| **Mandi Finder** | Ranked list of mandis using a 10x10 distance matrix, mandi fees and transport cost |
| **MSP & Schemes** | Minimum Support Price and procurement-centre information (illustrative) |
| **Chat Simulator** | WhatsApp and feature-phone IVR simulators with spoken (text-to-speech) replies |
| **Voice Hub** | Voice and missed-call oriented advisory flow |
| **Officer Dashboard** | Statistics built from real database records |
| **PDF Reports** | Downloadable report generated with ReportLab |
| **Multilingual Chat** | Hindi, English, Awadhi and Bhojpuri; understands number words and Devanagari digits |
| **Extras** | Price alerts, group pools, thumbs up/down feedback, rate limiting and webhook signature checks |

---

## 🛠 Tech Stack

- **Backend:** Python 3, Django 5+
- **Database:** SQLite by default (PostgreSQL optional)
- **Reports:** ReportLab
- **Frontend:** Tailwind CSS, Lucide icons and Chart.js (loaded from CDNs)

---

## 🚀 Getting Started

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/KrishiDristi.git
cd KrishiDristi

# 2. (optional) create a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up the database
python manage.py migrate
python manage.py seed_data      # loads masters + ~71,600 price rows + demo data (~30 s)

# 5. Run the server
python manage.py runserver      # http://127.0.0.1:8000/
```

A ready database (`db.sqlite3`) is included, so `python manage.py runserver` alone also works.

To use the admin panel: `python manage.py createsuperuser` and open `/admin/`.

---

## 🧭 Main Pages

| URL | Page |
|---|---|
| `/` | Home |
| `/advisor/` | Price advisor |
| `/mandi-finder/` | Ranked mandis |
| `/msp-schemes/` | MSP and schemes |
| `/simulator/` | WhatsApp and IVR simulator |
| `/voice-hub/` | Voice hub |
| `/dashboard/` | Officer dashboard |
| `/report/pdf/` | PDF report |

The website language can be switched between English and Hindi from the header.

---

## 🔌 API and Webhooks

**REST endpoints**

- `GET /api/prices/`, `/api/advise/`, `/api/fair-price/`
- `POST /api/chat/`, `/api/chat/language/`, `/api/feedback/`, `/api/ivr/`, `/api/missedcall/`, `/api/pool/join/`

**Channel webhooks**

- `/webhooks/whatsapp/` for the WhatsApp Cloud API
- `/webhooks/missedcall/`, `/ivr/start/`, `/ivr/menu/` for missed-call and IVR (TwiML-style XML)

---

## 📁 Project Structure

| Path | Purpose |
|---|---|
| `krishidristi_project/` | Django settings, URLs, WSGI/ASGI |
| `core/models.py` | Database models (mandis, crops, prices, farmers, queries, alerts, pools) |
| `core/engine.py` | Rule engine: net profit, Sell/Hold/Wait, MSP, fair-price band |
| `core/master.py` | Master data (mandis, crops, aliases, distances) |
| `core/chat.py`, `core/nlp.py`, `core/ivr.py` | Chat brain, intent/entity parser, phone menu |
| `core/i18n.py`, `core/ui_strings.py`, `core/dialects.py` | Reply text and language support |
| `core/channels/` | WhatsApp and IVR webhooks |
| `core/reports.py` | PDF report generation |
| `core/data/*.csv` | Price dataset, monthly medians, sample records |
| `core/management/commands/` | `seed_data`, `generate_dataset`, `check_alerts`, `ingest_agmarknet` |
| `templates/`, `static/` | HTML templates, CSS and JavaScript |

---

## ⚙️ Configuration

Set these environment variables only if you want the matching feature.

| Variable | Use |
|---|---|
| `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_APP_SECRET` | WhatsApp Cloud API |
| `IVR_CALLBACK_URL`, `IVR_API_KEY` | Phone / IVR provider |
| `STT_URL`, `TTS_URL` | Speech-to-text and text-to-speech services |
| `DATA_GOV_API_KEY` | Live prices via `python manage.py ingest_agmarknet` |
| `KD_DASHBOARD_LOGIN=1` | Require officer login for the dashboard |
| `POSTGRES_DB`, etc. | Use PostgreSQL instead of SQLite |

To get price alerts, schedule `python manage.py check_alerts` (for example with cron).

---

## 🧪 Tests

```bash
python manage.py test
```

---

## ⚠️ Notes and Limitations

- The data sheet only lists monthly medians and the last three days, so `generate_dataset` rebuilds the daily CSV to match them. All values are simulated; replace them with real Agmarknet data (same columns) when available.
- Awadhi and Bhojpuri wording should be reviewed by native speakers.
- Procurement centres and dates are illustrative. Verify them officially.
- Live WhatsApp, telephony, speech services and the data.gov.in call need your own accounts and keys and were not tested offline.

---
