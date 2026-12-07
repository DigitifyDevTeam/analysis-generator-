from django.contrib import admin

from .models import Analysis


@admin.register(Analysis)
class AnalysisAdmin(admin.ModelAdmin):
    list_display = (
        "product_name",
        "analysis_type",
        "lot_number",
        "analysis_date",
        "created_at",
    )
    list_filter = ("analysis_type",)
    search_fields = ("product_name", "lot_number", "public_id")
    readonly_fields = ("public_id", "qr_url", "created_at", "updated_at")
