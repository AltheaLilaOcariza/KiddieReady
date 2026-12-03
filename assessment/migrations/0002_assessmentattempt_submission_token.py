import uuid
from django.db import migrations, models

def generate_submission_tokens(apps, schema_editor):
    AssessmentAttempt = apps.get_model(
        'assessment',
        'AssessmentAttempt'
    )

    for attempt in AssessmentAttempt.objects.filter(
        submission_token__isnull=True
    ):
        attempt.submission_token = uuid.uuid4()
        attempt.save(update_fields=['submission_token'])

class Migration(migrations.Migration):

    dependencies = [
        ('assessment', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='assessmentattempt',
            name='submission_token',
            field=models.UUIDField(
                null=True,
                editable=False
            ),
        ),

        migrations.RunPython(
            generate_submission_tokens,
            migrations.RunPython.noop
        ),

        migrations.AlterField(
            model_name='assessmentattempt',
            name='submission_token',
            field=models.UUIDField(
                default=uuid.uuid4,
                editable=False,
                unique=True
            ),
        ),
    ]