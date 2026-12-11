"""Dialect dictionary shown on /voice-hub/ (PDR section 10): crop local names come from the data sheet."""
from .master import CROPS

BASE = [
    dict(dialect="Awadhi", local_term="Aloo / Batata / Alu", standard_hindi="आलू", english="Potato",
         sample_phrase="आलू बेचन आज कि कछू दिन अउर रुकी जाई?", sample_phrase_en="Should I sell potatoes today or hold for a few more days?"),
    dict(dialect="Bhojpuri", local_term="Sarson / Sorisa", standard_hindi="सरसों", english="Mustard",
         sample_phrase="हमार पचास कुंतल सरसो बा, कहाँ नीक भाव मिली?", sample_phrase_en="I have 50 quintals of mustard, where will I get a good rate?"),
    dict(dialect="Awadhi", local_term="Bhav / Mol / Dar", standard_hindi="मंडी भाव / दर", english="Market Price",
         sample_phrase="लखनऊ मंडी म आज का भाव चलत ह?", sample_phrase_en="What is the prevailing rate in Lucknow mandi today?"),
    dict(dialect="Bhojpuri", local_term="Kuntal / Palla / Bori", standard_hindi="क्विंटल (100 kg)", english="Quintal (100 kg)",
         sample_phrase="चालिस कुंतल आलू टेम्पू से ले जाये के खर्चा का परि?", sample_phrase_en="What will be the transport cost for 40 quintals of potato by tempo?"),
    dict(dialect="Awadhi", local_term="Rukab / Thaharal", standard_hindi="रोकना / होल्ड करना", english="Hold / Wait",
         sample_phrase="अगर दस दिन रुकी जाई त फायदा होई कि घाटा?", sample_phrase_en="If I hold for 10 days, will I make profit or loss?"),
]
LOCAL = {  # local names from the data sheet, section 2.2
    "potato": "aloo, aaloo, alu", "onion": "pyaz, pyaaj, pyaj", "tomato": "tamatar, timatar", "wheat": "gehu, gehun, genhu",
    "paddy": "dhan, dhaan", "mustard": "sarson, sarso", "maize": "makka, makai", "arhar": "arhar, tur, rahar",
}
QUERY = {
    "potato": ("आलू 40 क्विंटल बा, आज बेचीं कि रुकीं?", "I have 40 quintals of potato, sell today or wait?"),
    "onion": ("पियाज 30 क्विंटल बा, कौन मंडी में बेचीं?", "30 quintals of onion, which mandi should I sell at?"),
    "tomato": ("टमाटर 20 क्विंटल बा, भाव का चलत बा?", "20 quintals of tomato, what is the rate?"),
    "wheat": ("गेहूं का सरकारी रेट कितना है?", "What is the government rate for wheat?"),
    "paddy": ("धान का MSP कितना चल रहा है?", "What is the current MSP of paddy?"),
    "mustard": ("सरसों 50 क्विंटल है, 5450 दे रहे हैं, क्या करें?", "50 quintals mustard, trader offers 5450, what to do?"),
    "maize": ("मकई 25 क्विंटल बा, कहाँ बेचीं?", "25 quintals of maize, where to sell?"),
    "arhar": ("रहर के भाव बताईं", "Tell me the price of arhar"),
}


def dictionary():
    out = list(BASE)
    for code, name, hi, *_ in CROPS:
        q = QUERY[code]
        out.append(dict(dialect="Hindi / Awadhi / Bhojpuri", local_term=LOCAL[code].title().replace(",", " /"), standard_hindi=hi,
                        english=name, sample_phrase=q[0], sample_phrase_en=q[1]))
    return out
