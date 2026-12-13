from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.db.models import Q
from .forms import RegistrationForm, ReportForm, EvidenceForm, ReviewForm, ClaimForm
from datetime import timedelta, datetime
from django.contrib.auth.models import User
import hashlib
import ipaddress
import socket
from html.parser import HTMLParser
from urllib.parse import urlparse
import requests
from .models import Report, UploadedMedia, StatusHistory, ClaimRequest, ClaimMedia, Evidence, Alert, DamLicenseRecord, PublishingRestriction, detect_media_type
from .dam import get_dam_service
from .classifier_service import predict_text


def is_verifier(user):
    return user.is_authenticated and (user.is_superuser or user.groups.filter(name="Verifier").exists())


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class ReadableTextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        value = " ".join(data.split())
        if value:
            self.parts.append(value)


def safe_article_fetch(url):
    try:
        parsed = urlparse(url)
    except ValueError:
        return None, "The source link is not a valid HTTP/HTTPS URL."
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return None, "The source link must use HTTP or HTTPS."

    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80))}
    except socket.gaierror:
        return None, "The source link could not be resolved safely."
    for address in addresses:
        try:
            ip = ipaddress.ip_address(address)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return None, "The source link points to a private or unavailable network."
        except ValueError:
            return None, "The source link could not be validated safely."

    current_url = url
    for _ in range(3):
        try:
            response = requests.get(
                current_url,
                timeout=(3, 8),
                allow_redirects=False,
                headers={"User-Agent": "Truthly-Local-Demo/1.0"},
                stream=True,
            )
        except requests.RequestException:
            return None, "The source link could not be read. The submission remains saved."

        if response.status_code in {301, 302, 303, 307, 308}:
            location = response.headers.get("Location")
            if not location:
                break
            current_url = requests.compat.urljoin(current_url, location)
            redirected = urlparse(current_url)
            if redirected.scheme not in {"http", "https"}:
                break
            try:
                redirected_addresses = {item[4][0] for item in socket.getaddrinfo(redirected.hostname, redirected.port or (443 if redirected.scheme == "https" else 80))}
            except socket.gaierror:
                break
            unsafe_redirect = False
            for address in redirected_addresses:
                ip = ipaddress.ip_address(address)
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                    unsafe_redirect = True
                    break
            if unsafe_redirect:
                return None, "The source link redirects to a private or unavailable network."
            continue
        if response.status_code >= 400:
            return None, "The source link returned an unavailable response."

        content = response.raw.read(2_000_000 + 1)
        response.close()
        if len(content) > 2_000_000:
            return None, "The source page is too large to read safely."
        content_type = response.headers.get("Content-Type", "").lower()
        if "text/html" not in content_type and "text/plain" not in content_type:
            return None, "The source link did not provide readable article text."
        encoding = response.encoding or "utf-8"
        try:
            text = content.decode(encoding, errors="replace")
        except LookupError:
            text = content.decode("utf-8", errors="replace")
        parser = ReadableTextParser()
        parser.feed(text)
        readable = " ".join(parser.parts)
        readable = " ".join(readable.split())
        if len(readable) < 40:
            return None, "The source link could not provide readable article text."
        return readable[:20_000], None
    return None, "The source link redirects to an unsupported or unsafe destination."


def run_claim_assessment(claim_request):
    text = (claim_request.context or "").strip()
    link_text = ""
    link_error = ""
    if claim_request.source_link:
        link_text, link_error = safe_article_fetch(claim_request.source_link)
    assessment_text = " ".join(part for part in (text, link_text) if part).strip()
    if not assessment_text:
        assessment_text = (claim_request.claim or "").strip()
    if not assessment_text:
        result = {
            "status": "no_text",
            "outcome": "",
            "detail": "Not enough text to assess.",
        }
    else:
        result = predict_text(assessment_text)
        if link_error and text:
            result["detail"] = result["detail"] + " " + link_error
    claim_request.ai_assessment_outcome = result["outcome"]
    claim_request.ai_assessment_explanation = result["detail"]
    claim_request.ai_assessment_citations = []
    claim_request.ai_assessment_checked_at = timezone.now()
    claim_request.ai_assessment_status = result["status"]
    claim_request.ai_assessment_error = "" if result["status"].startswith("demo_") else result["detail"]

    media = claim_request.media.first()
    if media:
        dam = get_dam_service().lookup(
            asset_id=media.asset_id,
            checksum=media.sha256_checksum,
            target_region=claim_request.location,
        )
        media.license_status = dam["status"]
        media.license_expiry = dam["expiry"]
        media.permitted_region = dam["permitted_regions"]
        media.license_detail = dam["detail"]
        media.license_provider_confirmed = dam["provider_confirmed"]
        media.license_reference = dam["record"].license_reference if dam["record"] else ""
        media.ai_check_status = "license_checked"
        media.ai_check_detail = dam["detail"]
        media.save(update_fields=[
            "license_status",
            "license_expiry",
            "permitted_region",
            "license_detail",
            "license_provider_confirmed",
            "license_reference",
            "ai_check_status",
            "ai_check_detail",
        ])
        claim_request.ai_media_assessment = dam["detail"]
        claim_request.ai_media_status = media.ai_check_status

    claim_request.save(update_fields=[
        "ai_assessment_outcome",
        "ai_assessment_explanation",
        "ai_assessment_citations",
        "ai_assessment_checked_at",
        "ai_assessment_status",
        "ai_assessment_error",
        "ai_media_assessment",
        "ai_media_status",
        "updated_at",
    ])
    return result["status"].startswith("demo_"), result["detail"]


def create_alerts_for_verifiers(report, alert_type, title, message):
    for user in User.objects.filter(groups__name="Verifier").distinct():
        Alert.objects.create(
            recipient=user,
            alert_type=alert_type,
            title=title,
            message=message,
            report=report,
        )


def license_publish_error(report):
    today = timezone.now().date()
    for media in report.media.all():
        if media.license_status not in {"valid", "expiring-soon"}:
            if media.license_status == "expired":
                return f"{media.file.name} cannot be published because its license expired on {media.license_expiry}."
            if media.license_status in {"region-restricted", "restricted"}:
                return f"{media.file.name} cannot be published in {report.location} because it is region restricted."
            if media.license_status == "revoked":
                return f"{media.file.name} cannot be published because its DAM license is revoked or inactive."
            return f"{media.file.name} cannot be published because no confirmed matching DAM record was found."
        if media.license_expiry and media.license_expiry < today:
            return f"{media.file.name} cannot be published because its license expired on {media.license_expiry}."
        if media.permitted_regions:
            regions = [region.strip().lower() for region in media.permitted_regions.split(",")]
            location = (report.location or "").lower()
            if "all" not in regions and location and not any(region in location for region in regions):
                return f"{media.file.name} cannot be published in {report.location} because its permitted regions are {media.permitted_regions}."
    return None


def find_publishing_restriction(report):
    today = timezone.now().date()
    place = (report.location or "").strip().lower()
    for record in PublishingRestriction.objects.filter(
        active=True,
        category=report.category,
        effective_date__lte=today,
    ).filter(Q(end_date__isnull=True) | Q(end_date__gte=today)):
        region = record.region.strip().lower()
        if region == "all" or region == place or region in place or place in region:
            return record
    return None


def welcome(request):
    if request.user.is_authenticated:
        return redirect("feed")
    return render(request, "news/welcome.html")


@login_required
def feed(request):
    reports = Report.objects.exclude(status__in=[
        Report.Status.DRAFT,
        Report.Status.WITHDRAWN,
    ]).filter(
        Q(source_type=Report.SourceType.CLAIM) | Q(is_published=True)
    ).select_related("submitter", "verifier").prefetch_related("media")
    category = request.GET.get("category")
    status = request.GET.get("status")
    search = request.GET.get("q", "").strip()
    if category:
        reports = reports.filter(category=category)
    if status:
        reports = reports.filter(status=status)
    if search:
        reports = reports.filter(
            Q(headline__icontains=search)
            | Q(description__icontains=search)
            | Q(article_text__icontains=search)
            | Q(location__icontains=search)
        )
    reports = reports.order_by("-published_at", "-updated_at")
    alerts = []
    breaking_alerts = Alert.objects.filter(alert_type=Alert.Type.BREAKING).select_related("report")[:5]
    if breaking_alerts:
        alerts = list(breaking_alerts)
    return render(request, "news/feed.html", {
        "reports": reports,
        "categories": Report.Category.choices,
        "statuses": Report.Status.choices,
        "selected_category": category,
        "selected_status": status,
        "search": search,
        "alerts": alerts,
    })


def register(request):
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.first_name = form.cleaned_data["first_name"]
            user.email = form.cleaned_data["email"]
            user.save()
            user_group, _ = Group.objects.get_or_create(name="User")
            user.groups.add(user_group)
            login(request, user)
            messages.success(request, "Registration complete. Welcome!")
            return redirect("feed")
    else:
        form = RegistrationForm()
    return render(request, "registration/register.html", {"form": form})


@login_required
def article_preview(request, pk):
    report = get_object_or_404(
        Report,
        pk=pk,
        submitter=request.user,
        source_type=Report.SourceType.ARTICLE,
    )
    if report.status not in {Report.Status.DRAFT, Report.Status.PUBLISHED}:
        raise PermissionDenied
    return render(request, "news/article_preview.html", {"report": report})


@login_required
def publish_article(request, pk):
    if request.method != "POST":
        raise PermissionDenied
    report = get_object_or_404(
        Report,
        pk=pk,
        submitter=request.user,
        source_type=Report.SourceType.ARTICLE,
    )

    for media in report.media.all():
        dam = get_dam_service().lookup(
            asset_id=media.asset_id,
            checksum=media.sha256_checksum,
            target_region=report.location,
        )
        record = dam["record"]
        media.license_status = dam["status"]
        media.license_expiry = dam["expiry"]
        media.permitted_regions = dam["permitted_regions"]
        media.license_detail = dam["detail"]
        media.license_provider_confirmed = dam["provider_confirmed"]
        media.license_reference = record.license_reference if record else ""
        media.rights_holder = dam.get("rights_holder", "")
        media.license_terms = dam.get("license_terms", "")
        media.attribution_requirement = dam.get("attribution_requirement", "")
        media.license_type = dam.get("license_type", "")
        media.commercial_use = dam.get("commercial_use", "unknown")
        media.license_source = dam["source"] if record and dam["source"] != "Demo Truthly license catalog" else ""
        media.save()

    license_ok = not report.media.exists()
    for media in report.media.all():
        license_ok = media.license_status in {"valid", "expiring-soon"} and media.license_provider_confirmed
        if not license_ok:
            break
    if not license_ok:
        messages.error(request, "Publishing blocked: the image license must be valid and allowed for this region.")
        return redirect("edit_report", pk=report.pk)

    report.status = Report.Status.PUBLISHED
    report.is_published = True
    report.published_at = timezone.now()
    report.save(update_fields=["status", "is_published", "published_at", "updated_at"])
    StatusHistory.objects.create(
        report=report,
        status=Report.Status.PUBLISHED,
        changed_by=request.user,
    )
    messages.success(request, "Your article is now published and available in the Truthly feed.")
    return redirect("report_detail", pk=report.pk)


@login_required
def delete_article(request, pk):
    if request.method != "POST":
        raise PermissionDenied
    report = get_object_or_404(
        Report,
        pk=pk,
        submitter=request.user,
        source_type=Report.SourceType.ARTICLE,
    )
    if report.status not in {Report.Status.DRAFT, Report.Status.PUBLISHED}:
        messages.warning(request, "This article cannot be deleted.")
        return redirect("my_reports")
    report.status = Report.Status.WITHDRAWN
    report.is_published = False
    report.published_at = None
    report.save(update_fields=["status", "is_published", "published_at", "updated_at"])
    StatusHistory.objects.create(
        report=report,
        status=Report.Status.WITHDRAWN,
        changed_by=request.user,
    )
    messages.success(request, "Article deleted and removed from the feed.")
    return redirect("my_reports")


@login_required
def submit_report(request, pk=None):
    report = get_object_or_404(Report, pk=pk, submitter=request.user) if pk else None
    if request.method == "POST":
        form = ReportForm(request.POST, request.FILES, instance=report)
        if form.is_valid():
            report = form.save(commit=False)
            report.submitter = request.user
            report.source_type = Report.SourceType.ARTICLE
            report.description = form.cleaned_data["article_text"]
            action = request.POST.get("action")

            upload = form.cleaned_data.get("photo_or_video")
            if upload:
                if report.pk:
                    for old_media in report.media.all():
                        old_media.file.delete(save=False)
                        old_media.delete()
                report.save()
                media = UploadedMedia.objects.create(report=report, file=upload)
                media.sha256_checksum = file_sha256(media.file.path)
                media.license_status = "unknown"
                media.license_detail = "License check pending."
                media.save(update_fields=["sha256_checksum", "license_status", "license_detail"])
            else:
                report.save()

            if action == "draft":
                report.status = Report.Status.DRAFT
                report.is_published = False
                report.published_at = None
                report.save(update_fields=["status", "is_published", "published_at", "updated_at"])
                messages.success(request, "Draft saved privately.")
                return redirect("report_detail", pk=report.pk)

            if action in {"submit", "check_article", "check_license", "publish"}:
                if action in {"submit", "check_article", "check_license"}:
                    report.status = Report.Status.DRAFT
                    report.is_published = False
                    report.published_at = None
                text_result = predict_text(report.article_text or report.description)
                report.ai_assessment_outcome = text_result["outcome"]
                report.ai_assessment_explanation = text_result["detail"]
                report.ai_assessment_status = text_result["status"]
                report.ai_assessment_checked_at = timezone.now()
                for media in report.media.all():
                    dam = get_dam_service().lookup(
                        asset_id=media.asset_id,
                        checksum=media.sha256_checksum,
                        target_region=report.location,
                    )
                    record = dam["record"]
                    media.license_status = dam["status"]
                    media.license_expiry = dam["expiry"]
                    media.permitted_regions = dam["permitted_regions"]
                    media.license_detail = dam["detail"]
                    media.license_provider_confirmed = dam["provider_confirmed"]
                    media.license_reference = record.license_reference if record else ""
                    media.rights_holder = dam.get("rights_holder", "")
                    media.license_terms = dam.get("license_terms", "")
                    media.attribution_requirement = dam.get("attribution_requirement", "")
                    media.license_type = dam.get("license_type", "")
                    media.commercial_use = dam.get("commercial_use", "unknown")
                    media.license_source = dam["source"] if record and dam["source"] != "Demo Truthly license catalog" else ""
                    media.save()

                restriction = find_publishing_restriction(report)
                if restriction:
                    report.restriction_status = "found"
                    report.restriction_detail = restriction.description
                    report.restriction_region = restriction.region
                    report.restriction_source = restriction.source_url
                else:
                    report.restriction_status = "none"
                    report.restriction_detail = "No matching restriction record. This is not legal clearance."
                    report.restriction_region = report.location
                    report.restriction_source = ""
                report.status = Report.Status.DRAFT
                report.is_published = False
                report.published_at = None
                report.save(update_fields=[
                    "status",
                    "is_published",
                    "published_at",
                    "restriction_status",
                    "restriction_detail",
                    "restriction_region",
                    "restriction_source",
                    "ai_assessment_outcome",
                    "ai_assessment_explanation",
                    "ai_assessment_status",
                    "ai_assessment_checked_at",
                    "updated_at",
                ])

                if action == "publish":
                    license_ok = not report.media.exists()
                    for media in report.media.all():
                        license_ok = media.license_status in {"valid", "expiring-soon"} and media.license_provider_confirmed
                        if not license_ok:
                            break
                    if license_ok:
                        report.status = Report.Status.PUBLISHED
                        report.is_published = True
                        report.published_at = timezone.now()
                        report.save(update_fields=["status", "is_published", "published_at", "updated_at"])
                        StatusHistory.objects.create(report=report, status=Report.Status.PUBLISHED, changed_by=request.user)
                        messages.success(request, "Your article is now published and available in the Truthly feed.")
                        return redirect("report_detail", pk=report.pk)
                    messages.error(request, "Publishing blocked: the image license must be valid and allowed for this region.")
                    return render(request, "news/submit.html", {"form": form, "report": report, "license_check_done": True})

                if action in {"submit", "check_article", "check_license"}:
                    media_exists = report.media.exists()
                    media_valid = media_exists and all(
                        media.license_status in {"valid", "expiring-soon"} and media.license_provider_confirmed
                        for media in report.media.all()
                    )
                    if not media_exists or media_valid:
                        return redirect("article_preview", pk=report.pk)
                return render(request, "news/submit.html", {"form": form, "report": report, "license_check_done": True})
    else:
        form = ReportForm(instance=report)
    return render(request, "news/submit.html", {"form": form, "report": report, "license_check_done": bool(report and report.pk and report.media.filter(license_detail__startswith="Confirmed").exists())})


@login_required
def my_reports(request):
    reports = Report.objects.filter(submitter=request.user).order_by("-updated_at")
    claims = ClaimRequest.objects.filter(submitter=request.user)
    status = request.GET.get("status", "")
    if status:
        reports = reports.filter(status=status)
        claims = claims.filter(status=status)
    return render(request, "news/my_reports.html", {
        "reports": reports,
        "claims": claims,
        "selected_status": status,
        "statuses": [
            ("draft", "Draft"),
            ("published", "Published"),
            ("withdrawn", "Withdrawn"),
            ("submitted", "Submitted"),
            ("under_review", "Under Review"),
            ("verified", "Verified"),
            ("false", "False or Misleading"),
            ("unable", "Unable to Confirm"),
        ],
    })


@login_required
def profile(request):
    return render(request, "news/profile.html", {"profile_user": request.user})


@login_required
def verify_claim(request):
    if request.method == "POST":
        form = ClaimForm(request.POST, request.FILES)
        if form.is_valid():
            claim_request = form.save(commit=False)
            claim_request.submitter = request.user
            claim_request.status = ClaimRequest.Status.SUBMITTED
            claim_request.claim = ""
            claim_request.location = ""
            approximate_date = form.cleaned_data.get("approximate_date")
            approximate_time = form.cleaned_data.get("approximate_time")
            if approximate_date:
                claim_request.approximate_date = approximate_date
                claim_request.occurred_at = timezone.make_aware(
                    datetime.combine(approximate_date, approximate_time or datetime.min.time())
                ) if approximate_time else None
            claim_request.save()
            StatusHistory.objects.create(
                claim_request=claim_request,
                status=ClaimRequest.Status.SUBMITTED,
                changed_by=request.user,
            )
            upload = form.cleaned_data.get("photo_or_video")
            if upload:
                claim_media = ClaimMedia.objects.create(
                    request=claim_request,
                    file=upload,
                    ai_check_status="unavailable",
                    ai_check_detail="No dedicated AI-image-generation detector is configured. This is not proof that the image is real or AI-generated.",
                    license_status="unknown",
                    license_detail="License status unknown; rights need confirmation.",
                )
                claim_media.sha256_checksum = file_sha256(claim_media.file.path)
                dam = get_dam_service().lookup(
                    asset_id=claim_media.asset_id,
                    checksum=claim_media.sha256_checksum,
                    target_region=claim_media.permitted_region,
                )
                if dam["status"] != "unknown":
                    claim_media.license_status = dam["status"]
                    claim_media.permitted_region = dam["permitted_regions"]
                    claim_media.license_expiry = dam.get("expiry")
                    claim_media.license_detail = dam["detail"]
                    claim_media.license_provider_confirmed = dam["provider_confirmed"]
                claim_media.save(update_fields=[
                    "sha256_checksum",
                    "permitted_region",
                    "license_expiry",
                    "license_status",
                    "license_detail",
                    "license_provider_confirmed",
                ])
            completed, assessment_message = run_claim_assessment(claim_request)
            if completed:
                messages.success(request, "Claim saved. " + claim_request.ai_assessment_outcome)
            else:
                messages.warning(request, "Claim saved. " + assessment_message)
            return redirect("claim_detail", pk=claim_request.pk)
    else:
        form = ClaimForm()
    return render(request, "news/verify_claim.html", {"form": form})


@login_required
def report_detail(request, pk):
    report = get_object_or_404(Report.objects.select_related("submitter", "verifier").prefetch_related("evidence", "media", "history"), pk=pk)
    if report.status == Report.Status.WITHDRAWN and not (
        request.user == report.submitter or is_verifier(request.user)
    ):
        raise PermissionDenied
    if report.status == Report.Status.DRAFT and not (
        request.user.is_authenticated and (request.user == report.submitter or is_verifier(request.user))
    ):
        raise PermissionDenied
    return render(request, "news/report_detail.html", {"report": report})


@login_required
def claim_detail(request, pk):
    claim_request = get_object_or_404(
        ClaimRequest.objects.select_related("submitter", "verifier").prefetch_related("evidence", "media", "history"),
        pk=pk,
    )
    if claim_request.submitter != request.user and not is_verifier(request.user):
        raise PermissionDenied
    return render(request, "news/claim_detail.html", {"claim_request": claim_request})


@login_required
def retry_claim_assessment(request, pk):
    claim_request = get_object_or_404(ClaimRequest, pk=pk)
    if claim_request.submitter != request.user and not is_verifier(request.user):
        raise PermissionDenied
    if request.method == "POST":
        completed, message = run_claim_assessment(claim_request)
        if completed:
            messages.success(request, claim_request.ai_assessment_outcome)
        else:
            messages.warning(request, "Demo classifier remains unavailable or needs review. " + message)
    return redirect("claim_detail", pk=claim_request.pk)


@login_required
def review_queue(request):
    if not is_verifier(request.user):
        raise PermissionDenied
    reports = Report.objects.filter(status__in=[
        Report.Status.SUBMITTED,
        Report.Status.UNDER_REVIEW,
        Report.Status.CHANGES,
    ], source_type=Report.SourceType.CLAIM)
    claims = ClaimRequest.objects.filter(status__in=[ClaimRequest.Status.SUBMITTED, ClaimRequest.Status.UNDER_REVIEW])
    alerts = Alert.objects.filter(recipient=request.user, is_read=False)
    today = timezone.now().date()
    expiring = []
    expired = []
    for media in UploadedMedia.objects.filter(report__is_published=True, license_expiry__isnull=False):
        if media.license_expiry < today:
            expired.append(media)
        elif media.license_expiry <= today + timedelta(days=7):
            expiring.append(media)
    return render(request, "news/review_queue.html", {
        "reports": reports,
        "claims": claims,
        "alerts": alerts,
        "expiring": expiring,
        "expired": expired,
    })


@login_required
def review_report(request, pk):
    if not is_verifier(request.user):
        raise PermissionDenied
    report = get_object_or_404(Report, pk=pk)
    if report.source_type == Report.SourceType.ARTICLE:
        raise PermissionDenied
    evidence_form = EvidenceForm()
    review_form = ReviewForm(initial={"status": report.status if report.status in {"under_review", "changes", "rejected", "verified", "false", "unable"} else "under_review",
                                     "explanation": report.verifier_explanation})

    if request.method == "POST":
        if "add_evidence" in request.POST:
            evidence_form = EvidenceForm(request.POST)
            if evidence_form.is_valid():
                evidence = evidence_form.save(commit=False)
                evidence.report = report
                evidence.added_by = request.user
                evidence.save()
                messages.success(request, "Evidence source added.")
                return redirect("review_report", pk=report.pk)
        else:
            review_form = ReviewForm(request.POST)
            if review_form.is_valid():
                old_status = report.status
                new_status = review_form.cleaned_data["status"]
                explanation = review_form.cleaned_data["explanation"].strip()
                if new_status == Report.Status.VERIFIED and report.source_type == Report.SourceType.ARTICLE:
                    block_reason = license_publish_error(report)
                    if block_reason:
                        review_form.add_error(None, block_reason)
                        return render(request, "news/review_report.html", {
                            "report": report,
                            "evidence_form": evidence_form,
                            "review_form": review_form,
                        })
                report.status = new_status
                if new_status in {"verified", "false", "unable"}:
                    report.verifier = request.user
                    report.verifier_explanation = explanation
                    report.decided_at = timezone.now()
                    if report.source_type == Report.SourceType.ARTICLE and new_status == Report.Status.VERIFIED:
                        report.is_published = True
                        report.published_at = timezone.now()
                        if report.is_breaking:
                            for reader in User.objects.filter(is_active=True):
                                Alert.objects.create(
                                    recipient=reader,
                                    alert_type=Alert.Type.BREAKING,
                                    title="Breaking news",
                                    message=report.headline,
                                    report=report,
                                )
                        today = timezone.now().date()
                        for media in report.media.all():
                            if media.license_expiry and media.license_expiry <= today + timedelta(days=7):
                                create_alerts_for_verifiers(
                                    report,
                                    Alert.Type.LICENSE_EXPIRING,
                                    "Photo license expiring soon",
                                    f"{media.file.name} expires on {media.license_expiry}.",
                                )
                elif new_status in {Report.Status.CHANGES, Report.Status.REJECTED}:
                    report.verifier = request.user
                    report.verifier_explanation = explanation
                    report.decided_at = timezone.now()
                elif new_status == "under_review":
                    if not report.verifier:
                        report.verifier = request.user
                report.save()
                if old_status != new_status:
                    StatusHistory.objects.create(report=report, status=new_status, changed_by=request.user)
                messages.success(request, "Review updated.")
                return redirect("review_report", pk=report.pk)

    return render(request, "news/review_report.html", {
        "report": report,
        "evidence_form": evidence_form,
        "review_form": review_form,
    })


@login_required
def review_claim(request, pk):
    if not is_verifier(request.user):
        raise PermissionDenied
    claim_request = get_object_or_404(ClaimRequest, pk=pk)
    evidence_form = EvidenceForm()
    review_form = ReviewForm(initial={
        "status": claim_request.status if claim_request.status in {"under_review", "verified", "false", "unable"} else "under_review",
        "explanation": claim_request.verifier_explanation,
    })
    review_form.fields["status"].choices = [
        ("under_review", "Under Review"),
        ("verified", "Verified"),
        ("false", "False or Misleading"),
        ("unable", "Unable to Confirm"),
    ]

    if request.method == "POST":
        if "add_evidence" in request.POST:
            evidence_form = EvidenceForm(request.POST)
            if evidence_form.is_valid():
                evidence = evidence_form.save(commit=False)
                evidence.claim_request = claim_request
                evidence.added_by = request.user
                evidence.save()
                messages.success(request, "Evidence source added.")
                return redirect("review_claim", pk=claim_request.pk)
        else:
            review_form = ReviewForm(request.POST)
            review_form.fields["status"].choices = [
                ("under_review", "Under Review"),
                ("verified", "Verified"),
                ("false", "False or Misleading"),
                ("unable", "Unable to Confirm"),
            ]
            if review_form.is_valid():
                old_status = claim_request.status
                new_status = review_form.cleaned_data["status"]
                explanation = review_form.cleaned_data["explanation"].strip()
                claim_request.status = new_status
                if new_status in {"verified", "false", "unable"}:
                    claim_request.verifier = request.user
                    claim_request.verifier_explanation = explanation
                    claim_request.decided_at = timezone.now()
                elif new_status == "under_review" and not claim_request.verifier:
                    claim_request.verifier = request.user
                claim_request.save()
                if old_status != new_status:
                    StatusHistory.objects.create(
                        claim_request=claim_request,
                        status=new_status,
                        changed_by=request.user,
                    )
                messages.success(request, "Claim review updated.")
                return redirect("review_claim", pk=claim_request.pk)

    return render(request, "news/review_claim.html", {
        "claim_request": claim_request,
        "evidence_form": evidence_form,
        "review_form": review_form,
    })
