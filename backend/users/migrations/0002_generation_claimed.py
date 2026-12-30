from django.db import migrations, models


def mark_previous_successes(apps, schema_editor):
    db = schema_editor.connection.alias
    successes = apps.get_model('generations', 'GenerationRequest').objects.using(db).filter(
        status='success', requested_by_id__isnull=False
    )
    apps.get_model('users', 'CustomUser').objects.using(db).filter(
        pk__in=successes.values('requested_by_id')
    ).update(generation_claimed=True)


class Migration(migrations.Migration):
    dependencies = [('users', '0001_initial'), ('generations', '0001_initial')]
    operations = [
        migrations.AddField(
            model_name='customuser',
            name='generation_claimed',
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(mark_previous_successes, migrations.RunPython.noop),
    ]
