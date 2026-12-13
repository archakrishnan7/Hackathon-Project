import io

from PIL import Image
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import (
    ALLOWED_MEDIA_TYPES,
    ClaimMedia,
    ClaimRequest,
    Evidence,
    Report,
    UploadedMedia,
    detect_media_type,
)


MAX_MEDIA_SIZE = 25 * 1024 * 1024

IMAGE_SIGNATURES = (
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"GIF87a", "image/gif"),
    (b"GIF89a", "image/gif"),
)

IMAGE_VIDEO_ERROR = (
    "Upload a valid JPG, PNG, GIF, WebP, MP4, or WebM file."
)


def validate_uploaded_media(upload):
    """Validate an UploadedFile's size, MIME type, file signature, and image data."""
    if upload.size > MAX_MEDIA_SIZE:
        raise forms.ValidationError(
            "The file is too large. Maximum size is 25 MB."
        )

    content_type = getattr(upload, "content_type", None)
    if content_type not in ALLOWED_MEDIA_TYPES:
        raise forms.ValidationError(IMAGE_VIDEO_ERROR)

    try:
        upload.seek(0)
        data = upload.read()
    except (OSError, AttributeError) as exc:
        raise forms.ValidationError(
            "Truthly could not read this file. Please choose it again."
        ) from exc
    finally:
        try:
            upload.seek(0)
        except (OSError, AttributeError):
            pass

    detected_type = detect_media_type(upload)

    if detected_type not in ALLOWED_MEDIA_TYPES:
        raise forms.ValidationError(IMAGE_VIDEO_ERROR)

    if detected_type != content_type:
        raise forms.ValidationError(
            "The file contents do not match the selected file type."
        )

    if detected_type.startswith("image/"):
        try:
            with Image.open(io.BytesIO(data)) as image:
                image.verify()
        except Exception as exc:
            raise forms.ValidationError(
                "The uploaded image is invalid or damaged. "
                "Try saving it as JPG or PNG and upload it again."
            ) from exc

    try:
        upload.seek(0)
    except (OSError, AttributeError):
        pass


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150)
    email = forms.EmailField()

    class Meta:
        model = User
        fields = (
            "first_name",
            "email",
            "username",
            "password1",
            "password2",
        )


class ReportForm(forms.ModelForm):
    article_text = forms.CharField(
        label="Article text",
        widget=forms.Textarea(attrs={"rows": 8}),
    )
    photo_or_video = forms.FileField(
        required=False,
        label="Image upload",
        widget=forms.FileInput(
            attrs={
                "accept": (
                    "image/jpeg,image/png,image/gif,image/webp,"
                    "video/mp4,video/webm"
                )
            }
        ),
    )
    class Meta:
        model = Report
        fields = (
            "headline",
            "category",
            "location",
            "occurred_at",
            "article_text",
        )
        labels = {
            "headline": "News headline",
            "category": "Category",
            "location": "Place of the event",
            "occurred_at": "Event date and time",
            "article_text": "Article text",
        }
        help_texts = {
            "location": "City/country so the applicable region is clear.",
        }
        widgets = {
            "article_text": forms.Textarea(attrs={"rows": 8}),
            "occurred_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"}
            ),
        }

    def clean_photo_or_video(self):
        upload = self.cleaned_data.get("photo_or_video")
        if upload:
            validate_uploaded_media(upload)
        return upload


class EvidenceForm(forms.ModelForm):
    class Meta:
        model = Evidence
        fields = ("title", "url", "stance", "notes")
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
        }


class ReviewForm(forms.Form):
    status = forms.ChoiceField(
        choices=[
            ("under_review", "Under Review"),
            ("changes", "Changes Requested"),
            ("rejected", "Rejected"),
            ("verified", "Verified"),
            ("false", "False or Misleading"),
            ("unable", "Unable to Confirm"),
        ]
    )
    explanation = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 5}),
    )

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get("status")
        explanation = (cleaned.get("explanation") or "").strip()

        if status in {"verified", "false", "unable", "rejected"} and not explanation:
            self.add_error(
                "explanation",
                "An explanation is required for this decision.",
            )

        return cleaned


class ClaimForm(forms.ModelForm):
    photo_or_video = forms.FileField(
        required=False,
        label="Photo or video",
        widget=forms.FileInput(
            attrs={
                "accept": (
                    "image/jpeg,image/png,image/gif,image/webp,"
                    "video/mp4,video/webm"
                )
            }
        ),
    )
    approximate_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
        label="Approximate date",
    )
    approximate_time = forms.TimeField(
        required=False,
        widget=forms.TimeInput(attrs={"type": "time"}),
        label="Approximate time",
    )
    heard_from = forms.ChoiceField(
        required=False,
        choices=[
            ("", "Select an option"),
            ("news", "News website"),
            ("social", "Social media"),
            ("messaging", "Messaging app"),
            ("friend", "Friend or family"),
            ("official", "Official source"),
            ("other", "Other"),
        ],
        label="Where did you hear about it?",
    )
    heard_from_other = forms.CharField(
        required=False,
        max_length=150,
        label="Other source",
    )
    class Meta:
        model = ClaimRequest
        fields = (
            "source_link",
            "context",
            "heard_from",
            "heard_from_other",
            "approximate_date",
            "approximate_time",
        )
        widgets = {
            "source_link": forms.URLInput(
                attrs={"placeholder": "https://"}
            ),
            "context": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Briefly describe what you want checked",
                }
            ),
            "heard_from_other": forms.TextInput(
                attrs={"placeholder": "Tell us where"}
            ),
        }

    def clean_photo_or_video(self):
        upload = self.cleaned_data.get("photo_or_video")
        if upload:
            validate_uploaded_media(upload)
        return upload

    def clean(self):
        cleaned = super().clean()
        source_link = cleaned.get("source_link")
        photo_or_video = cleaned.get("photo_or_video")

        if not source_link and not photo_or_video:
            raise forms.ValidationError(
                "Add a source link or upload a photo or video."
            )

        if (
            cleaned.get("heard_from") == "other"
            and not (cleaned.get("heard_from_other") or "").strip()
        ):
            self.add_error(
                "heard_from_other",
                "Tell us where you heard about this news.",
            )

        return cleaned