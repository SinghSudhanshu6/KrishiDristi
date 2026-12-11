from django.core.management import call_command
from django.test import TestCase

from . import chat, nlp
from .models import Farmer


class AdvisoryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", "--no-demo-queries", verbosity=0)

    def test_nlp_dialects(self):
        r = nlp.extract("आलू बेचन आज या रुक जाई? चालिस कुंतल आलू बा।")
        self.assertEqual((r["crop"], r["qty"], r["intent"]), ("potato", 40, "sell_advice"))
        r = nlp.extract("सरसों 50 क्विंटल है। मंडी में 5,450 दे रहे हैं।")
        self.assertEqual((r["qty"], r["offer"]), (50, 5450))

    def test_language_choice_flow(self):
        f = Farmer.objects.create(phone="9000000001")
        self.assertEqual(chat.handle_query(f, "potato price")["intent"], "language_menu")
        out = chat.handle_query(f, "2")
        self.assertIn("Language: English", out["text"])
        self.assertIn("Potato", out["text"])      # the pending question is answered after choosing

    def test_pages(self):
        for u in ["/", "/advisor/", "/mandi-finder/", "/msp-schemes/", "/simulator/", "/dashboard/", "/voice-hub/", "/report/print/"]:
            self.assertEqual(self.client.get(u).status_code, 200, u)
