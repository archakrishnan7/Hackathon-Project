from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("news", "0004_truthly_safety_features"),
    ]

    operations = [
        migrations.AddField(
            model_name="claimrequest",
            name="ai_assessment_outcome",
            field=models.CharField(blank=True, max_length=50),
        ),
        migrations.AddField(
            model_name="claimrequest",
            name="ai_assessment_explanation",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="claimrequest",
            name="ai_assessment_citations",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="claimrequest",
            name="ai_assessment_checked_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="claimrequest",
            name="ai_assessment_error",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="claimmedia",
            name="ai_check_status",
            field=models.CharField(default="unavailable", max_length=30),
        ),
        migrations.AddField(
            model_name="claimmedia",
            name="ai_check_detail",
            field=models.TextField(blank=True),
        ),
    ]
