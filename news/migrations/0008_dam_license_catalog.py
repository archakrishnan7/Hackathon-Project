from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("news", "0007_claim_assessment_status"),
    ]

    operations = [
        migrations.CreateModel(
            name="DamLicenseRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("asset_id", models.CharField(max_length=150, unique=True)),
                ("sha256_checksum", models.CharField(blank=True, max_length=64)),
                ("rights_holder", models.CharField(max_length=250)),
                ("license_reference", models.CharField(blank=True, max_length=250)),
                ("expiry_date", models.DateField(blank=True, null=True)),
                ("permitted_regions", models.CharField(blank=True, max_length=300)),
                ("provider_confirmed", models.BooleanField(default=True)),
                ("active", models.BooleanField(default=True)),
                ("revoked", models.BooleanField(default=False)),
                ("demo_record", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ["asset_id"]},
        ),
        migrations.AddField(model_name="uploadedmedia", name="asset_id", field=models.CharField(blank=True, max_length=150)),
        migrations.AddField(model_name="uploadedmedia", name="sha256_checksum", field=models.CharField(blank=True, max_length=64)),
        migrations.AddField(model_name="claimmedia", name="sha256_checksum", field=models.CharField(blank=True, max_length=64)),
        migrations.AddField(model_name="claimrequest", name="ai_media_assessment", field=models.TextField(blank=True)),
        migrations.AddField(model_name="claimrequest", name="ai_media_status", field=models.CharField(blank=True, default="unavailable", max_length=30)),
    ]
