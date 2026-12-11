"""
Master tables taken from the Krishi Drishti Synthetic Data Sheet (sections 2.1-2.3).
All values are the sheet's SIMULATED assumptions (fee %, storage cost, spoilage, MSP).
"""

# 2.1 Mandis: code, name, district, lat, lng, size factor, fee %
MANDIS = [
    ("M01", "Lucknow Mandi",   "Lucknow",   26.85, 80.95, 2.0, 2.0),
    ("M02", "Kanpur Mandi",    "Kanpur",    26.45, 80.35, 1.8, 2.0),
    ("M03", "Varanasi Mandi",  "Varanasi",  25.32, 82.97, 1.5, 2.0),
    ("M04", "Prayagraj Mandi", "Prayagraj", 25.43, 81.85, 1.5, 2.0),
    ("M05", "Ayodhya Mandi",   "Ayodhya",   26.80, 82.20, 1.0, 2.0),
    ("M06", "Barabanki Mandi", "Barabanki", 26.93, 81.19, 0.8, 2.0),
    ("M07", "Hardoi Mandi",    "Hardoi",    27.40, 80.13, 0.8, 2.0),
    ("M08", "Sitapur Mandi",   "Sitapur",   27.57, 80.68, 0.7, 2.0),
    ("M09", "Unnao Mandi",     "Unnao",     26.55, 80.49, 0.7, 2.0),
    ("M10", "Raebareli Mandi", "Raebareli", 26.23, 81.23, 0.7, 2.0),
]

# 2.2 Crops: code, name, hindi, category, emoji, perishable, max_storage_days,
#            storage Rs/qtl/month, spoilage %/month, MSP (None = no MSP)
CROPS = [
    ("potato",  "Potato",  "आलू",   "Vegetable", "🥔", False, 180, 30, 1.5, None),
    ("onion",   "Onion",   "प्याज", "Vegetable", "🧅", False,  90, 15, 3.0, None),
    ("tomato",  "Tomato",  "टमाटर", "Vegetable", "🍅", True,    7,  0, 40.0, None),
    ("wheat",   "Wheat",   "गेहूं", "Cereal",    "🌾", False, 365,  8, 0.5, 2425),
    ("paddy",   "Paddy",   "धान",   "Cereal",    "🌾", False, 365,  8, 0.5, 2369),
    ("mustard", "Mustard", "सरसों", "Oilseed",   "🌼", False, 365, 10, 0.5, 5950),
    ("maize",   "Maize",   "मक्का", "Cereal",    "🌽", False, 240,  8, 1.0, 2400),
    ("arhar",   "Arhar",   "अरहर",  "Pulse",     "🫘", False, 365, 10, 0.5, 8000),
]

# Local names (section 2.2) + extra dialect spellings (PDR section 10)
CROP_ALIASES = {
    "potato":  ["aloo", "aaloo", "alu", "batata", "aluva", "आलू", "आलु", "बटाटा", "अलुआ"],
    "onion":   ["pyaz", "pyaaj", "pyaj", "pyaaz", "kanda", "प्याज", "प्याज़", "पियाज", "पियाज़"],
    "tomato":  ["tamatar", "timatar", "tamatarwa", "टमाटर", "टमाटार", "टिमाटर"],
    "wheat":   ["gehu", "gehun", "genhu", "gohun", "kanak", "गेहूं", "गेहूँ", "गेहू", "गहूं", "गेंहू", "गेंहूँ", "गोहूं"],
    "paddy":   ["dhan", "dhaan", "dhanwa", "chawal", "धान", "धानी", "चावल"],
    "mustard": ["sarson", "sarso", "sorisa", "toria", "raai", "सरसों", "सरसो", "सरसौं", "राई", "तोरिया"],
    "maize":   ["makka", "makai", "makkai", "मक्का", "मकई", "मक्की", "मकाई"],
    "arhar":   ["arhar", "tur", "tuar", "rahar", "dal", "अरहर", "तुअर", "रहर", "तूर"],
}

# Names of crops in each reply language (used when writing replies)
CROP_NAMES = {
    "potato":  {"en": "Potato",  "hi": "आलू",   "aw": "आलू",    "bh": "आलू"},
    "onion":   {"en": "Onion",   "hi": "प्याज", "aw": "पियाज",  "bh": "पियाज"},
    "tomato":  {"en": "Tomato",  "hi": "टमाटर", "aw": "टमाटर",  "bh": "टमाटर"},
    "wheat":   {"en": "Wheat",   "hi": "गेहूं", "aw": "गेहूं",   "bh": "गेहूं"},
    "paddy":   {"en": "Paddy",   "hi": "धान",   "aw": "धान",    "bh": "धान"},
    "mustard": {"en": "Mustard", "hi": "सरसों", "aw": "सरसों",  "bh": "सरसों"},
    "maize":   {"en": "Maize",   "hi": "मक्का", "aw": "मकई",    "bh": "मकई"},
    "arhar":   {"en": "Arhar (Tur)", "hi": "अरहर", "aw": "अरहर", "bh": "रहर"},
}

# 2.3 Road distance matrix (km), order M01..M10
DIST = [
    [0, 97, 343, 236, 161, 33, 132, 110, 74, 97],
    [97, 0, 378, 244, 244, 129, 140, 167, 23, 118],
    [343, 378, 0, 147, 236, 328, 475, 440, 368, 262],
    [236, 244, 147, 0, 203, 233, 361, 344, 240, 141],
    [161, 244, 236, 203, 0, 132, 280, 225, 224, 150],
    [33, 129, 328, 233, 132, 0, 152, 113, 106, 101],
    [132, 140, 475, 361, 280, 152, 0, 75, 131, 221],
    [110, 167, 440, 344, 225, 113, 75, 0, 149, 206],
    [74, 23, 368, 240, 224, 106, 131, 149, 0, 106],
    [97, 118, 262, 141, 150, 101, 221, 206, 106, 0],
]

# Average arrivals per mandi-day (qtl), section 3
AVG_ARRIVALS = {"arhar": 194, "maize": 455, "mustard": 384, "onion": 769,
                "paddy": 1557, "potato": 1147, "tomato": 663, "wheat": 1938}

# Dates (festival_window = 7 days before the festival)
FESTIVALS = ["2023-11-12", "2024-10-31", "2025-10-20", "2026-11-08",   # Diwali
             "2023-10-24", "2024-10-12", "2025-10-02", "2026-10-20",   # Dussehra
             "2024-03-25", "2025-03-14", "2026-03-04"]                 # Holi

DATA_START = "2023-11-16"
DATA_END = "2026-11-14"
TOTAL_ROWS = 71598
