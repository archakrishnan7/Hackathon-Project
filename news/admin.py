from django.contrib import admin
from .models import Report, Evidence, UploadedMedia, StatusHistory, ClaimRequest, ClaimMedia, Alert, DamLicenseRecord, PublishingRestriction


class EvidenceInline(admin.TabularInline):
    model = Evidence
    extra = 0


class MediaInline(admin.TabularInline):
    model = UploadedMedia
    extra = 0


class HistoryInline(admin.TabularInline):
    model = StatusHistory
    extra = 0


class ClaimMediaInline(admin.TabularInline):
    model = ClaimMedia
    extra = 0


class ClaimHistoryInline(admin.TabularInline):
    model = StatusHistory
    fk_name = "claim_request"
    extra = 0


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("headline", "category", "status", "submitter", "created_at")
    list_filter = ("status", "category")
    search_fields = ("headline", "description", "location")
    inlines = [EvidenceInline, MediaInline, HistoryInline]


@admin.register(ClaimRequest)
class ClaimRequestAdmin(admin.ModelAdmin):
    list_display = ("__str__", "status", "submitter", "created_at", "updated_at")
    list_filter = ("status",)
    search_fields = ("claim", "context", "location")
    readonly_fields = ("ai_assessment_outcome", "ai_assessment_explanation", "ai_assessment_citations", "ai_assessment_checked_at", "ai_assessment_error")
    inlines = [ClaimMediaInline]


admin.site.register(Evidence)
admin.site.register(UploadedMedia)
admin.site.register(StatusHistory)
admin.site.register(Alert)
@admin.register(DamLicenseRecord)
class DamLicenseRecordAdmin(admin.ModelAdmin):
    list_display = ("asset_id", "rights_holder", "expiry_date", "active", "revoked", "provider_confirmed", "demo_record")
    list_filter = ("active", "revoked", "provider_confirmed", "demo_record")
    search_fields = ("asset_id", "sha256_checksum", "rights_holder", "license_reference")
    fields = (
        "asset_id",
        "sha256_checksum",
        "rights_holder",
        "license_reference",
        "license_type",
        "source_url",
        "license_terms",
        "permitted_regions",
        "commercial_use",
        "attribution_requirement",
        "expiry_date",
        "provider_confirmed",
        "active",
        "revoked",
        "demo_record",
    )


@admin.register(PublishingRestriction)
class PublishingRestrictionAdmin(admin.ModelAdmin):
    list_display = ("category", "region", "effective_date", "end_date", "active")
    list_filter = ("category", "active")
    search_fields = ("region", "description", "source_url")
