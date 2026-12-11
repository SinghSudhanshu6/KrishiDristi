"""
KrishiDristi - database models (PDR section 9, extended with the fields in the data sheet).
"""
from django.db import models

LANG_CHOICES = [
    ("hi", "Hindi (हिन्दी)"),
    ("en", "English"),
    ("aw", "Awadhi (अवधी)"),
    ("bh", "Bhojpuri (भोजपुरी)"),
]


class Farmer(models.Model):
    phone = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=120, blank=True, default="")
    language = models.CharField(max_length=4, choices=LANG_CHOICES, default="hi")
    language_chosen = models.BooleanField(default=False, help_text="True once the farmer has picked a language")
    district = models.CharField(max_length=80, default="Lucknow")
    crops = models.CharField(max_length=200, blank=True, default="", help_text="Comma-separated crop codes")
    registered_on = models.DateTimeField(auto_now_add=True)
    consent = models.BooleanField(default=True, help_text="Consent captured on first use (PDR section 12)")

    def __str__(self):
        return f"{self.name or 'Farmer'} ({self.phone}) - {self.district}"


class Mandi(models.Model):
    code = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=150)
    district = models.CharField(max_length=80)
    lat = models.FloatField()
    lng = models.FloatField()
    size_factor = models.FloatField(default=1.0)
    market_fee_pct = models.FloatField(default=2.0)
    contact = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.name} ({self.district})"


class MandiDistance(models.Model):
    origin = models.ForeignKey(Mandi, on_delete=models.CASCADE, related_name="distances_from")
    destination = models.ForeignKey(Mandi, on_delete=models.CASCADE, related_name="distances_to")
    km = models.FloatField()

    class Meta:
        unique_together = ("origin", "destination")

    def __str__(self):
        return f"{self.origin.code}->{self.destination.code}: {self.km} km"


class Crop(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    name_hi = models.CharField(max_length=100)
    emoji = models.CharField(max_length=8, blank=True)
    category = models.CharField(max_length=50, blank=True)
    aliases = models.TextField(blank=True, help_text="Comma-separated dialect names (Awadhi / Bhojpuri / Hindi)")
    perishable = models.BooleanField(default=False)
    storable_days = models.IntegerField(default=180)
    storage_cost_per_qtl_month = models.FloatField(default=0)
    spoilage_pct_month = models.FloatField(default=0)
    msp = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.name} / {self.name_hi}"


class PriceRecord(models.Model):
    """One mandi x crop x trading day. Column names follow the data sheet / Agmarknet."""
    mandi = models.ForeignKey(Mandi, on_delete=models.CASCADE, related_name="price_records")
    crop = models.ForeignKey(Crop, on_delete=models.CASCADE, related_name="price_records")
    date = models.DateField(db_index=True)
    min_price = models.FloatField()
    modal_price = models.FloatField()
    max_price = models.FloatField()
    arrivals_qtl = models.FloatField(default=0)
    rain_7d_mm = models.FloatField(default=0)
    temp_max_c = models.FloatField(null=True, blank=True)
    festival_window = models.BooleanField(default=False)
    msp_rs_qtl = models.FloatField(null=True, blank=True)
    is_outlier = models.BooleanField(default=False, help_text="Flagged by the data-cleaning step; ignored by the engine")
    source = models.CharField(max_length=30, default="synthetic")

    class Meta:
        unique_together = ("mandi", "crop", "date")
        indexes = [models.Index(fields=["crop", "date"]), models.Index(fields=["crop", "is_outlier", "date"])]
        ordering = ["-date"]

    def __str__(self):
        return f"{self.crop.name} @ {self.mandi.name} ({self.date}): Rs {self.modal_price:g}"


class Query(models.Model):
    farmer = models.ForeignKey(Farmer, on_delete=models.SET_NULL, null=True, blank=True)
    channel = models.CharField(max_length=30, default="whatsapp",
                               choices=[("whatsapp", "WhatsApp"), ("ivr", "IVR / Missed Call"), ("web", "Web Simulator")])
    language = models.CharField(max_length=4, choices=LANG_CHOICES, default="hi")
    district = models.CharField(max_length=80, blank=True)
    raw_text = models.TextField()
    intent = models.CharField(max_length=60, default="sell_advice")
    crop = models.CharField(max_length=80, blank=True)
    quantity = models.FloatField(default=0)
    answer = models.TextField(blank=True)
    helpful = models.BooleanField(null=True, blank=True, help_text="Farmer feedback: was this helpful?")
    est_gain = models.FloatField(default=0, help_text="Estimated extra income (Rs) if advice followed")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "queries"

    def __str__(self):
        return f"[{self.channel}] {self.intent} {self.crop} - {self.created_at:%Y-%m-%d %H:%M}"


class Alert(models.Model):
    farmer = models.ForeignKey(Farmer, on_delete=models.CASCADE, related_name="alerts")
    crop = models.ForeignKey(Crop, on_delete=models.CASCADE)
    target_price = models.FloatField()
    direction = models.CharField(max_length=10, default="above", choices=[("above", "Above"), ("below", "Below")])
    channel = models.CharField(max_length=30, default="whatsapp")
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    triggered_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.farmer.phone}: {self.crop.name} {self.direction} Rs {self.target_price:g}"


class Notification(models.Model):
    """Outbox: alert / reminder messages. Sent through WhatsApp Cloud API when configured."""
    farmer = models.ForeignKey(Farmer, on_delete=models.CASCADE, related_name="notifications")
    channel = models.CharField(max_length=30, default="whatsapp")
    text = models.TextField()
    sent = models.BooleanField(default=False)
    detail = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class ConversationState(models.Model):
    """Remembers what we asked last (e.g. 'which language?', 'how many quintals?') per phone."""
    farmer = models.OneToOneField(Farmer, on_delete=models.CASCADE, related_name="state")
    awaiting = models.CharField(max_length=30, blank=True)  # language | quantity | alert_confirm
    context = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class ProcurementCentre(models.Model):
    name = models.CharField(max_length=150)
    district = models.CharField(max_length=80)
    location = models.CharField(max_length=150, blank=True)
    supported_crops = models.CharField(max_length=200, help_text="Comma-separated crop codes")
    scheme = models.CharField(max_length=150, default="PM-AASHA / State MSP Procurement")
    open_date = models.DateField()
    close_date = models.DateField()
    payment_mode = models.CharField(max_length=100, default="Direct DBT (within 48-72 hrs)")
    contact = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return f"{self.name} - {self.district}"


class GroupPool(models.Model):
    crop = models.ForeignKey(Crop, on_delete=models.CASCADE)
    district = models.CharField(max_length=80)
    target_mandi = models.ForeignKey(Mandi, on_delete=models.CASCADE)
    vehicle_type = models.CharField(max_length=80, default="Tata 1109 LPT")
    farmers_count = models.IntegerField(default=0)
    total_quantity_qtl = models.FloatField(default=0)
    status = models.CharField(max_length=20, default="open",
                              choices=[("open", "Open for Pooling"), ("ready", "Ready for Dispatch"), ("completed", "Completed")])
    created_at = models.DateTimeField(auto_now_add=True)
    members = models.ManyToManyField(Farmer, blank=True, related_name="pools")

    def __str__(self):
        return f"{self.crop.name} pool ({self.district}): {self.total_quantity_qtl:g} qtl"
