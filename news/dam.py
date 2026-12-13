from abc import ABC, abstractmethod
from datetime import timedelta
from django.utils import timezone
from .models import DamLicenseRecord


class DamService(ABC):
    @abstractmethod
    def lookup(self, filename="", asset_id="", license_reference="", photo_source=""):
        raise NotImplementedError


class DemoDamService(DamService):
    """Demo database catalog. Replace with a real on-premise DAM connector if configured."""

    def lookup(self, filename="", asset_id="", checksum="", license_reference="", photo_source="", target_region=""):
        record = None
        normalized_asset_id = (asset_id or "").strip()
        normalized_checksum = (checksum or "").strip().lower()
        if normalized_asset_id:
            record = DamLicenseRecord.objects.filter(
                asset_id=normalized_asset_id,
                provider_confirmed=True,
                active=True,
            ).first()
        if record is None and normalized_checksum:
            record = DamLicenseRecord.objects.filter(
                sha256_checksum__iexact=normalized_checksum,
                provider_confirmed=True,
                active=True,
            ).first()
        if record is None:
            return {
                "source": "Demo Truthly license catalog",
                "label": "Demo database data",
                "expiry": None,
                "permitted_regions": "",
                "status": "unknown",
                "provider_confirmed": False,
                "detail": "License unknown — no matching DAM record.",
                "rights_holder": "",
                "license_terms": "",
                "attribution_requirement": "",
                "license_type": "",
                "commercial_use": "unknown",
                "record": None,
            }
        today = timezone.now().date()
        status = "valid"
        detail = f"Confirmed by {record.rights_holder}. Demo catalog record."
        if record.revoked or not record.active:
            status = "restricted"
            detail = f"License revoked or inactive by {record.rights_holder}. Demo catalog record."
        elif record.expiry_date and record.expiry_date < today:
            status = "expired"
            detail = f"Expired on {record.expiry_date.isoformat()}. Demo catalog record."
        elif record.permitted_regions and target_region:
            regions = [item.strip().lower() for item in record.permitted_regions.split(",")]
            target = target_region.strip().lower()
            if "all" not in regions and target and not any(target == region or region in target for region in regions):
                status = "restricted"
                detail = f"License is restricted to {record.permitted_regions}; target region is {target_region}. Demo catalog record."
        elif record.expiry_date and record.expiry_date <= today + timedelta(days=30):
            status = "expiring-soon"
            detail = f"Expires on {record.expiry_date.isoformat()}. Demo catalog record."
        return {
            "source": record.source_url or "Demo Truthly license catalog",
            "label": "Demo database data",
            "expiry": record.expiry_date,
            "permitted_regions": record.permitted_regions or "All",
            "status": status,
            "provider_confirmed": record.provider_confirmed,
            "detail": detail,
            "rights_holder": record.rights_holder,
            "license_terms": record.license_terms,
            "attribution_requirement": record.attribution_requirement,
            "license_type": record.license_type,
            "commercial_use": record.commercial_use,
            "record": record,
        }


def get_dam_service():
    return DemoDamService()
