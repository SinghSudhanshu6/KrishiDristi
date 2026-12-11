"""
Intent + entity extraction for Hindi / English / Awadhi / Bhojpuri text (PDR 7.1 'extract_intent', section 10).
Rule-based on purpose: crop and unit dictionaries map dialect words to standard entities.
"""
import re
import unicodedata

from .master import CROP_ALIASES

DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
TOKEN_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?|[A-Za-z]+|[\u0900-\u0963\u0966-\u097F]+")

NUM_WORDS = {
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "पाच": 5, "छह": 6, "छः": 6, "छ": 6, "सात": 7, "आठ": 8,
    "नौ": 9, "दस": 10, "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14, "पंद्रह": 15, "पन्द्रह": 15, "पंदरह": 15,
    "सोलह": 16, "सत्रह": 17, "अठारह": 18, "उन्नीस": 19, "बीस": 20, "पच्चीस": 25, "तीस": 30, "पैंतीस": 35,
    "चालीस": 40, "चालिस": 40, "चालिसो": 40, "पैंतालीस": 45, "पचास": 50, "साठ": 60, "पैंसठ": 65, "सत्तर": 70,
    "अस्सी": 80, "नब्बे": 90, "डेढ़": 1.5, "ढाई": 2.5,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
    "ninety": 90, "dus": 10, "bees": 20, "tees": 30, "chalis": 40, "pachas": 50, "saath": 60, "sattar": 70, "assi": 80,
}
HUNDRED = {"सौ", "सो", "sau", "so", "hundred"}
THOUSAND = {"हज़ार", "हजार", "hazar", "hajar", "thousand"}
QTY_UNITS = {"quintal", "quintals", "qtl", "kwintal", "kuntal", "kunatal", "क्विंटल", "क्विन्टल", "क्वींटल", "कुंतल", "कुन्तल",
             "कुंटल", "क्विंटल्स", "कुंतलवा", "क्विटल", "क्विंट", "qntl", "क्विं"}
TON_UNITS = {"ton", "tons", "tonne", "tonnes", "टन"}

DISTRICTS = {
    "Lucknow": ["lucknow", "लखनऊ", "lko"], "Kanpur": ["kanpur", "कानपुर", "cawnpore"],
    "Varanasi": ["varanasi", "banaras", "benaras", "वाराणसी", "बनारस"],
    "Prayagraj": ["prayagraj", "allahabad", "प्रयागराज", "इलाहाबाद"], "Ayodhya": ["ayodhya", "faizabad", "अयोध्या", "फैजाबाद"],
    "Barabanki": ["barabanki", "बाराबंकी"], "Hardoi": ["hardoi", "हरदोई"], "Sitapur": ["sitapur", "सीतापुर"],
    "Unnao": ["unnao", "उन्नाव"], "Raebareli": ["raebareli", "rae", "रायबरेली", "रायबरेलि"],
}

LANG_WORDS = {
    "hi": ["hindi", "हिन्दी", "हिंदी", "हिन्दि"], "en": ["english", "अंग्रेजी", "अंग्रेज़ी", "इंग्लिश"],
    "aw": ["awadhi", "avadhi", "अवधी", "अवधि"], "bh": ["bhojpuri", "भोजपुरी", "भोजपुरि"],
}
LANG_CMD = ["language", "bhasha", "भाषा", "bhaasha", "lang"]
GREET = ["hi", "hello", "hey", "namaste", "namaskar", "नमस्ते", "नमस्कार", "राम", "प्रणाम", "pranam", "ram", "सलाम"]
YES = {"yes", "y", "haan", "han", "ha", "haa", "ok", "okay", "हाँ", "हां", "हा", "जी", "ji", "हौ", "हाँजी", "ठीक", "theek", "yep", "sure", "हो"}
NO = {"no", "n", "nahi", "nahin", "na", "नहीं", "नही", "ना", "नाही", "नइखे", "नाहीं", "नहि"}

ALERT_K = ["alert", "अलर्ट", "सूचना", "notify", "remind", "cross", "पार", "tell me when", "let me know", "पहुंच", "पहुँच", "reach", "पहुंचै", "जब भाव"]
MSP_K = ["msp", "एमएसपी", "समर्थन", "सरकारी", "खरीद केंद्र", "खरीद केन्द्र", "खरीद केंद", "procurement", "purchase cent", "support price",
         "sarkari", "नाफेड", "nafed", "fci", "खरीद सेंटर", "क्रय केंद्र", "क्रय केन्द्र"]
BEST_K = ["best mandi", "which mandi", "kaun mandi", "kaun si mandi", "कौन सी मंडी", "कौन मंडी", "कौन सी मण्डी", "किस मंडी", "किस मण्डी",
          "कहां बेच", "कहाँ बेच", "कहाँ नीक", "कहाँ ज्यादा", "कहां नीक", "kahan bech", "kahan sabse", "where to sell",
          "where should i sell", "सबसे नीक", "सबसे अच्छी मंडी", "सबसे अच्छा भाव", "सबसे बढ़िया", "सबसे बढिया", "नीक भाव",
          "बढ़िया भाव", "बढ़िया मंडी", "नीक मंडी", "best price", "best rate", "mandi finder", "कौन से मंडी", "कौन जगह"]
SELL_K = ["bech", "बेच", "sell", "रुक", "ruk", "hold", "wait", "रोक", "अगोर", "kab", "कब", "कितने दिन", "bikri", "बिक्री", "store", "storage",
          "कोल्ड", "गोदाम", "भंडार", "रख", "rakh", "रखूँ", "रखूं", "लाभ", "फायदा", "profit", "munafa", "मुनाफा", "क्या करें", "kya karu", "क्या करूं", "क्या करूँ"]
PRICE_K = ["bhav", "भाव", "rate", "price", "दाम", "कीमत", "मूल्य", "दर", "dar", "mol", "मोल", "रेट", "क्या चल", "चल रहा", "चलत", "kitna", "कितना", "कितने का", "कितनी"]
OFFER_K = ["दे रहे", "दे रहा", "देत", "मांग", "माँग", "मांगत", "माँगत", "offer", "quote", "quoting", "बोल रहा", "बोलत", "ऑफर", "de rahe", "de raha",
           "offering", "लगा रहा", "लगावत", "trader", "व्यापारी", "ब्यापारी", "आढ़ती", "बनिया", "वियापारी"]
BELOW_K = ["below", "नीचे", "गिर", "कम हो", "घट", "gir", "niche", "drop", "fall", "सस्ता"]


def normalize(text):
    s = unicodedata.normalize("NFC", text or "").translate(DEV_DIGITS).lower()
    s = re.sub(r"(?<=\d),(?=\d{2,3}\b)", "", s)          # 5,450 -> 5450
    s = s.replace("₹", " ").replace("rs.", " ").replace("rs ", " ").replace("रु.", " ").replace("रुपये", " ").replace("रुपया", " ")
    return s


def tokens(s):
    return TOKEN_RE.findall(s)


def parse_numbers(toks):
    """Returns [(value, token_index_of_last_part)] handling digits and number words (चालिस, पचास सौ ...)."""
    out = []
    i = 0
    while i < len(toks):
        t = toks[i]
        val = None
        if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", t):
            val = float(t)
        elif t in NUM_WORDS:
            val = float(NUM_WORDS[t])
        elif t in HUNDRED:
            val = 100.0
            out.append((val, i)); i += 1
            continue
        if val is None:
            i += 1
            continue
        j = i
        if j + 1 < len(toks) and toks[j + 1] in HUNDRED:
            val *= 100; j += 1
        if j + 1 < len(toks) and toks[j + 1] in THOUSAND:
            val *= 1000; j += 1
        out.append((val, j))
        i = j + 1
    return out


def find_crop(text):
    """Dialect-aware crop match. Latin aliases need whole-word match (prefix for long ones);
    Devanagari aliases match as a token prefix to absorb endings like -वा, -क, -के."""
    toks = tokens(text)
    best = None
    for code, aliases in CROP_ALIASES.items():
        names = set(aliases) | {code}
        for pos, t in enumerate(toks):
            for a in names:
                a = a.lower()
                hit = False
                if re.match(r"[a-z]", a):
                    hit = t == a or (len(a) >= 4 and t.startswith(a) and len(t) <= len(a) + 3)
                else:
                    hit = t == a or (len(a) >= 3 and t.startswith(a) and len(t) <= len(a) + 3)
                if hit and (best is None or pos < best[1]):
                    best = (code, pos)
    return best[0] if best else None


def find_district(text):
    for d, names in DISTRICTS.items():
        for n in names:
            if re.match(r"[a-z]", n):
                if re.search(rf"\b{n}\b", text):
                    return d
            elif n in text:
                return d
    return None


def has_any(text, words):
    return any(w in text for w in words)


def extract(text):
    s = normalize(text)
    toks = tokens(s)
    nums = parse_numbers(toks)

    qty = None
    used = set()
    for val, idx in nums:
        nxt = toks[idx + 1] if idx + 1 < len(toks) else ""
        if nxt in QTY_UNITS or any(nxt.startswith(u) for u in ("क्विंटल", "कुंतल", "क्विन्टल")):
            qty = val; used.add(idx); break
        if nxt in TON_UNITS:
            qty = val * 10; used.add(idx); break
    bare = [(v, i) for v, i in nums if i not in used]
    offer = None
    for v, i in bare:
        if v >= 100:
            offer = v; used.add(i); break
    if qty is None:
        for v, i in bare:
            if i not in used and 0 < v < 100000 and not (v >= 300 and offer is None and False):
                if v < 1000:
                    qty = v; used.add(i); break

    intent = None
    if has_any(s, LANG_CMD) and len(toks) <= 3:
        intent = "language"
    elif has_any(s, ALERT_K) and offer:
        intent = "alert"
    elif has_any(s, ALERT_K):
        intent = "alert"
    elif has_any(s, MSP_K):
        intent = "msp"
    elif has_any(s, BEST_K):
        intent = "best_mandi"
    elif has_any(s, SELL_K):
        intent = "sell_advice"
    elif has_any(s, PRICE_K):
        intent = "price"

    lang_pick = None
    for code, words in LANG_WORDS.items():
        if any(re.search(rf"(?<![A-Za-z\u0900-\u097F]){re.escape(w)}", s) for w in words):
            lang_pick = code
    below = has_any(s, BELOW_K)
    trader_offer = has_any(s, OFFER_K)
    first = toks[0] if toks else ""
    return dict(text=s, tokens=toks, intent=intent, crop=find_crop(s), qty=qty, number=(nums[0][0] if nums else None),
                offer=offer, trader_offer=trader_offer, district=find_district(s), lang_pick=lang_pick, below=below,
                yes=(len(toks) <= 3 and any(t in YES for t in toks)), no=(len(toks) <= 3 and any(t in NO for t in toks)),
                greet=(len(toks) <= 3 and any(t in GREET for t in toks)), only_number=(len(toks) == 1 and bool(nums)))
