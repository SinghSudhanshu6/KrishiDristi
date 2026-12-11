from django.urls import path

from . import views
from .channels import ivr as ivr_channel, whatsapp

urlpatterns = [
    path("", views.index, name="index"),
    path("advisor/", views.advisor_view, name="advisor"),
    path("mandi-finder/", views.mandi_finder_view, name="mandi_finder"),
    path("msp-schemes/", views.msp_schemes_view, name="msp_schemes"),
    path("simulator/", views.simulator_view, name="simulator"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("voice-hub/", views.voice_hub_view, name="voice_hub"),
    path("report/print/", views.report_print_view, name="report_print"),
    path("report/pdf/", views.report_pdf_view, name="report_pdf"),
    path("lang/<str:code>/", views.set_language, name="set_language"),

    path("api/prices/", views.api_prices, name="api_prices"),
    path("api/advise/", views.api_advise, name="api_advise"),
    path("api/chat/", views.api_chat, name="api_chat"),
    path("api/chat/language/", views.api_chat_language, name="api_chat_language"),
    path("api/feedback/", views.api_feedback, name="api_feedback"),
    path("api/ivr/", views.api_ivr, name="api_ivr"),
    path("api/missedcall/", views.api_missedcall, name="api_missedcall"),
    path("api/fair-price/", views.api_fair_price, name="api_fair_price"),
    path("api/pool/join/", views.api_pool_join, name="api_pool_join"),

    # channel webhooks (PDR section 7)
    path("webhooks/whatsapp/", whatsapp.webhook, name="wa_webhook"),
    path("webhooks/missedcall/", ivr_channel.missed_call, name="missedcall_webhook"),
    path("ivr/start/", ivr_channel.start, name="ivr_start"),
    path("ivr/menu/", ivr_channel.menu, name="ivr_menu"),
]
