# Generated for the Hackathon Project
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import news.models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Report",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("headline", models.CharField(max_length=180)),
                ("description", models.TextField()),
                ("category", models.CharField(choices=[("health", "Health"), ("politics", "Politics"), ("weather", "Weather"), ("technology", "Technology"), ("crime", "Crime"), ("other", "Other")], max_length=20)),
                ("location", models.CharField(max_length=150)),
                ("occurred_at", models.DateTimeField()),
                ("source_link", models.URLField(max_length=500)),
                ("status", models.CharField(choices=[("submitted", "Submitted"), ("under_review", "Under Review"), ("verified", "Verified"), ("false", "False or Misleading"), ("unable", "Unable to Confirm")], default="submitted", max_length=20)),
                ("verifier_explanation", models.TextField(blank=True)),
                ("decided_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("submitter", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reports", to=settings.AUTH_USER_MODEL)),
                ("verifier", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="verified_reports", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="StatusHistory",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("submitted", "Submitted"), ("under_review", "Under Review"), ("verified", "Verified"), ("false", "False or Misleading"), ("unable", "Unable to Confirm")], max_length=20)),
                ("note", models.CharField(blank=True, max_length=300)),
                ("changed_at", models.DateTimeField(auto_now_add=True)),
                ("changed_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
                ("report", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="history", to="news.report")),
            ],
            options={"ordering": ["changed_at"]},
        ),
        migrations.CreateModel(
            name="UploadedMedia",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("file", models.FileField(upload_to="reports/%Y/%m/", validators=[news.models.validate_media])),
                ("uploaded_at", models.DateTimeField(auto_now_add=True)),
                ("report", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="media", to="news.report")),
            ],
        ),
        migrations.CreateModel(
            name="Evidence",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=180)),
                ("url", models.URLField(max_length=500)),
                ("notes", models.TextField(blank=True)),
                ("stance", models.CharField(choices=[("supports", "Supports"), ("contradicts", "Contradicts"), ("context", "Provides Context")], max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("added_by", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
                ("report", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="evidence", to="news.report")),
            ],
        ),
    ]
