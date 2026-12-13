from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("news", "0006_claim_request_source_and_license"),
    ]

    operations = [
        migrations.AddField(
            model_name="claimrequest",
            name="ai_assessment_status",
            field=models.CharField(blank=True, default="not_run", max_length=30),
        ),
    ]
