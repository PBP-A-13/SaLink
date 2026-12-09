from django.db import migrations
from django.contrib.auth.hashers import make_password


def sync_team_passwords(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    accounts = {
        'keizora': 'salink1234',
        'hadyasalha': 'salink1234',
        'hasbi_cs': 'salink1234',
        'bagas_m': 'salink1234',
    }
    for username, raw_password in accounts.items():
        hashed = make_password(raw_password)
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'email': f'{username}@ui.ac.id',
                'password': hashed,
                'is_active': True,
            },
        )
        if not created:
            user.password = hashed
            user.is_active = True
            user.save()


class Migration(migrations.Migration):

    dependencies = [
        ('user_page', '0003_sync_user_passwords'),
    ]

    operations = [
        migrations.RunPython(sync_team_passwords, migrations.RunPython.noop),
    ]
