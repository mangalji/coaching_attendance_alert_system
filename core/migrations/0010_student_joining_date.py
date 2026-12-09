from django.db import migrations, models
from django.utils import timezone

class Migration(migrations.Migration):
    dependencies = [("core", "0009_collapse_duplicate_institutes")]
    operations = [
        migrations.AddField(model_name="student", name="joining_date", field=models.DateField(null=True, blank=True)),
        migrations.AlterField(model_name="student", name="joining_date", field=models.DateField(null=True, blank=True, default=timezone.localdate)),
    ]
