from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.utils import timezone

from news.models import Evidence, Report, StatusHistory, UploadedMedia, DamLicenseRecord


class Command(BaseCommand):
    help = "Create development demo accounts and sample reports"

    def handle(self, *args, **options):
        DamLicenseRecord.objects.update_or_create(
            asset_id="DEMO-VALID-001",
            defaults={
                "rights_holder": "Demo Newsroom Archive",
                "license_reference": "DEMO-LICENSE-VALID",
                "expiry_date": timezone.now().date() + timedelta(days=365),
                "permitted_regions": "All",
                "license_type": "Demo rights-cleared license",
                "commercial_use": "yes",
                "attribution_requirement": "Demo attribution notice required.",
                "provider_confirmed": True,
                "active": True,
                "revoked": False,
                "demo_record": True,
            },
        )
        DamLicenseRecord.objects.update_or_create(
            asset_id="DEMO-EXPIRED-001",
            defaults={
                "rights_holder": "Demo Newsroom Archive",
                "license_reference": "DEMO-LICENSE-EXPIRED",
                "expiry_date": timezone.now().date() - timedelta(days=30),
                "permitted_regions": "All",
                "license_type": "Demo rights-cleared license",
                "commercial_use": "yes",
                "attribution_requirement": "Demo attribution notice required.",
                "provider_confirmed": True,
                "active": True,
                "revoked": False,
                "demo_record": True,
            },
        )
        DamLicenseRecord.objects.update_or_create(
            asset_id="DEMO-REGION-001",
            defaults={
                "rights_holder": "Demo Newsroom Archive",
                "license_reference": "DEMO-LICENSE-REGION",
                "expiry_date": timezone.now().date() + timedelta(days=365),
                "permitted_regions": "India",
                "license_type": "Demo region-restricted license",
                "commercial_use": "yes",
                "attribution_requirement": "Demo attribution notice required.",
                "provider_confirmed": True,
                "active": True,
                "revoked": False,
                "demo_record": True,
            },
        )
        user_group, _ = Group.objects.get_or_create(name="User")
        verifier_group, _ = Group.objects.get_or_create(name="Verifier")

        demo_user, created = User.objects.get_or_create(
            username="demo_user",
            defaults={"first_name": "Demo", "email": "demo@example.com"},
        )
        demo_user.groups.add(user_group)
        if created:
            demo_user.set_password("DemoUser123!")
            demo_user.save()

        verifier, created = User.objects.get_or_create(
            username="demo_verifier",
            defaults={"first_name": "Demo", "email": "verifier@example.com"},
        )
        verifier.groups.add(verifier_group)
        if created:
            verifier.set_password("DemoVerifier123!")
            verifier.save()

        if not Report.objects.filter(headline="Community health clinic opens extended hours").exists():
            report = Report.objects.create(
                headline="Community health clinic opens extended hours",
                description="A local post claims the clinic will now stay open until 9 PM every weekday.",
                category="health",
                location="Central District",
                occurred_at=timezone.now() - timedelta(days=2),
                source_link="https://example.com/clinic-announcement",
                submitter=demo_user,
                status=Report.Status.SUBMITTED,
            )
            StatusHistory.objects.create(
                report=report,
                status=Report.Status.SUBMITTED,
                changed_by=demo_user,
            )

        if not Report.objects.filter(headline="Bridge will be closed throughout next weekend").exists():
            report = Report.objects.create(
                headline="Bridge will be closed throughout next weekend",
                description="A viral message says the river bridge will close for maintenance from Friday evening.",
                category="weather",
                location="River City",
                occurred_at=timezone.now() - timedelta(days=1),
                source_link="https://example.com/bridge-notice",
                submitter=demo_user,
                status=Report.Status.VERIFIED,
                verifier=verifier,
                verifier_explanation="The official transport notice confirms the closure dates.",
                decided_at=timezone.now(),
                is_breaking=False,
            )
            Evidence.objects.create(
                report=report,
                title="Official transport department notice",
                url="https://example.com/transport-notice",
                notes="Matches the reported dates and locations.",
                stance="supports",
                added_by=verifier,
            )
            UploadedMedia.objects.create(
                report=report,
                file="reports/demo/mock-licensed-photo.jpg",
                ai_check_status="unavailable",
                ai_check_detail="Mock demo image: no real AI detector is configured.",
                license_source="https://example.com/mock-dam-license",
                license_expiry=timezone.now().date() + timedelta(days=30),
                permitted_regions="All",
                license_status="demo",
                license_detail="Mock/demo DAM data. Not from a real newsroom DAM.",
                license_provider_confirmed=False,
            )
            StatusHistory.objects.create(
                report=report,
                status=Report.Status.UNDER_REVIEW,
                changed_by=verifier,
            )
            StatusHistory.objects.create(
                report=report,
                status=Report.Status.VERIFIED,
                changed_by=verifier,
            )

        self.stdout.write(self.style.SUCCESS("Development demo data seeded."))
