from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("news", "0005_claim_gemini_assessment"),
    ]

    operations = [
        migrations.AddField(model_name="claimrequest", name="approximate_date", field=models.DateField(blank=True, null=True)),
        migrations.AddField(model_name="claimrequest", name="heard_from", field=models.CharField(blank=True, max_length=30)),
        migrations.AddField(model_name="claimrequest", name="heard_from_other", field=models.CharField(blank=True, max_length=150)),
        migrations.AddField(model_name="claimrequest", name="photo_source", field=models.URLField(blank=True, max_length=500)),
        migrations.AddField(model_name="claimrequest", name="asset_id", field=models.CharField(blank=True, max_length=150)),
        migrations.AddField(model_name="claimrequest", name="license_reference", field=models.CharField(blank=True, max_length=250)),
        migrations.AddField(model_name="claimrequest", name="license_region", field=models.CharField(blank=True, max_length=150)),
        migrations.AddField(model_name="claimmedia", name="license_source", field=models.CharField(blank=True, max_length=500)),
        migrations.AddField(model_name="claimmedia", name="asset_id", field=models.CharField(blank=True, max_length=150)),
        migrations.AddField(model_name="claimmedia", name="license_reference", field=models.CharField(blank=True, max_length=250)),
        migrations.AddField(model_name="claimmedia", name="permitted_region", field=models.CharField(blank=True, max_length=150)),
        migrations.AddField(model_name="claimmedia", name="license_status", field=models.CharField(default="unknown", max_length=30)),
        migrations.AddField(model_name="claimmedia", name="license_expiry", field=models.DateField(blank=True, null=True)),
        migrations.AddField(model_name="claimmedia", name="license_detail", field=models.TextField(blank=True)),
        migrations.AddField(model_name="claimmedia", name="license_provider_confirmed", field=models.BooleanField(default=False)),
    ]
