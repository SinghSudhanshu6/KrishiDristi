from django.contrib import admin
from .models import (Farmer, Mandi, MandiDistance, Crop, PriceRecord, Query, Alert, Notification,
                     ConversationState, ProcurementCentre, GroupPool)


@admin.register(Farmer)
class FarmerAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "district", "language", "registered_on")
    search_fields = ("name", "phone", "district")
    list_filter = ("district", "language")


@admin.register(Mandi)
class MandiAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "district", "market_fee_pct", "size_factor")
    search_fields = ("name", "district")


admin.site.register(MandiDistance)


@admin.register(Crop)
class CropAdmin(admin.ModelAdmin):
    list_display = ("name", "name_hi", "msp", "perishable", "storable_days", "storage_cost_per_qtl_month")
    search_fields = ("name", "name_hi", "aliases")


@admin.register(PriceRecord)
class PriceRecordAdmin(admin.ModelAdmin):
    list_display = ("date", "crop", "mandi", "min_price", "modal_price", "max_price", "arrivals_qtl", "is_outlier")
    list_filter = ("crop", "mandi", "is_outlier")
    date_hierarchy = "date"


@admin.register(Query)
class QueryAdmin(admin.ModelAdmin):
    list_display = ("created_at", "channel", "language", "intent", "crop", "quantity", "helpful")
    list_filter = ("channel", "language", "intent")
    search_fields = ("raw_text", "answer")


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("farmer", "crop", "direction", "target_price", "channel", "active", "triggered_at")
    list_filter = ("active", "channel", "crop")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("created_at", "farmer", "channel", "sent", "detail")


admin.site.register(ConversationState)


@admin.register(ProcurementCentre)
class ProcurementCentreAdmin(admin.ModelAdmin):
    list_display = ("name", "district", "supported_crops", "open_date", "close_date")


@admin.register(GroupPool)
class GroupPoolAdmin(admin.ModelAdmin):
    list_display = ("crop", "district", "target_mandi", "farmers_count", "total_quantity_qtl", "status")
