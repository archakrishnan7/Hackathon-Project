from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import news.models


class Migration(migrations.Migration):
    dependencies = [
        ("news", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(model_name="report", name="article_text", field=models.TextField(blank=True)),
        migrations.AddField(model_name="report", name="is_published", field=models.BooleanField(default=False)),
        migrations.AddField(model_name="report", name="published_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="report", name="source_type", field=models.CharField(choices=[("claim", "Claim or Tip"), ("article", "Submitted Article")], default="claim", max_length=20)),
        migrations.AlterField(model_name="report", name="category", field=models.CharField(choices=[("local", "Local"), ("world", "World"), ("health", "Health"), ("politics", "Politics"), ("science", "Science"), ("weather", "Weather"), ("technology", "Technology"), ("sports", "Sports"), ("crime", "Crime"), ("other", "Other")], max_length=20)),
        migrations.AlterField(model_name="report", name="source_link", field=models.URLField(blank=True, max_length=500)),
        migrations.AlterField(model_name="report", name="status", field=models.CharField(choices=[("draft", "Draft"), ("submitted", "Submitted"), ("under_review", "Under Review"), ("verified", "Verified"), ("false", "False or Misleading"), ("unable", "Unable to Confirm")], default="submitted", max_length=20)),
        migrations.AddField(model_name="uploadedmedia", name="ai_check_status", field=models.CharField(default="unavailable", max_length=30)),
        migrations.AddField(model_name="uploadedmedia", name="ai_check_detail", field=models.TextField(blank=True)),
        migrations.AddField(model_name="uploadedmedia", name="license_source", field=models.URLField(blank=True, max_length=500)),
        migrations.AddField(model_name="uploadedmedia", name="license_expiry", field=models.DateField(blank=True, null=True)),
        migrations.AddField(model_name="uploadedmedia", name="license_status", field=models.CharField(default="unknown", max_length=30)),
        migrations.AddField(model_name="uploadedmedia", name="license_detail", field=models.TextField(blank=True)),
        migrations.AddField(model_name="uploadedmedia", name="license_provider_confirmed", field=models.BooleanField(default=False)),
        migrations.CreateModel(
            name="ClaimRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("claim", models.CharField(blank=True, max_length=500)),
                ("source_link", models.URLField(blank=True, max_length=500)),
                ("context", models.TextField(blank=True)),
                ("location", models.CharField(blank=True, max_length=150)),
                ("occurred_at", models.DateTimeField(blank=True, null=True)),
                ("status", models.CharField(choices=[("submitted", "Submitted"), ("under_review", "Under Review"), ("verified", "Verified"), ("false", "False or Misleading"), ("unable", "Unable to Confirm")], default="submitted", max_length=20)),
                ("verifier_explanation", models.TextField(blank=True)),
                ("decided_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("submitter", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="claim_requests", to=settings.AUTH_USER_MODEL)),
                ("verifier", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="verified_claims", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-updated_at"]},
        ),
        migrations.CreateModel(
            name="ClaimMedia",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("file", models.FileField(upload_to="claims/%Y/%m/", validators=[news.models.validate_media])),
                ("uploaded_at", models.DateTimeField(auto_now_add=True)),
                ("request", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="media", to="news.claimrequest")),
            ],
        ),
        migrations.AddField(model_name="evidence", name="claim_request", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="evidence", to="news.claimrequest")),
        migrations.AlterField(model_name="evidence", name="report", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="evidence", to="news.report")),
        migrations.AddField(model_name="statushistory", name="claim_request", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="history", to="news.claimrequest")),
        migrations.AlterField(model_name="statushistory", name="report", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="history", to="news.report")),
    ]
