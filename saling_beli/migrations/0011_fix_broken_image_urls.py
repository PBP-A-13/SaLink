import sys
from django.db import migrations


CATEGORY_IMAGES = {
    'FURNITURE': 'https://images.unsplash.com/photo-1555041469-a586c61ea9bc?w=500&q=80',
    'ELECTRONICS': 'https://images.unsplash.com/photo-1518770660439-4636190af475?w=500&q=80',
    'BOOKS': 'https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?w=500&q=80',
    'CLOTHING': 'https://images.unsplash.com/photo-1523381210434-271e8be1f52b?w=500&q=80',
    'KITCHEN': 'https://images.unsplash.com/photo-1556910103-1c02745aae4d?w=500&q=80',
    'OTHER': 'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=500&q=80',
}


def fix_broken_images(apps, schema_editor):
    db_name = str(schema_editor.connection.settings_dict.get('NAME', ''))
    if 'test' in sys.argv or db_name.startswith('test_') or ':memory:' in db_name:
        return

    ItemListing = apps.get_model('saling_beli', 'ItemListing')
    for item in ItemListing.objects.all():
        if not item.image_url or 'susercontent.com' in item.image_url:
            item.image_url = CATEGORY_IMAGES.get(item.category, CATEGORY_IMAGES['OTHER'])
            item.save(update_fields=['image_url'])


class Migration(migrations.Migration):

    dependencies = [
        ('saling_beli', '0010_seed_50_items'),
    ]

    operations = [
        migrations.RunPython(fix_broken_images, migrations.RunPython.noop),
    ]
