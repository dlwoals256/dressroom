from django.db import migrations, models
from django.db.models import Count


def count_successes(apps, schema_editor):
    db = schema_editor.connection.alias
    users = apps.get_model('users', 'CustomUser').objects.using(db)
    requests = apps.get_model('generations', 'GenerationRequest').objects.using(db)
    # Preserve prior claims even when the original shop was deleted.
    users.filter(generation_claimed=True).update(generation_count=1)
    totals = requests.filter(status='success', requested_by_id__isnull=False).values(
        'requested_by_id'
    ).annotate(total=Count('pk'))
    for row in totals.iterator():
        users.filter(pk=row['requested_by_id']).update(generation_count=row['total'])


def restore_claims(apps, schema_editor):
    users = apps.get_model('users', 'CustomUser').objects.using(schema_editor.connection.alias)
    users.filter(generation_count__gt=0).update(generation_claimed=True)


class Migration(migrations.Migration):
    dependencies = [('users', '0002_generation_claimed')]
    operations = [
        migrations.AddField('customuser', 'generation_count', models.PositiveIntegerField(default=0)),
        migrations.AddField('customuser', 'generation_in_progress', models.BooleanField(default=False)),
        migrations.RunPython(count_successes, restore_claims),
        migrations.RemoveField('customuser', 'generation_claimed'),
    ]
