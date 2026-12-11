"""Checks active price alerts and messages the farmer (PDR F6). Run daily / hourly from cron, PythonAnywhere Tasks or Celery beat:
    python manage.py check_alerts"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from core import engine, i18n
from core.channels import whatsapp
from core.models import Alert


class Command(BaseCommand):
    help = "Fire price alerts that have crossed their target"

    def handle(self, *a, **o):
        fired = 0
        for al in Alert.objects.filter(active=True).select_related("farmer", "crop"):
            price = engine.local_price(al.crop, al.farmer.district)
            hit = price >= al.target_price if al.direction == "above" else price <= al.target_price
            if not hit:
                continue
            lang = al.farmer.language
            text = i18n.t("alert_fired", lang, crop=i18n.crop_name(al.crop.code, lang), price=i18n.inr(price),
                          mandi=i18n.mandi_name(engine.get_mandi_for_district(al.farmer.district), lang), target=i18n.inr(al.target_price))
            whatsapp.send_text(al.farmer, text)
            al.active, al.triggered_at = False, timezone.now()
            al.save()
            fired += 1
        self.stdout.write(self.style.SUCCESS(f"{fired} alert(s) fired"))
