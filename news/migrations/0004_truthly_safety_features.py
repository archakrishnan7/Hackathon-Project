from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("news", "0003_alter_statushistory_status"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="report",
            name="is_breaking",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="uploadedmedia",
            name="permitted_regions",
            field=models.CharField(blank=True, max_length=300),
        ),
        migrations.AlterField(
            model_name="report",
            name="status",
            field=models.CharField(
                choices=[
                    ("draft", "Draft"), ("submitted", "Submitted"),
                    ("under_review", "Under Review"), ("changes", "Changes Requested"),
                    ("rejected", "Rejected"), ("verified", "Verified"),
                    ("false", "False or Misleading"), ("unable", "Unable to Confirm"),
                ],
                default="submitted",
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="statushistory",
            name="status",
            field=models.CharField(
                choices=[
                    ("draft", "Draft"), ("submitted", "Submitted"),
                    ("under_review", "Under Review"), ("changes", "Changes Requested"),
                    ("rejected", "Rejected"), ("verified", "Verified"),
                    ("false", "False or Misleading"), ("unable", "Unable to Confirm"),
                ],
                max_length=20,
            ),
        ),
        migrations.CreateModel(
            name="Alert",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("alert_type", models.CharField(choices=[("breaking", "Breaking news"), ("license_expiring", "License expiring soon"), ("license_expired", "License expired"), ("region", "Region restricted")], max_length=30)),
                ("title", models.CharField(max_length=180)),
                ("message", models.TextField()),
                ("is_read", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("recipient", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="alerts", to=settings.AUTH_USER_MODEL)),
                ("report", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="alerts", to="news.report")),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
