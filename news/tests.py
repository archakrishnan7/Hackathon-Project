from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import ClaimRequest, DamLicenseRecord, Report, UploadedMedia


class TruthlyWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="workflow_user",
            password="WorkflowPass123!",
            first_name="Workflow",
        )
        self.other_user = User.objects.create_user(
            username="other_user",
            password="OtherPass123!",
        )

    def article_data(self, **overrides):
        data = {
            "headline": "Test community update",
            "category": "local",
            "location": "New York, USA",
            "occurred_at": timezone.now().strftime("%Y-%m-%dT%H:%M"),
            "article_text": "The local community announced a clear public update.",
        }
        data.update(overrides)
        return data

    def test_welcome_and_public_auth_routes(self):
        response = self.client.get(reverse("welcome"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Register")
        self.assertContains(response, "Log in")
        self.assertContains(response, "truthly-splash")

        protected = [
            "feed",
            "submit_report",
            "my_reports",
            "profile",
            "verify_claim",
        ]
        for name in protected:
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302)
            self.assertIn("/login/", response["Location"])

    def test_save_article_as_private_draft(self):
        self.client.login(username="workflow_user", password="WorkflowPass123!")
        data = self.article_data()
        data["action"] = "draft"
        response = self.client.post(reverse("submit_report"), data)
        self.assertEqual(response.status_code, 302)

        report = Report.objects.get(headline="Test community update")
        self.assertEqual(report.submitter, self.user)
        self.assertEqual(report.status, Report.Status.DRAFT)
        self.assertFalse(report.is_published)

        self.client.logout()
        response = self.client.get(reverse("report_detail", args=[report.pk]))
        self.assertEqual(response.status_code, 302)

    def test_draft_and_withdrawn_articles_not_in_feed(self):
        draft = Report.objects.create(
            headline="Private draft",
            description="Private draft text",
            article_text="Private draft text",
            category="local",
            location="London",
            occurred_at=timezone.now(),
            source_type=Report.SourceType.ARTICLE,
            submitter=self.user,
            status=Report.Status.DRAFT,
            is_published=False,
        )
        withdrawn = Report.objects.create(
            headline="Withdrawn article",
            description="Withdrawn text",
            article_text="Withdrawn text",
            category="local",
            location="London",
            occurred_at=timezone.now(),
            source_type=Report.SourceType.ARTICLE,
            submitter=self.user,
            status=Report.Status.WITHDRAWN,
            is_published=False,
        )
        self.client.login(username="workflow_user", password="WorkflowPass123!")
        response = self.client.get(reverse("feed"))
        self.assertNotContains(response, draft.headline)
        self.assertNotContains(response, withdrawn.headline)

    def test_no_image_article_can_publish_without_license_match(self):
        self.client.login(username="workflow_user", password="WorkflowPass123!")
        data = self.article_data()
        data["action"] = "publish"
        response = self.client.post(reverse("submit_report"), data)
        self.assertEqual(response.status_code, 302)

        report = Report.objects.get(headline="Test community update")
        self.assertEqual(report.status, Report.Status.PUBLISHED)
        self.assertTrue(report.is_published)
        self.assertIsNotNone(report.published_at)

        response = self.client.get(reverse("feed"))
        self.assertContains(response, "Test community update")

    def test_unknown_image_blocks_server_publish(self):
        self.client.login(username="workflow_user", password="WorkflowPass123!")
        report = Report.objects.create(
            headline="Unknown rights article",
            description="Text",
            article_text="Text",
            category="local",
            location="Chennai, India",
            occurred_at=timezone.now(),
            source_type=Report.SourceType.ARTICLE,
            submitter=self.user,
            status=Report.Status.DRAFT,
        )
        UploadedMedia.objects.create(
            report=report,
            file="reports/test/unknown.jpg",
            sha256_checksum="0" * 64,
            license_status="unknown",
            license_detail="License unknown",
        )

        with patch("news.views.get_dam_service") as dam:
            dam.return_value.lookup.return_value = {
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
            response = self.client.post(
                reverse("publish_article", args=[report.pk]),
                {},
            )

        report.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertNotEqual(report.status, Report.Status.PUBLISHED)
        self.assertFalse(report.is_published)

    def test_exact_dam_record_publishes_and_detail_checks_again(self):
        self.client.login(username="workflow_user", password="WorkflowPass123!")
        report = Report.objects.create(
            headline="Licensed rights article",
            description="Text",
            article_text="Text",
            category="local",
            location="India",
            occurred_at=timezone.now(),
            source_type=Report.SourceType.ARTICLE,
            submitter=self.user,
            status=Report.Status.DRAFT,
        )
        record = DamLicenseRecord.objects.create(
            asset_id="TEST-LICENSE-001",
            sha256_checksum="a" * 64,
            rights_holder="Test Rights Holder",
            license_reference="TEST-LICENSE",
            license_type="Demo confirmed license",
            source_url="https://example.com/license",
            expiry_date=timezone.now().date() + timedelta(days=365),
            permitted_regions="All",
            provider_confirmed=True,
            active=True,
            revoked=False,
            demo_record=True,
        )
        media = UploadedMedia.objects.create(
            report=report,
            file="reports/test/licensed.jpg",
            sha256_checksum=record.sha256_checksum,
            license_status="unknown",
        )

        response = self.client.post(reverse("publish_article", args=[report.pk]), {})

        report.refresh_from_db()
        media.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(report.status, Report.Status.PUBLISHED)
        self.assertTrue(report.is_published)
        self.assertEqual(media.license_status, "valid")
        self.assertEqual(media.rights_holder, "Test Rights Holder")

    def test_delete_is_owned_post_and_soft_withdraws_published_article(self):
        owned = Report.objects.create(
            headline="Owned article",
            description="Text",
            article_text="Text",
            category="local",
            location="London",
            occurred_at=timezone.now(),
            source_type=Report.SourceType.ARTICLE,
            submitter=self.user,
            status=Report.Status.PUBLISHED,
            is_published=True,
        )
        other = Report.objects.create(
            headline="Other article",
            description="Text",
            article_text="Text",
            category="local",
            location="London",
            occurred_at=timezone.now(),
            source_type=Report.SourceType.ARTICLE,
            submitter=self.other_user,
            status=Report.Status.PUBLISHED,
            is_published=True,
        )

        self.client.login(username="workflow_user", password="WorkflowPass123!")
        response = self.client.get(reverse("delete_article", args=[owned.pk]))
        self.assertEqual(response.status_code, 403)

        response = self.client.post(reverse("delete_article", args=[owned.pk]), {})
        self.assertEqual(response.status_code, 302)
        owned.refresh_from_db()
        self.assertEqual(owned.status, Report.Status.WITHDRAWN)
        self.assertFalse(owned.is_published)

        response = self.client.post(reverse("delete_article", args=[other.pk]), {})
        self.assertEqual(response.status_code, 404)
        other.refresh_from_db()
        self.assertTrue(other.is_published)

    def test_claim_request_requires_link_or_media_and_saves_text(self):
        self.client.login(username="workflow_user", password="WorkflowPass123!")
        response = self.client.post(reverse("verify_claim"), {
            "source_link": "",
            "context": "",
            "heard_from": "",
            "heard_from_other": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Add a source link or upload")

        response = self.client.post(reverse("verify_claim"), {
            "source_link": "https://example.com/news",
            "context": "A clear community announcement needs review.",
            "heard_from": "news",
            "heard_from_other": "",
        })
        self.assertEqual(response.status_code, 302)
        claim = ClaimRequest.objects.latest("pk")
        self.assertEqual(claim.submitter, self.user)
        self.assertEqual(claim.status, ClaimRequest.Status.SUBMITTED)
