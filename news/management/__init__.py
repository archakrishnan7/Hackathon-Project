from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from django.utils import timezone
from datetime import timedelta
from news.models import Report, Evidence, StatusHistory


class Command(BaseCommand):
    help = "Create development demo accounts and sample reports"

    def handle(self, *args, **options):
        user_group, _ = Group.objects.get_or_create(name="User")
        verifier_group, _ = Group.objects.get_or_create(name="Verifier")

        demo_user, created = User.objects.get_or_create(username="demo_user", defaults={"first_name": "Demo", "email": "demo@example.com"})
        demo_user.groups.add(user_group)
        if created:
            demo_user.set_password("DemoUser123!")
            demo_user.save()

        verifier, created = User.objects.get_or_create(username="demo_verifier", defaults={"first_name": "Demo", "email": "verifier@example.com"})
        verifier.groups.add(verifier_group)
        if created:
            verifier.set_password("DemoVerifier123!")
            verifier.save()

        if not Report.objects.filter(headline="Community health clinic opens extended hours").exists():
            r1 = Report.objects.create(
                headline="Community health clinic opens extended hours",
                description="A local post claims the clinic will now stay open until 9 PM every weekday.",
                category="health", location="Central District",
                occurred_at=timezone.now() - timedelta(days=2),
                source_link="https://example.com/clinic-announcement",
                submitter=demo_user, status=Report.Status.SUBMITTED,
            )
            StatusHistory.objects.create(report=r1, status=Report.Status.SUBMITTED, changed_by=demo_user)

        if not Report.objects.filter(headline="Bridge will be closed throughout next weekend").exists():
            r2 = Report.objects.create(
                headline="Bridge will be closed throughout next weekend",
                description="A viral message says the river bridge will close for maintenance from Friday evening.",
                category="weather", location="River City",
                occurred_at=timezone.now() - timedelta(days=1),
                source_link="https://example.com/bridge-notice",
                submitter=demo_user, status=Report.Status.VERIFIED,
                verifier=verifier, verifier_explanation="The official transport notice confirms the closure dates.",
                decided_at=timezone.now(),
            )
            Evidence.objects.create(report=r2, title="Official transport department notice", url="https://example.com/transport-notice",
                                    notes="Matches the reported dates and locations.", stance="supports", added_by=verifier)
            StatusHistory.objects.create(report=r2, status=Report.Status.UNDER_REVIEW, changed_by=verifier)
            StatusHistory.objects.create(report=r2, status=Report.Status.VERIFIED, changed_by=verifier)

        self.stdout.write(self.style.SUCCESS("Demo data seeded."))
