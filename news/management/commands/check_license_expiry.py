from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from news.models import Alert, DamLicenseRecord


class Command(BaseCommand):
    help = "Create editor alerts for confirmed demo or DAM licenses expiring within seven days."

    def handle(self, *args, **options):
        today = timezone.now().date()
        deadline = today + timedelta(days=7)
        records = DamLicenseRecord.objects.filter(
            provider_confirmed=True,
            active=True,
            revoked=False,
            expiry_date__gte=today,
            expiry_date__lte=deadline,
        )
        created = 0
        editors = User.objects.filter(is_staff=True)
        for record in records:
            for editor in editors:
                exists = Alert.objects.filter(
                    recipient=editor,
                    alert_type=Alert.Type.LICENSE_EXPIRING,
                    title=f"License expiring: {record.asset_id}",
                ).exists()
                if not exists:
                    Alert.objects.create(
                        recipient=editor,
                        alert_type=Alert.Type.LICENSE_EXPIRING,
                        title=f"License expiring: {record.asset_id}",
                        message=f"Confirmed license {record.license_reference or record.asset_id} expires on {record.expiry_date}.",
                    )
                    created += 1
        self.stdout.write(self.style.SUCCESS(f"Created {created} license-expiry alert(s)."))
