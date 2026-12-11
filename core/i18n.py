"""
Language layer for replies (PDR section 10).
Reply languages: hi = Hindi, en = English, aw = Awadhi, bh = Bhojpuri.
Website UI languages: en and hi (see core/ui_translate.py).

NOTE: Awadhi and Bhojpuri wording is written for clarity and should be reviewed
by native speakers before a field pilot; every string lives in MSG below.
"""
from datetime import date

LANGS = ("hi", "en", "aw", "bh")
LANG_NAMES = {"hi": "हिन्दी", "en": "English", "aw": "अवधी", "bh": "भोजपुरी"}
UI_LANGS = ("en", "hi")
FALLBACK = {"aw": "hi", "bh": "hi", "hi": "en", "en": "en"}
TTS_LOCALE = {"hi": "hi-IN", "en": "en-IN", "aw": "hi-IN", "bh": "hi-IN"}  # no browser voice for Awadhi/Bhojpuri

MONTHS_HI = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def inr(n, sign=False):
    """Indian digit grouping: 1234567 -> 12,34,567"""
    n = int(round(n))
    neg = n < 0
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-" if neg else ("+" if sign else "")) + "₹" + s


def fmt_date(d, lang="en"):
    if not isinstance(d, date):
        return str(d)
    return f"{d.day} {(MONTHS_HI if lang in ('hi','aw','bh') else MONTHS_EN)[d.month-1]} {d.year}"


MSG = {
    # ----- language menu / onboarding
    "lang_menu": {k: "🙏 राम-राम किसान भाई! / Welcome!\nअपनी भाषा चुनें / Choose your language:\n1️⃣ हिन्दी\n2️⃣ English\n3️⃣ अवधी\n4️⃣ भोजपुरी\n\n(1 से 4 तक नंबर भेजें / send a number 1-4)" for k in LANGS},
    "lang_set": {
        "hi": "✅ भाषा: हिन्दी। अब अपनी फसल का नाम और मात्रा बताइए।\nउदाहरण: \"आलू 40 क्विंटल, आज बेचूं या रुकूं?\"\n(भाषा बदलने के लिए 'भाषा' लिखें)",
        "en": "✅ Language: English. Now tell me your crop and quantity.\nExample: \"40 quintal potato, sell today or wait?\"\n(Send 'language' to change language)",
        "aw": "✅ भाषा: अवधी। अब आपन फसल क नाम अउर मात्रा बतावौ।\nउदाहरण: \"आलू 40 क्विंटल बा, आज बेचि दीं कि रुकी जाई?\"\n(भाषा बदलै खातिर 'भाषा' लिखौ)",
        "bh": "✅ भाषा: भोजपुरी। अब आपन फसल के नाम आ मात्रा बताईं।\nउदाहरण: \"आलू 40 क्विंटल बा, आज बेच दीं कि रुकीं?\"\n(भाषा बदले खातिर 'भाषा' लिखीं)",
    },
    "welcome_web": {
        "hi": "🙏 <strong>राम-राम किसान भाई!</strong> कृषि दृष्टि मंडी सलाहकार में आपका स्वागत है।",
        "en": "🙏 <strong>Namaste, farmer friend!</strong> Welcome to the KrishiDristi mandi advisor.",
        "aw": "🙏 <strong>राम-राम किसान भइया!</strong> कृषि दृष्टि मंडी सलाहकार म आपक स्वागत ह।",
        "bh": "🙏 <strong>राम-राम किसान भाई!</strong> कृषि दृष्टि मंडी सलाहकार में रउआ के स्वागत बा।",
    },
    "ask_qty": {
        "hi": "आपके पास कितने क्विंटल {crop} है? बस संख्या भेजिए, जैसे: 40",
        "en": "How many quintals of {crop} do you have? Just send the number, e.g. 40",
        "aw": "आपके लगे कितना क्विंटल {crop} बा? खाली संख्या भेजौ, जैसे: 40",
        "bh": "रउआ लगे केतना क्विंटल {crop} बा? खाली संख्या भेजीं, जइसे: 40",
    },
    "assume_qty": {
        "hi": "(मात्रा नहीं बताई, इसलिए {qty} क्विंटल मानकर गणना की है)",
        "en": "(Quantity not given, so I assumed {qty} quintal)",
        "aw": "(मात्रा नाहीं बताएन, एहिसे {qty} क्विंटल मानि कै हिसाब लगावा ह)",
        "bh": "(मात्रा ना बतवनीं, एहि से {qty} क्विंटल मान के हिसाब लगावल बा)",
    },
    "help": {
        "hi": "मैं आपकी मदद इन चीज़ों में कर सकता हूँ:\n• भाव: \"आलू का भाव\"\n• बेचें या रुकें: \"गेहूं 30 क्विंटल, बेचूं या रुकूं?\"\n• सबसे अच्छी मंडी: \"सरसों 50 क्विंटल कौन सी मंडी में बेचूं?\"\n• MSP: \"धान का MSP\"\n• अलर्ट: \"आलू 1500 पार करे तो बताना\"\n• व्यापारी का भाव जाँचें: \"गेहूं 2700 मांग रहा है\"\nफसलें: आलू, प्याज, टमाटर, गेहूं, धान, सरसों, मक्का, अरहर",
        "en": "I can help with:\n• Price: \"potato price\"\n• Sell or hold: \"30 quintal wheat, sell or wait?\"\n• Best mandi: \"50 quintal mustard, which mandi?\"\n• MSP: \"paddy MSP\"\n• Alert: \"tell me when potato crosses 1500\"\n• Check a trader's offer: \"trader offers 2700 for wheat\"\nCrops: potato, onion, tomato, wheat, paddy, mustard, maize, arhar",
        "aw": "हम आपक इन चीजन म मदद कै सकित ह:\n• भाव: \"आलू क भाव\"\n• बेचै कि रुकै: \"गेहूं 30 क्विंटल बा, बेचीं कि रुकी?\"\n• नीक मंडी: \"सरसों 50 क्विंटल कौन मंडी म बेचीं?\"\n• MSP: \"धान क MSP\"\n• अलर्ट: \"आलू 1500 पार करै त बतायौ\"\n• ब्यापारी क भाव जाँचौ: \"गेहूं 2700 मांगत ह\"\nफसल: आलू, पियाज, टमाटर, गेहूं, धान, सरसों, मकई, अरहर",
        "bh": "हम रउआ के इहे सब में मदद कर सकीले:\n• भाव: \"आलू के भाव\"\n• बेचीं कि रुकीं: \"गेहूं 30 क्विंटल बा, बेचीं कि रुकीं?\"\n• बढ़िया मंडी: \"सरसों 50 क्विंटल कौन मंडी में बेचीं?\"\n• MSP: \"धान के MSP\"\n• अलर्ट: \"आलू 1500 पार करे त बतावल\"\n• ब्यापारी के भाव जाँचीं: \"गेहूं 2700 मांगत बा\"\nफसल: आलू, पियाज, टमाटर, गेहूं, धान, सरसों, मकई, रहर",
    },
    "which_crop": {
        "hi": "कौन सी फसल? आलू, प्याज, टमाटर, गेहूं, धान, सरसों, मक्का या अरहर — नाम लिखकर भेजिए।",
        "en": "Which crop? Potato, onion, tomato, wheat, paddy, mustard, maize or arhar - please send the name.",
        "aw": "कौन फसल? आलू, पियाज, टमाटर, गेहूं, धान, सरसों, मकई या अरहर — नाम लिखि कै भेजौ।",
        "bh": "कौन फसल? आलू, पियाज, टमाटर, गेहूं, धान, सरसों, मकई भा रहर — नाम लिख के भेजीं।",
    },
    "no_data": {
        "hi": "इस फसल का भाव अभी उपलब्ध नहीं है। कृपया बाद में कोशिश करें।",
        "en": "Price data for this crop is not available right now. Please try again later.",
        "aw": "ई फसल क भाव अबहीं नाहीं मिलत ह। तनी देर बाद कोसिस करौ।",
        "bh": "एह फसल के भाव अभी नइखे मिलत। तनी देर बाद कोशिश करीं।",
    },
    # ----- advice reply pieces
    "title": {k: v for k, v in {
        "hi": "🌾 *कृषि दृष्टि मंडी सलाह*", "en": "🌾 *KrishiDristi Mandi Advice*",
        "aw": "🌾 *कृषि दृष्टि मंडी सलाह*", "bh": "🌾 *कृषि दृष्टि मंडी सलाह*"}.items()},
    "crop_line": {
        "hi": "फसल: *{crop}* ({qty} क्विंटल) — सही है? गलत हो तो दोबारा भेजें।",
        "en": "Crop: *{crop}* ({qty} quintal) - correct? If not, please send again.",
        "aw": "फसल: *{crop}* ({qty} क्विंटल) — ठीक ह? गलत होय त फिर से भेजौ।",
        "bh": "फसल: *{crop}* ({qty} क्विंटल) — ठीक बा? गलत होखे त फेर से भेजीं।",
    },
    "price_line": {
        "hi": "आज {mandi} में भाव: {price}/क्विंटल ({trend})",
        "en": "Today at {mandi}: {price}/quintal ({trend})",
        "aw": "आज {mandi} म भाव: {price}/क्विंटल ({trend})",
        "bh": "आज {mandi} में भाव: {price}/क्विंटल ({trend})",
    },
    "advice_line": {
        "hi": "📊 *सलाह: {decision}*\nकारण: {reason}", "en": "📊 *Advice: {decision}*\nReason: {reason}",
        "aw": "📊 *सलाह: {decision}*\nकारन: {reason}", "bh": "📊 *सलाह: {decision}*\nकारण: {reason}",
    },
    "best_line": {
        "hi": "🚚 *सबसे अच्छी मंडी:* {mandi} ({km} किमी)\nढुलाई और मंडी शुल्क काटकर {local} के मुकाबले करीब {gain} ज्यादा।",
        "en": "🚚 *Best mandi:* {mandi} ({km} km)\nAfter transport and fees, about {gain} more than selling at {local}.",
        "aw": "🚚 *सबसे नीक मंडी:* {mandi} ({km} किमी)\nढुलाई अउर मंडी शुल्क काटि कै {local} से करीब {gain} ज्यादा।",
        "bh": "🚚 *सबसे बढ़िया मंडी:* {mandi} ({km} किमी)\nढुलाई आ मंडी शुल्क काट के {local} से करीब {gain} जादा।",
    },
    "local_best": {
        "hi": "🚚 दूसरी मंडियों के मुकाबले {mandi} में ही बेचना सबसे फायदेमंद है — ढुलाई के बाद दूर की मंडी में फायदा नहीं।",
        "en": "🚚 Selling at {mandi} itself is best - no other mandi beats it after transport and fees.",
        "aw": "🚚 {mandi} म ही बेचब सबसे फायदा क ह — दूर की मंडी म ढुलाई के बाद फायदा नाहीं।",
        "bh": "🚚 {mandi} में ही बेचल सबसे फायदा के बा — दूर के मंडी में ढुलाई के बाद फायदा नइखे।",
    },
    "top3_head": {
        "hi": "🏆 *शुद्ध कमाई के हिसाब से टॉप मंडियाँ* ({qty} क्विंटल {crop}):",
        "en": "🏆 *Top mandis by net income* ({qty} quintal {crop}):",
        "aw": "🏆 *सुद्ध कमाई के हिसाब से टॉप मंडी* ({qty} क्विंटल {crop}):",
        "bh": "🏆 *सुद्ध कमाई के हिसाब से टॉप मंडी* ({qty} क्विंटल {crop}):",
    },
    "top3_row": {
        "hi": "{i}. {mandi} ({km} किमी): {net} कुल | {diff}", "en": "{i}. {mandi} ({km} km): {net} net | {diff}",
        "aw": "{i}. {mandi} ({km} किमी): {net} कुल | {diff}", "bh": "{i}. {mandi} ({km} किमी): {net} कुल | {diff}",
    },
    "vs_local": {
        "hi": "{local} से {diff}", "en": "{diff} vs {local}", "aw": "{local} से {diff}", "bh": "{local} से {diff}",
    },
    "msp_line_below": {
        "hi": "🏛️ MSP {msp}/क्विंटल है, बाज़ार भाव {price} — खरीद केंद्र पर बेचने से करीब {gap}/क्विंटल ज्यादा मिलेगा।",
        "en": "🏛️ MSP is {msp}/quintal, market price is {price} - selling at a procurement centre pays about {gap}/quintal more.",
        "aw": "🏛️ MSP {msp}/क्विंटल ह, बाजार भाव {price} — खरीद केंद्र पर बेचे से करीब {gap}/क्विंटल ज्यादा मिली।",
        "bh": "🏛️ MSP {msp}/क्विंटल बा, बाजार भाव {price} — खरीद केंद्र पर बेचे से करीब {gap}/क्विंटल जादा मिली।",
    },
    "msp_line_above": {
        "hi": "🏛️ MSP {msp}/क्विंटल है; बाज़ार भाव {price} उससे ऊपर है, इसलिए खुली मंडी ठीक है।",
        "en": "🏛️ MSP is {msp}/quintal; the market price {price} is above it, so the open mandi is fine.",
        "aw": "🏛️ MSP {msp}/क्विंटल ह; बाजार भाव {price} ओसे ऊपर ह, एहिसे खुली मंडी ठीक ह।",
        "bh": "🏛️ MSP {msp}/क्विंटल बा; बाजार भाव {price} ओकरा से ऊपर बा, एहि से खुला मंडी ठीक बा।",
    },
    "pay_dbt": {"hi": "सीधे DBT (48-72 घंटे में)", "en": "Direct DBT (within 48-72 hrs)",
                "aw": "सीधे DBT (48-72 घंटा म)", "bh": "सीधे DBT (48-72 घंटा में)"},
    "msp_none": {
        "hi": "ℹ️ {crop} पर कोई MSP घोषित नहीं है।", "en": "ℹ️ No MSP is notified for {crop}.",
        "aw": "ℹ️ {crop} पर कौनो MSP नाहीं ह।", "bh": "ℹ️ {crop} पर कवनो MSP नइखे।",
    },
    "centre_open": {
        "hi": "📍 नज़दीकी खुला खरीद केंद्र: {name}, {loc} ({km} किमी) — {open} से {close} तक। भुगतान: {pay}। फोन: {phone}",
        "en": "📍 Nearest open procurement centre: {name}, {loc} ({km} km) - {open} to {close}. Payment: {pay}. Phone: {phone}",
        "aw": "📍 नजदीक क खुला खरीद केंद्र: {name}, {loc} ({km} किमी) — {open} से {close} तक। भुगतान: {pay}। फोन: {phone}",
        "bh": "📍 नजदीक के खुलल खरीद केंद्र: {name}, {loc} ({km} किमी) — {open} से {close} तक। भुगतान: {pay}। फोन: {phone}",
    },
    "centre_upcoming": {
        "hi": "📍 अभी कोई खरीद केंद्र खुला नहीं है। अगला: {name}, {loc} ({km} किमी) — {open} से शुरू।",
        "en": "📍 No procurement centre is open right now. Next: {name}, {loc} ({km} km) - opens {open}.",
        "aw": "📍 अबहीं कौनो खरीद केंद्र खुला नाहीं ह। अगला: {name}, {loc} ({km} किमी) — {open} से शुरू।",
        "bh": "📍 अभी कवनो खरीद केंद्र खुलल नइखे। अगिला: {name}, {loc} ({km} किमी) — {open} से शुरू।",
    },
    "docs_line": {
        "hi": "📝 साथ ले जाएँ: आधार, खतौनी, बैंक पासबुक, और ई-खरीद पर स्लॉट बुकिंग।",
        "en": "📝 Carry: Aadhaar, khatauni (land record), bank passbook, and book a slot on the e-kharid portal.",
        "aw": "📝 साथ लै जायौ: आधार, खतौनी, बैंक पासबुक, अउर ई-खरीद पर स्लॉट बुकिंग।",
        "bh": "📝 साथे ले जाईं: आधार, खतौनी, बैंक पासबुक, आ ई-खरीद पर स्लॉट बुकिंग।",
    },
    "fair_low": {
        "hi": "⚠️ व्यापारी का भाव {offer} पिछले 30 दिन के उचित न्यूनतम {floor} से {diff} कम है — यह भाव मत मानिए। उचित दायरा: {lo} – {hi}।",
        "en": "⚠️ The trader's offer {offer} is {diff} below the 30-day fair floor {floor}. Do not accept it. Fair range: {lo} - {hi}.",
        "aw": "⚠️ ब्यापारी क भाव {offer} पिछले 30 दिन के उचित न्यूनतम {floor} से {diff} कम ह — ई भाव जिनि मानौ। उचित दायरा: {lo} – {hi}।",
        "bh": "⚠️ ब्यापारी के भाव {offer} पिछला 30 दिन के उचित न्यूनतम {floor} से {diff} कम बा — ई भाव मत मानीं। उचित दायरा: {lo} – {hi}।",
    },
    "fair_ok": {
        "hi": "✅ व्यापारी का भाव {offer} उचित दायरे ({lo} – {hi}) में है।",
        "en": "✅ The offer {offer} is within the fair range ({lo} - {hi}).",
        "aw": "✅ ब्यापारी क भाव {offer} उचित दायरे ({lo} – {hi}) म ह।",
        "bh": "✅ ब्यापारी के भाव {offer} उचित दायरा ({lo} – {hi}) में बा।",
    },
    "fair_high": {
        "hi": "✨ भाव {offer} सामान्य दायरे ({lo} – {hi}) से ऊपर है — बेच दीजिए!",
        "en": "✨ The offer {offer} is above the usual range ({lo} - {hi}) - a good deal, sell!",
        "aw": "✨ भाव {offer} सामान्य दायरे ({lo} – {hi}) से ऊपर ह — बेचि दौ!",
        "bh": "✨ भाव {offer} सामान्य दायरा ({lo} – {hi}) से ऊपर बा — बेच दीं!",
    },
    "price_detail": {
        "hi": "भाव दायरा आज: न्यूनतम {lo} – अधिकतम {hi}। पिछले 30 दिन का उचित दायरा: {flo} – {fhi}।",
        "en": "Today's range: min {lo} - max {hi}. 30-day fair range: {flo} - {fhi}.",
        "aw": "आज क दायरा: न्यूनतम {lo} – अधिकतम {hi}। पिछले 30 दिन क उचित दायरा: {flo} – {fhi}।",
        "bh": "आज के दायरा: न्यूनतम {lo} – अधिकतम {hi}। पिछला 30 दिन के उचित दायरा: {flo} – {fhi}।",
    },
    "alert_offer": {
        "hi": "क्या {crop} {target} पार करे तो अलर्ट चाहिए? 'हाँ' लिखकर भेजें।",
        "en": "Want an alert when {crop} crosses {target}? Reply YES.",
        "aw": "{crop} {target} पार करै त अलर्ट चाही? 'हाँ' लिखि कै भेजौ।",
        "bh": "{crop} {target} पार करे त अलर्ट चाहीं? 'हाँ' लिख के भेजीं।",
    },
    "alert_set": {
        "hi": "✅ अलर्ट लग गया: {crop} का भाव {target} {dir} होते ही आपको बता दिया जाएगा।",
        "en": "✅ Alert set: you will be told when {crop} goes {dir} {target}.",
        "aw": "✅ अलर्ट लगि गा: {crop} क भाव {target} {dir} होतै आपका बताय दीन जाई।",
        "bh": "✅ अलर्ट लग गइल: {crop} के भाव {target} {dir} होते रउआ के बता दिहल जाई।",
    },
    "dir_above": {"hi": "से ऊपर", "en": "above", "aw": "से ऊपर", "bh": "से ऊपर"},
    "dir_below": {"hi": "से नीचे", "en": "below", "aw": "से नीचे", "bh": "से नीचे"},
    "alert_need_price": {
        "hi": "कितने रुपये/क्विंटल पर अलर्ट चाहिए? जैसे: \"{crop} 1500 पार करे तो बताना\"",
        "en": "At what price (Rs/quintal) should I alert you? e.g. \"tell me when {crop} crosses 1500\"",
        "aw": "केतना रुपया/क्विंटल पर अलर्ट चाही? जैसे: \"{crop} 1500 पार करै त बतायौ\"",
        "bh": "केतना रुपया/क्विंटल पर अलर्ट चाहीं? जइसे: \"{crop} 1500 पार करे त बतावल\"",
    },
    "alert_fired": {
        "hi": "🔔 अलर्ट: {crop} का भाव {price}/क्विंटल हो गया है ({mandi}), आपका लक्ष्य {target} था।",
        "en": "🔔 Alert: {crop} is now {price}/quintal at {mandi} - your target was {target}.",
        "aw": "🔔 अलर्ट: {crop} क भाव {price}/क्विंटल होइ गा ({mandi}), आपक लक्ष्य {target} रहा।",
        "bh": "🔔 अलर्ट: {crop} के भाव {price}/क्विंटल हो गइल ({mandi}), रउआ के लक्ष्य {target} रहे।",
    },
    "source": {
        "hi": "स्रोत: Agmarknet-फॉर्मेट डेटा (सिम्युलेटेड), तारीख {date}। यह सलाह है, कमाई की गारंटी नहीं।",
        "en": "Source: Agmarknet-format data (simulated), data date {date}. This is guidance, not a guarantee.",
        "aw": "स्रोत: Agmarknet-फॉर्मेट डेटा (सिम्युलेटेड), तारीख {date}। ई सलाह ह, कमाई क गारंटी नाहीं।",
        "bh": "स्रोत: Agmarknet-फॉर्मेट डेटा (सिम्युलेटेड), तारीख {date}। ई सलाह बा, कमाई के गारंटी नइखे।",
    },
    "rain_warn": {
        "hi": "🌧️ पिछले 7 दिन में करीब {mm} मिमी बारिश — उपज खराब होने का जोखिम ज्यादा है।",
        "en": "🌧️ About {mm} mm rain in the last 7 days - higher spoilage risk.",
        "aw": "🌧️ पिछले 7 दिन म करीब {mm} मिमी बारिश — उपज खराब होय क जोखिम ज्यादा ह।",
        "bh": "🌧️ पिछला 7 दिन में करीब {mm} मिमी बारिश — उपज खराब होखे के जोखिम जादा बा।",
    },
    "voice_unsupported": {
        "hi": "वॉइस नोट अभी समझ नहीं आया। कृपया टाइप करके भेजें, जैसे: \"आलू 40 क्विंटल\"।",
        "en": "I could not read the voice note. Please type your message, e.g. \"potato 40 quintal\".",
        "aw": "वॉइस नोट समझ नाहीं आवा। कृपा कै के लिखि कै भेजौ, जैसे: \"आलू 40 क्विंटल\"।",
        "bh": "वॉइस नोट समझ ना आइल। कृपा क के लिख के भेजीं, जइसे: \"आलू 40 क्विंटल\"।",
    },
    "district_set": {
        "hi": "📍 आपका जिला {district} रखा गया।", "en": "📍 Your district is set to {district}.",
        "aw": "📍 आपक जिला {district} रखा गा।", "bh": "📍 रउआ के जिला {district} रखल गइल।",
    },
    # ----- trend words
    "trend_rising": {"hi": "बढ़ रहा है, 10 दिन में {pct}", "en": "rising, {pct} in 10 days",
                     "aw": "चढ़त ह, 10 दिन म {pct}", "bh": "चढ़त बा, 10 दिन में {pct}"},
    "trend_falling": {"hi": "गिर रहा है, 10 दिन में {pct}", "en": "falling, {pct} in 10 days",
                      "aw": "गिरत ह, 10 दिन म {pct}", "bh": "गिरत बा, 10 दिन में {pct}"},
    "trend_stable": {"hi": "स्थिर, 10 दिन में {pct}", "en": "stable, {pct} in 10 days",
                     "aw": "थिर ह, 10 दिन म {pct}", "bh": "थिर बा, 10 दिन में {pct}"},
    # ----- decisions
    "d_SELL_NOW": {"hi": "अभी बेचें", "en": "SELL NOW", "aw": "अबहीं बेचि दौ", "bh": "अभिए बेच दीं"},
    "d_HOLD": {"hi": "{n} दिन रुकें", "en": "HOLD for about {n} days", "aw": "{n} दिन रुकि जाओ", "bh": "{n} दिन रुकीं"},
    "d_WAIT": {"hi": "लक्ष्य भाव का इंतज़ार करें", "en": "WAIT for your target price",
               "aw": "लक्ष्य भाव तक अगोरौ", "bh": "लक्ष्य भाव तक अगोरीं"},
    "d_SELL_MSP": {"hi": "MSP केंद्र पर बेचें", "en": "SELL AT MSP CENTRE", "aw": "MSP केंद्र पर बेचौ", "bh": "MSP केंद्र पर बेचीं"},
    # ----- reasons
    "r_perishable": {
        "hi": "{crop} जल्दी खराब होता है, इसलिए रुकना जोखिम भरा है। अभी सबसे अच्छी मंडी में बेचें।",
        "en": "{crop} spoils quickly, so waiting is risky. Sell now at the best mandi.",
        "aw": "{crop} जल्दी सड़ि जात ह, एहिसे रुकब ठीक नाहीं। अबहीं नीक मंडी म बेचौ।",
        "bh": "{crop} जल्दी खराब हो जाला, एहि से रुकल ठीक नइखे। अभिए बढ़िया मंडी में बेचीं।",
    },
    "r_rain": {
        "hi": "भारी बारिश (7 दिन में लगभग {mm} मिमी) से उपज खराब होने का जोखिम बढ़ गया है। अभी बेचें।",
        "en": "Heavy rain (about {mm} mm in 7 days) raises spoilage risk. Sell now.",
        "aw": "भारी बारिश (7 दिन म करीब {mm} मिमी) से उपज खराब होय क जोखिम बढ़ि गा ह। अबहीं बेचौ।",
        "bh": "भारी बारिश (7 दिन में करीब {mm} मिमी) से उपज खराब होखे के जोखिम बढ़ गइल बा। अभिए बेचीं।",
    },
    "r_msp": {
        "hi": "बाज़ार भाव {price} MSP {msp} से कम है। खरीद केंद्र ({centre}, {km} किमी) पर बेचने से करीब {gap}/क्विंटल ज्यादा मिलेगा।",
        "en": "Market price {price} is below MSP {msp}. Selling at the procurement centre ({centre}, {km} km) pays about {gap}/quintal more.",
        "aw": "बाजार भाव {price} MSP {msp} से कम ह। खरीद केंद्र ({centre}, {km} किमी) पर बेचे से करीब {gap}/क्विंटल ज्यादा मिली।",
        "bh": "बाजार भाव {price} MSP {msp} से कम बा। खरीद केंद्र ({centre}, {km} किमी) पर बेचे से करीब {gap}/क्विंटल जादा मिली।",
    },
    "r_hold": {
        "hi": "साल के इस समय अगले {n} दिन में भाव आमतौर पर करीब {sg}% चढ़ता है। भंडारण खर्च के बाद अनुमानित फायदा {net} है और रुझान गिरता नहीं है।",
        "en": "At this time of year prices usually rise about {sg}% over the next {n} days. After storage cost the expected gain is {net}, and the trend is not falling.",
        "aw": "साल के एह टाइम अगले {n} दिन म भाव अक्सर करीब {sg}% चढ़त ह। भंडारन खर्चा के बाद अंदाजन फायदा {net} ह अउर रुख गिरत नाहीं ह।",
        "bh": "साल के एह घड़ी अगिला {n} दिन में भाव अक्सर करीब {sg}% चढ़ेला। भंडारण खर्चा के बाद अंदाजन फायदा {net} बा आ रुख गिरत नइखे।",
    },
    "r_wait": {
        "hi": "भाव का रुझान {trend} है, पर भंडारण के बाद अनुमानित फायदा कम है ({net})। {target} पहुँचने का इंतज़ार करें — हम अलर्ट भेज देंगे।",
        "en": "The trend is {trend}, but the expected gain after storage is small ({net}). Wait for {target} and we will alert you.",
        "aw": "भाव क रुख {trend} ह, मुला भंडारन के बाद फायदा कम ह ({net})। {target} पहुँचै तक अगोरौ — हम अलर्ट भेजब।",
        "bh": "भाव के रुख {trend} बा, बाकिर भंडारण के बाद फायदा कम बा ({net})। {target} पहुँचे तक अगोरीं — हम अलर्ट भेजब।",
    },
    "r_default": {
        "hi": "भंडारण खर्च और खराबी अनुमानित भाव-वृद्धि से ज्यादा बैठते हैं (शुद्ध {net})। अभी सबसे अच्छी मंडी में बेचें।",
        "en": "Storage cost and spoilage outweigh the expected price rise (net {net}). Sell now at the best mandi.",
        "aw": "भंडारन खर्चा अउर खराबी भाव बढ़ै से ज्यादा बइठत ह (सुद्ध {net})। अबहीं नीक मंडी म बेचौ।",
        "bh": "भंडारण खर्चा आ खराबी भाव बढ़े से जादा बइठेला (सुद्ध {net})। अभिए बढ़िया मंडी में बेचीं।",
    },
    # ----- trend label for the website (en/hi only needed)
    "t_label_rising": {"hi": "बढ़ता", "en": "rising", "aw": "चढ़त", "bh": "चढ़त"},
    "t_label_falling": {"hi": "गिरता", "en": "falling", "aw": "गिरत", "bh": "गिरत"},
    "t_label_stable": {"hi": "स्थिर", "en": "stable", "aw": "थिर", "bh": "थिर"},
    # ----- IVR prompts (spoken, no markdown)
    "ivr_welcome": {
        "hi": "नमस्ते किसान भाई! कृषि दृष्टि में आपका स्वागत है। भाव के लिए 1 दबाएं। सबसे अच्छी मंडी के लिए 2। एमएसपी के लिए 3। अलर्ट के लिए 4। भाषा बदलने के लिए स्टार दबाएं।",
        "en": "Hello farmer friend! Welcome to KrishiDristi. Press 1 for prices, 2 for best mandi, 3 for MSP, 4 for price alert. Press star to change language.",
        "aw": "नमस्ते किसान भइया! कृषि दृष्टि म आपक स्वागत ह। भाव खातिर 1 दबावौ। नीक मंडी खातिर 2। एमएसपी खातिर 3। अलर्ट खातिर 4। भाषा बदलै खातिर स्टार दबावौ।",
        "bh": "नमस्ते किसान भाई! कृषि दृष्टि में रउआ के स्वागत बा। भाव खातिर 1 दबाईं। बढ़िया मंडी खातिर 2। एमएसपी खातिर 3। अलर्ट खातिर 4। भाषा बदले खातिर स्टार दबाईं।",
    },
    "ivr_lang_menu": {k: "भाषा चुनें। हिन्दी के लिए 1। English के लिए 2। अवधी के लिए 3। भोजपुरी के लिए 4।" for k in LANGS},
    "ivr_crop_menu": {
        "hi": "फसल चुनें। आलू 1। प्याज 2। टमाटर 3। गेहूं 4। धान 5। सरसों 6। मक्का 7। अरहर 8।",
        "en": "Choose your crop. Potato 1. Onion 2. Tomato 3. Wheat 4. Paddy 5. Mustard 6. Maize 7. Arhar 8.",
        "aw": "फसल चुनौ। आलू 1। पियाज 2। टमाटर 3। गेहूं 4। धान 5। सरसों 6। मकई 7। अरहर 8।",
        "bh": "फसल चुनीं। आलू 1। पियाज 2। टमाटर 3। गेहूं 4। धान 5। सरसों 6। मकई 7। रहर 8।",
    },
    "ivr_price": {
        "hi": "{mandi} में आज {crop} का भाव {price} प्रति क्विंटल है। {trend}। दोबारा सुनने के लिए 9, मुख्य मेनू के लिए कोई भी मेनू नंबर दबाएं, कॉल खत्म करने के लिए 0।",
        "en": "Today at {mandi}, {crop} is {price} per quintal. {trend}. Press 9 to repeat, a menu number for another service, or 0 to end.",
        "aw": "{mandi} म आज {crop} क भाव {price} प्रति क्विंटल ह। {trend}। फिर सुनै खातिर 9, मुख्य मेनू खातिर कौनो मेनू नंबर, कॉल खतम करै खातिर 0।",
        "bh": "{mandi} में आज {crop} के भाव {price} प्रति क्विंटल बा। {trend}। फेर सुने खातिर 9, मुख्य मेनू खातिर कवनो मेनू नंबर, कॉल खतम करे खातिर 0।",
    },
    "ivr_best": {
        "hi": "आपके {qty} क्विंटल {crop} के लिए {mandi} सबसे अच्छी है, {km} किलोमीटर दूर। {local} के मुकाबले ढुलाई काटकर करीब {gain} ज्यादा मिलेगा। दोबारा सुनने के लिए 9।",
        "en": "For your {qty} quintal of {crop}, {mandi} is best, {km} kilometres away. After transport you earn about {gain} more than at {local}. Press 9 to repeat.",
        "aw": "आपके {qty} क्विंटल {crop} खातिर {mandi} सबसे नीक ह, {km} किलोमीटर दूर। {local} से ढुलाई काटि कै करीब {gain} ज्यादा मिली। फिर सुनै खातिर 9।",
        "bh": "रउआ के {qty} क्विंटल {crop} खातिर {mandi} सबसे बढ़िया बा, {km} किलोमीटर दूर। {local} से ढुलाई काट के करीब {gain} जादा मिली। फेर सुने खातिर 9।",
    },
    "ivr_best_local": {
        "hi": "आपके {qty} क्विंटल {crop} के लिए {mandi} में ही बेचना सबसे फायदेमंद है। दोबारा सुनने के लिए 9।",
        "en": "For your {qty} quintal of {crop}, selling at {mandi} itself is best. Press 9 to repeat.",
        "aw": "आपके {qty} क्विंटल {crop} खातिर {mandi} म ही बेचब सबसे फायदा क ह। फिर सुनै खातिर 9।",
        "bh": "रउआ के {qty} क्विंटल {crop} खातिर {mandi} में ही बेचल सबसे फायदा के बा। फेर सुने खातिर 9।",
    },
    "ivr_msp_yes": {
        "hi": "{crop} का एमएसपी {msp} रुपये प्रति क्विंटल है, बाज़ार भाव {price}। {centre}",
        "en": "MSP for {crop} is {msp} rupees per quintal, market price is {price}. {centre}",
        "aw": "{crop} क एमएसपी {msp} रुपया प्रति क्विंटल ह, बाजार भाव {price}। {centre}",
        "bh": "{crop} के एमएसपी {msp} रुपया प्रति क्विंटल बा, बाजार भाव {price}। {centre}",
    },
    "ivr_msp_none": {
        "hi": "{crop} पर कोई एमएसपी घोषित नहीं है। बाज़ार भाव {price} प्रति क्विंटल है।",
        "en": "No MSP is notified for {crop}. Market price is {price} per quintal.",
        "aw": "{crop} पर कौनो एमएसपी नाहीं ह। बाजार भाव {price} प्रति क्विंटल ह।",
        "bh": "{crop} पर कवनो एमएसपी नइखे। बाजार भाव {price} प्रति क्विंटल बा।",
    },
    "ivr_centre_open": {
        "hi": "नज़दीकी खुला खरीद केंद्र {name}, {loc}, {km} किलोमीटर दूर।",
        "en": "Nearest open procurement centre is {name}, {loc}, {km} kilometres away.",
        "aw": "नजदीक क खुला खरीद केंद्र {name}, {loc}, {km} किलोमीटर दूर ह।",
        "bh": "नजदीक के खुलल खरीद केंद्र {name}, {loc}, {km} किलोमीटर दूर बा।",
    },
    "ivr_centre_none": {
        "hi": "अभी कोई खरीद केंद्र खुला नहीं है।", "en": "No procurement centre is open right now.",
        "aw": "अबहीं कौनो खरीद केंद्र खुला नाहीं ह।", "bh": "अभी कवनो खरीद केंद्र खुलल नइखे।",
    },
    "ivr_alert_menu": {
        "hi": "आज {crop} का भाव {price} है। अलर्ट कब चाहिए? {a} रुपये पार होने पर 1 दबाएं। {b} रुपये पर 2। {c} रुपये पर 3।",
        "en": "{crop} is {price} today. When should I alert you? Press 1 for above {a} rupees, 2 for {b}, 3 for {c}.",
        "aw": "आज {crop} क भाव {price} ह। अलर्ट कब चाही? {a} रुपया पार होय पर 1 दबावौ। {b} रुपया पर 2। {c} रुपया पर 3।",
        "bh": "आज {crop} के भाव {price} बा। अलर्ट कब चाहीं? {a} रुपया पार होखे पर 1 दबाईं। {b} रुपया पर 2। {c} रुपया पर 3।",
    },
    "ivr_alert_set": {
        "hi": "आपका अलर्ट लग गया है। {crop} {target} रुपये पार करते ही आपको बताया जाएगा। धन्यवाद।",
        "en": "Your alert is set. You will be told when {crop} crosses {target} rupees. Thank you.",
        "aw": "आपक अलर्ट लगि गा ह। {crop} {target} रुपया पार करतै आपका बतावा जाई। धन्यवाद।",
        "bh": "रउआ के अलर्ट लग गइल बा। {crop} {target} रुपया पार करते रउआ के बतावल जाई। धन्यवाद।",
    },
    "ivr_bye": {
        "hi": "कृषि दृष्टि से जुड़ने के लिए धन्यवाद। आपका दिन शुभ हो।", "en": "Thank you for calling KrishiDristi. Have a good day.",
        "aw": "कृषि दृष्टि से जुड़े खातिर धन्यवाद। आपक दिन सुभ होय।", "bh": "कृषि दृष्टि से जुड़े खातिर धन्यवाद। रउआ के दिन शुभ होखे।",
    },
    "ivr_invalid": {
        "hi": "यह विकल्प सही नहीं है। मेनू दोबारा सुनने के लिए 9 दबाएं।", "en": "That option is not valid. Press 9 to hear the menu again.",
        "aw": "ई विकल्प ठीक नाहीं ह। मेनू फिर सुनै खातिर 9 दबावौ।", "bh": "ई विकल्प ठीक नइखे। मेनू फेर सुने खातिर 9 दबाईं।",
    },
    "ivr_title_menu": {"hi": "मुख्य मेनू", "en": "Main menu", "aw": "मुख्य मेनू", "bh": "मुख्य मेनू"},
    "ivr_title_crop": {"hi": "फसल चुनें", "en": "Choose crop", "aw": "फसल चुनौ", "bh": "फसल चुनीं"},
    "ivr_title_lang": {"hi": "भाषा चुनें", "en": "Choose language", "aw": "भाषा चुनौ", "bh": "भाषा चुनीं"},
    "ivr_title_end": {"hi": "कॉल समाप्त", "en": "Call ended", "aw": "कॉल खतम", "bh": "कॉल खतम"},
}


def pick(key, lang):
    d = MSG[key]
    while lang not in d:
        lang = FALLBACK.get(lang, "en")
    return d[lang]


def t(key, lang="hi", **kw):
    s = pick(key, lang)
    return s.format(**kw) if kw else s


def crop_name(code, lang="en"):
    from .master import CROP_NAMES
    return CROP_NAMES[code]["en" if lang == "en" else lang]


MANDI_HI = {"Lucknow": "लखनऊ", "Kanpur": "कानपुर", "Varanasi": "वाराणसी", "Prayagraj": "प्रयागराज", "Ayodhya": "अयोध्या",
            "Barabanki": "बाराबंकी", "Hardoi": "हरदोई", "Sitapur": "सीतापुर", "Unnao": "उन्नाव", "Raebareli": "रायबरेली"}


def mandi_name(m, lang="en"):
    if lang == "en":
        return m.name
    return f"{MANDI_HI.get(m.district, m.district)} मंडी"


def district_name(d, lang="en"):
    return d if lang == "en" else MANDI_HI.get(d, d)


def pct(v):
    return f"{v:+.1f}%"


def trend_summary(tr, lang="en"):
    return t("trend_" + tr["label"], lang, pct=pct(tr["change_pct"]))


def decision_label(code, lang="en", n=10):
    return t("d_" + code, lang, n=n)


def reason_text(adv, lang="en"):
    k = adv["reason_key"]
    crop = crop_name(adv["crop"].code, lang)
    msp = adv["msp"]
    centre = msp["nearest_open"]
    return t("r_" + k, lang, crop=crop, mm=int(adv["rain"]["rain_7d_mm"]), price=inr(adv["price"]),
             msp=inr(msp["msp"] or 0), gap=inr(msp["gap"] if msp["msp"] else 0),
             centre=centre["obj"].name if centre else "-", km=centre["distance_km"] if centre else 0,
             n=adv["hold_days"], sg=adv["seasonal_gain_pct"], net=inr(adv["net_hold_gain"]),
             trend=t("t_label_" + adv["trend"]["label"], lang), target=inr(adv["target_alert"]))
