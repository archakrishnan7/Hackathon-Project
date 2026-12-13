from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
import io
from PIL import Image


ALLOWED_MEDIA_TYPES = {
    "image/jpeg",
    "image/png",
    "image/gif",
    "image/webp",
    "video/mp4",
    "video/webm",
}

MEDIA_TYPE_BY_EXTENSION = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
}


def detect_media_type(file):
    """Detect media type from file contents, safely restoring or closing the file."""
    if not file:
        return None

    name = getattr(file, "name", "") or ""
    original_position = None
    try:
        original_position = file.tell()
    except (AttributeError, OSError, ValueError):
        pass
    opened_here = False
    try:
        if hasattr(file, "open") and hasattr(file, "instance"):
            file.open("rb")
            opened_here = True
        file.seek(0)
        header = file.read(32)
    except (AttributeError, OSError, ValueError):
        header = b""
    finally:
        if opened_here:
            try:
                file.close()
            except (AttributeError, OSError):
                pass
        elif original_position is not None:
            try:
                file.seek(original_position)
            except (AttributeError, OSError, ValueError):
                pass

    detected = None
    if header.startswith(b"\xff\xd8\xff"):
        detected = "image/jpeg"
    elif header.startswith(b"\x89PNG\r\n\x1a\n"):
        detected = "image/png"
    elif header.startswith((b"GIF87a", b"GIF89a")):
        detected = "image/gif"
    elif header.startswith(b"RIFF") and len(header) >= 12 and header[8:12] == b"WEBP":
        detected = "image/webp"
    elif header.startswith(b"\x1aE\xdf\xa3"):
        detected = "video/webm"
    elif len(header) >= 12 and header[4:8] == b"ftyp":
        detected = "video/mp4"

    if detected is None:
        extension = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
        detected = MEDIA_TYPE_BY_EXTENSION.get(extension)
    return detected


def validate_media(file):
    """Validate uploaded files and stored Django FieldFile objects."""
    if not file:
        raise ValidationError("No media file was provided.")

    name = getattr(file, "name", "") or ""
    extension = (
        "." + name.rsplit(".", 1)[-1].lower()
        if "." in name
        else ""
    )
    extension_type = MEDIA_TYPE_BY_EXTENSION.get(extension)

    # UploadedFile may declare MIME type; saved FieldFile does not.
    content_type = getattr(file, "content_type", None)
    detected_type = detect_media_type(file)
    if content_type is None:
        content_type = detected_type

    if content_type not in ALLOWED_MEDIA_TYPES:
        raise ValidationError(
            "Upload a JPG, PNG, GIF, WebP, MP4, or WebM file."
        )

    # Reject a declared MIME type that conflicts with a known filename extension.
    if detected_type and detected_type != content_type:
        raise ValidationError("The file contents do not match the selected file type.")

    if detected_type and detected_type.startswith("image/"):
        try:
            if hasattr(file, "open") and hasattr(file, "instance"):
                file.open("rb")
            file.seek(0)
            data = file.read()
            with Image.open(io.BytesIO(data)) as image:
                image.verify()
        except Exception as exc:
            raise ValidationError("The uploaded image is invalid or damaged.") from exc
        finally:
            try:
                if hasattr(file, "close") and hasattr(file, "instance"):
                    file.close()
                else:
                    file.seek(0)
            except (AttributeError, OSError, ValueError):
                pass

    size = getattr(file, "size", None)
    if size is not None and size > 25 * 1024 * 1024:
        raise ValidationError("The file is too large. Maximum size is 25 MB.")


class Report(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        WITHDRAWN = "withdrawn", "Withdrawn"
        SUBMITTED = "submitted", "Submitted"
        UNDER_REVIEW = "under_review", "Under Review"
        CHANGES = "changes", "Changes Requested"
        REJECTED = "rejected", "Rejected"
        VERIFIED = "verified", "Verified"
        FALSE = "false", "False or Misleading"
        UNABLE = "unable", "Unable to Confirm"

    class Category(models.TextChoices):
        LOCAL = "local", "Local"
        WORLD = "world", "World"
        HEALTH = "health", "Health"
        POLITICS = "politics", "Politics"
        SCIENCE = "science", "Science"
        WEATHER = "weather", "Weather"
        TECHNOLOGY = "technology", "Technology"
        SPORTS = "sports", "Sports"
        CRIME = "crime", "Crime"
        OTHER = "other", "Other"

    class SourceType(models.TextChoices):
        CLAIM = "claim", "Claim or Tip"
        ARTICLE = "article", "Submitted Article"

    headline = models.CharField(max_length=180)
    description = models.TextField()
    article_text = models.TextField(blank=True)
    category = models.CharField(max_length=20, choices=Category.choices)
    location = models.CharField(max_length=150)
    occurred_at = models.DateTimeField()
    source_link = models.URLField(max_length=500, blank=True)
    source_type = models.CharField(
        max_length=20,
        choices=SourceType.choices,
        default=SourceType.CLAIM,
    )
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    is_breaking = models.BooleanField(default=False)
    restriction_status = models.CharField(
        max_length=30,
        default="not_checked",
        blank=True,
    )
    restriction_detail = models.TextField(blank=True)
    restriction_region = models.CharField(max_length=150, blank=True)
    restriction_source = models.URLField(max_length=500, blank=True)
    ai_assessment_outcome = models.CharField(max_length=50, blank=True)
    ai_assessment_explanation = models.TextField(blank=True)
    ai_assessment_status = models.CharField(max_length=30, default="not_run", blank=True)
    ai_assessment_checked_at = models.DateTimeField(null=True, blank=True)
    submitter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reports",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED,
    )
    verifier = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_reports",
    )
    verifier_explanation = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_final(self):
        return self.status in {
            self.Status.VERIFIED,
            self.Status.FALSE,
            self.Status.UNABLE,
        }

    def __str__(self):
        return self.headline


class Evidence(models.Model):
    class Stance(models.TextChoices):
        SUPPORTS = "supports", "Supports"
        CONTRADICTS = "contradicts", "Contradicts"
        CONTEXT = "context", "Provides Context"

    report = models.ForeignKey(
        Report,
        on_delete=models.CASCADE,
        related_name="evidence",
        null=True,
        blank=True,
    )
    claim_request = models.ForeignKey(
        "ClaimRequest",
        on_delete=models.CASCADE,
        related_name="evidence",
        null=True,
        blank=True,
    )
    title = models.CharField(max_length=180)
    url = models.URLField(max_length=500)
    notes = models.TextField(blank=True)
    stance = models.CharField(max_length=20, choices=Stance.choices)
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class UploadedMedia(models.Model):
    report = models.ForeignKey(
        Report,
        on_delete=models.CASCADE,
        related_name="media",
    )
    file = models.FileField(
        upload_to="reports/%Y/%m/",
        validators=[validate_media],
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    ai_check_status = models.CharField(max_length=30, default="unavailable")
    ai_check_detail = models.TextField(blank=True)
    license_source = models.URLField(max_length=500, blank=True)
    license_reference = models.CharField(max_length=250, blank=True)
    rights_holder = models.CharField(max_length=250, blank=True)
    license_terms = models.TextField(blank=True)
    attribution_requirement = models.TextField(blank=True)
    license_type = models.CharField(max_length=100, blank=True)
    commercial_use = models.CharField(max_length=30, default="unknown", blank=True)
    license_expiry = models.DateField(null=True, blank=True)
    license_status = models.CharField(max_length=30, default="unknown")
    license_detail = models.TextField(blank=True)
    license_provider_confirmed = models.BooleanField(default=False)
    permitted_regions = models.CharField(max_length=300, blank=True)
    asset_id = models.CharField(max_length=150, blank=True)
    sha256_checksum = models.CharField(max_length=64, blank=True)


class StatusHistory(models.Model):
    report = models.ForeignKey(
        Report,
        on_delete=models.CASCADE,
        related_name="history",
        null=True,
        blank=True,
    )
    claim_request = models.ForeignKey(
        "ClaimRequest",
        on_delete=models.CASCADE,
        related_name="history",
        null=True,
        blank=True,
    )
    status = models.CharField(max_length=20, choices=Report.Status.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )
    note = models.CharField(max_length=300, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["changed_at"]


class ClaimRequest(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        UNDER_REVIEW = "under_review", "Under Review"
        VERIFIED = "verified", "Verified"
        FALSE = "false", "False or Misleading"
        UNABLE = "unable", "Unable to Confirm"

    submitter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="claim_requests",
    )
    claim = models.CharField(max_length=500, blank=True)
    source_link = models.URLField(max_length=500, blank=True)
    context = models.TextField(blank=True)
    location = models.CharField(max_length=150, blank=True)
    occurred_at = models.DateTimeField(null=True, blank=True)
    approximate_date = models.DateField(null=True, blank=True)
    heard_from = models.CharField(max_length=30, blank=True)
    heard_from_other = models.CharField(max_length=150, blank=True)
    photo_source = models.URLField(max_length=500, blank=True)
    asset_id = models.CharField(max_length=150, blank=True)
    license_reference = models.CharField(max_length=250, blank=True)
    license_region = models.CharField(max_length=150, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED,
    )
    verifier = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_claims",
    )
    verifier_explanation = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    ai_assessment_outcome = models.CharField(max_length=50, blank=True)
    ai_assessment_explanation = models.TextField(blank=True)
    ai_assessment_citations = models.JSONField(default=list, blank=True)
    ai_assessment_checked_at = models.DateTimeField(null=True, blank=True)
    ai_assessment_status = models.CharField(
        max_length=30,
        default="not_run",
        blank=True,
    )
    ai_assessment_error = models.TextField(blank=True)
    ai_media_assessment = models.TextField(blank=True)
    ai_media_status = models.CharField(
        max_length=30,
        default="unavailable",
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    @property
    def is_final(self):
        return self.status in {
            self.Status.VERIFIED,
            self.Status.FALSE,
            self.Status.UNABLE,
        }

    def __str__(self):
        return self.claim[:80] or f"Claim request #{self.pk}"


class ClaimMedia(models.Model):
    request = models.ForeignKey(
        ClaimRequest,
        on_delete=models.CASCADE,
        related_name="media",
    )
    file = models.FileField(
        upload_to="claims/%Y/%m/",
        validators=[validate_media],
    )
    ai_check_status = models.CharField(max_length=30, default="unavailable")
    ai_check_detail = models.TextField(blank=True)
    license_source = models.CharField(max_length=500, blank=True)
    asset_id = models.CharField(max_length=150, blank=True)
    license_reference = models.CharField(max_length=250, blank=True)
    permitted_region = models.CharField(max_length=150, blank=True)
    license_status = models.CharField(max_length=30, default="unknown")
    license_expiry = models.DateField(null=True, blank=True)
    license_detail = models.TextField(blank=True)
    license_provider_confirmed = models.BooleanField(default=False)
    sha256_checksum = models.CharField(max_length=64, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)


class PublishingRestriction(models.Model):
    category = models.CharField(max_length=20, choices=Report.Category.choices)
    region = models.CharField(max_length=150)
    description = models.TextField()
    source_url = models.URLField(max_length=500)
    effective_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["region", "category", "effective_date"]

    def __str__(self):
        return f"{self.get_category_display()} — {self.region}"


class DamLicenseRecord(models.Model):
    asset_id = models.CharField(max_length=150, unique=True)
    sha256_checksum = models.CharField(max_length=64, blank=True)
    rights_holder = models.CharField(max_length=250)
    license_reference = models.CharField(max_length=250, blank=True)
    source_url = models.URLField(max_length=500, blank=True)
    license_terms = models.TextField(blank=True)
    attribution_requirement = models.TextField(blank=True)
    license_type = models.CharField(max_length=100, blank=True)
    commercial_use = models.CharField(max_length=30, default="unknown", blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    permitted_regions = models.CharField(max_length=300, blank=True)
    provider_confirmed = models.BooleanField(default=True)
    active = models.BooleanField(default=True)
    revoked = models.BooleanField(default=False)
    demo_record = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["asset_id"]

    def __str__(self):
        return f"{self.asset_id} ({self.rights_holder})"

    def save(self, *args, **kwargs):
        self.asset_id = (self.asset_id or "").strip()
        self.sha256_checksum = (self.sha256_checksum or "").strip().lower()
        super().save(*args, **kwargs)


class Alert(models.Model):
    class Type(models.TextChoices):
        BREAKING = "breaking", "Breaking news"
        LICENSE_EXPIRING = "license_expiring", "License expiring soon"
        LICENSE_EXPIRED = "license_expired", "License expired"
        REGION = "region", "Region restricted"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="alerts",
    )
    alert_type = models.CharField(max_length=30, choices=Type.choices)
    title = models.CharField(max_length=180)
    message = models.TextField()
    report = models.ForeignKey(
        Report,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="alerts",
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]