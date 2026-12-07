import sys
from datetime import time, timedelta

from django.db import migrations
from django.utils import timezone


DRIVER_PROFILES = [
    ('motor', 'Honda', 'Vario', 2),
    ('mobil', 'Toyota', 'Avanza', 4),
    ('motor', 'Yamaha', 'NMAX', 2),
    ('mobil', 'Honda', 'Brio', 5),
    ('motor', 'Honda', 'Beat', 2),
    ('mobil', 'Daihatsu', 'Ayla', 6),
    ('motor', 'Suzuki', 'Nex', 2),
    ('mobil', 'Suzuki', 'Ertiga', 7),
    ('motor', 'Yamaha', 'Mio', 2),
    ('mobil', 'Toyota', 'Agya', 8),
]
SEED_USERNAMES = [
    f'seed_nebeng_driver_{driver_number:02d}'
    for driver_number in range(1, 11)
]
SEED_LICENSE_PLATES = [
    f'SEED-{driver_number:02d}'
    for driver_number in range(1, 11)
]
SEED_SCHEDULES = [
    {'driver': 1, 'weekday': 0, 'departure_time': time(8, 0), 'origin': 'Stasiun UI', 'destination': 'Fakultas Teknik', 'price': 0},
    {'driver': 1, 'weekday': 1, 'departure_time': time(10, 0), 'origin': 'Stasiun Pondok Cina', 'destination': 'Perpusat UI', 'price': 0},
    {'driver': 1, 'weekday': 2, 'departure_time': time(12, 0), 'origin': 'Fakultas Teknik', 'destination': 'Kukel', 'price': 0},
    {'driver': 1, 'weekday': 3, 'departure_time': time(14, 0), 'origin': 'Perpusat UI', 'destination': 'Fakultas Ilmu Komputer, Gedung Baru', 'price': 0},
    {'driver': 1, 'weekday': 4, 'departure_time': time(16, 0), 'origin': 'Kutek', 'destination': 'RSUI', 'price': 0},
    {'driver': 2, 'weekday': 0, 'departure_time': time(8, 0), 'origin': 'Balairung', 'destination': 'Stasiun UI', 'price': 7000},
    {'driver': 2, 'weekday': 1, 'departure_time': time(10, 0), 'origin': 'Pusat Kegiatan Mahasiswa', 'destination': 'Fakultas Matematika dan Ilmu Pengetahuan Alam', 'price': 7000},
    {'driver': 2, 'weekday': 2, 'departure_time': time(12, 0), 'origin': 'Fakultas Hukum', 'destination': 'Vokasi', 'price': 7000},
    {'driver': 2, 'weekday': 3, 'departure_time': time(14, 0), 'origin': 'Fakultas Ekonomi dan Bisnis', 'destination': 'Rumpun Ilmu Kesehatan', 'price': 7000},
    {'driver': 2, 'weekday': 4, 'departure_time': time(16, 0), 'origin': 'Fakultas Ilmu Budaya', 'destination': 'Fakultas Psikologi', 'price': 7000},
    {'driver': 3, 'weekday': 0, 'departure_time': time(8, 0), 'origin': 'Stasiun Pondok Cina', 'destination': 'Perpusat UI', 'price': 5000},
    {'driver': 3, 'weekday': 1, 'departure_time': time(10, 0), 'origin': 'Perpusat UI', 'destination': 'Fakultas Ilmu Komputer, Gedung Baru', 'price': 5000},
    {'driver': 3, 'weekday': 2, 'departure_time': time(12, 0), 'origin': 'Balairung', 'destination': 'Stasiun UI', 'price': 5000},
    {'driver': 3, 'weekday': 3, 'departure_time': time(14, 0), 'origin': 'Fakultas Hukum', 'destination': 'Vokasi', 'price': 5000},
    {'driver': 3, 'weekday': 4, 'departure_time': time(16, 0), 'origin': 'Fakultas Ilmu Budaya', 'destination': 'Fakultas Psikologi', 'price': 5000},
    {'driver': 4, 'weekday': 0, 'departure_time': time(8, 0), 'origin': 'Stasiun UI', 'destination': 'Fakultas Teknik', 'price': 0},
    {'driver': 4, 'weekday': 1, 'departure_time': time(10, 0), 'origin': 'Fakultas Teknik', 'destination': 'Kukel', 'price': 0},
    {'driver': 4, 'weekday': 2, 'departure_time': time(12, 0), 'origin': 'Kutek', 'destination': 'RSUI', 'price': 0},
    {'driver': 4, 'weekday': 3, 'departure_time': time(14, 0), 'origin': 'Pusat Kegiatan Mahasiswa', 'destination': 'Fakultas Matematika dan Ilmu Pengetahuan Alam', 'price': 0},
    {'driver': 4, 'weekday': 4, 'departure_time': time(16, 0), 'origin': 'Fakultas Ekonomi dan Bisnis', 'destination': 'Rumpun Ilmu Kesehatan', 'price': 0},
    {'driver': 5, 'weekday': 0, 'departure_time': time(8, 0), 'origin': 'Fakultas Hukum', 'destination': 'Vokasi', 'price': 5000},
    {'driver': 5, 'weekday': 1, 'departure_time': time(10, 0), 'origin': 'Stasiun UI', 'destination': 'Fakultas Teknik', 'price': 5000},
    {'driver': 5, 'weekday': 2, 'departure_time': time(12, 0), 'origin': 'Fakultas Ilmu Budaya', 'destination': 'Fakultas Psikologi', 'price': 5000},
    {'driver': 5, 'weekday': 3, 'departure_time': time(14, 0), 'origin': 'Stasiun Pondok Cina', 'destination': 'Perpusat UI', 'price': 5000},
    {'driver': 5, 'weekday': 4, 'departure_time': time(16, 0), 'origin': 'Pusat Kegiatan Mahasiswa', 'destination': 'Fakultas Matematika dan Ilmu Pengetahuan Alam', 'price': 5000},
    {'driver': 6, 'weekday': 0, 'departure_time': time(8, 0), 'origin': 'Fakultas Teknik', 'destination': 'Kukel', 'price': 7000},
    {'driver': 6, 'weekday': 1, 'departure_time': time(10, 0), 'origin': 'Fakultas Ilmu Budaya', 'destination': 'Fakultas Psikologi', 'price': 7000},
    {'driver': 6, 'weekday': 2, 'departure_time': time(12, 0), 'origin': 'Perpusat UI', 'destination': 'Fakultas Ilmu Komputer, Gedung Baru', 'price': 7000},
    {'driver': 6, 'weekday': 3, 'departure_time': time(14, 0), 'origin': 'Fakultas Ekonomi dan Bisnis', 'destination': 'Rumpun Ilmu Kesehatan', 'price': 7000},
    {'driver': 6, 'weekday': 4, 'departure_time': time(16, 0), 'origin': 'Kutek', 'destination': 'RSUI', 'price': 7000},
    {'driver': 7, 'weekday': 0, 'departure_time': time(8, 0), 'origin': 'Fakultas Ilmu Budaya', 'destination': 'Fakultas Psikologi', 'price': 0},
    {'driver': 7, 'weekday': 1, 'departure_time': time(10, 0), 'origin': 'Fakultas Hukum', 'destination': 'Vokasi', 'price': 0},
    {'driver': 7, 'weekday': 2, 'departure_time': time(12, 0), 'origin': 'Fakultas Ekonomi dan Bisnis', 'destination': 'Rumpun Ilmu Kesehatan', 'price': 0},
    {'driver': 7, 'weekday': 3, 'departure_time': time(14, 0), 'origin': 'Balairung', 'destination': 'Stasiun UI', 'price': 0},
    {'driver': 7, 'weekday': 4, 'departure_time': time(16, 0), 'origin': 'Fakultas Teknik', 'destination': 'Kukel', 'price': 0},
    {'driver': 8, 'weekday': 0, 'departure_time': time(8, 0), 'origin': 'Kutek', 'destination': 'RSUI', 'price': 7000},
    {'driver': 8, 'weekday': 1, 'departure_time': time(10, 0), 'origin': 'Perpusat UI', 'destination': 'Fakultas Ilmu Komputer, Gedung Baru', 'price': 7000},
    {'driver': 8, 'weekday': 2, 'departure_time': time(12, 0), 'origin': 'Stasiun Pondok Cina', 'destination': 'Perpusat UI', 'price': 7000},
    {'driver': 8, 'weekday': 3, 'departure_time': time(14, 0), 'origin': 'Fakultas Hukum', 'destination': 'Vokasi', 'price': 7000},
    {'driver': 8, 'weekday': 4, 'departure_time': time(16, 0), 'origin': 'Stasiun UI', 'destination': 'Fakultas Teknik', 'price': 7000},
    {'driver': 9, 'weekday': 0, 'departure_time': time(8, 0), 'origin': 'Balairung', 'destination': 'Stasiun UI', 'price': 5000},
    {'driver': 9, 'weekday': 1, 'departure_time': time(10, 0), 'origin': 'Fakultas Ekonomi dan Bisnis', 'destination': 'Rumpun Ilmu Kesehatan', 'price': 5000},
    {'driver': 9, 'weekday': 2, 'departure_time': time(12, 0), 'origin': 'Fakultas Teknik', 'destination': 'Kukel', 'price': 5000},
    {'driver': 9, 'weekday': 3, 'departure_time': time(14, 0), 'origin': 'Kutek', 'destination': 'RSUI', 'price': 5000},
    {'driver': 9, 'weekday': 4, 'departure_time': time(16, 0), 'origin': 'Pusat Kegiatan Mahasiswa', 'destination': 'Fakultas Matematika dan Ilmu Pengetahuan Alam', 'price': 5000},
    {'driver': 10, 'weekday': 0, 'departure_time': time(8, 0), 'origin': 'Fakultas Ilmu Budaya', 'destination': 'Fakultas Psikologi', 'price': 0},
    {'driver': 10, 'weekday': 1, 'departure_time': time(10, 0), 'origin': 'Stasiun UI', 'destination': 'Fakultas Teknik', 'price': 0},
    {'driver': 10, 'weekday': 2, 'departure_time': time(12, 0), 'origin': 'Fakultas Hukum', 'destination': 'Vokasi', 'price': 0},
    {'driver': 10, 'weekday': 3, 'departure_time': time(14, 0), 'origin': 'Stasiun Pondok Cina', 'destination': 'Perpusat UI', 'price': 0},
    {'driver': 10, 'weekday': 4, 'departure_time': time(16, 0), 'origin': 'Kutek', 'destination': 'RSUI', 'price': 0},
]


def _skip_for_tests(schema_editor):
    database_name = str(schema_editor.connection.settings_dict.get('NAME', ''))
    return (
        'test' in sys.argv
        or database_name.startswith('test_')
        or ':memory:' in database_name
    )


def _next_weekday(today, weekday):
    days_ahead = (weekday - today.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    return today + timedelta(days=days_ahead)


def seed_schedules(apps, schema_editor):
    if _skip_for_tests(schema_editor):
        return

    database = schema_editor.connection.alias
    User = apps.get_model('auth', 'User')
    Vehicle = apps.get_model('saling_tebeng', 'Vehicle')
    RideOffer = apps.get_model('saling_tebeng', 'RideOffer')
    RideSchedule = apps.get_model('saling_tebeng', 'RideSchedule')
    today = timezone.localdate()

    seeded_offers = {}
    capacities = {}
    for driver_index, username in enumerate(SEED_USERNAMES):
        driver_number = driver_index + 1
        driver, _ = User.objects.using(database).get_or_create(
            username=username,
            defaults={
                'email': f'{username}@example.invalid',
                'first_name': f'Seed Driver {driver_number:02d}',
                'last_name': 'SaLink',
                'password': '!',
                'is_active': True,
            },
        )

        vehicle_type, brand, model, capacity = DRIVER_PROFILES[driver_index]
        vehicle, _ = Vehicle.objects.using(database).update_or_create(
            owner=driver,
            license_plate=SEED_LICENSE_PLATES[driver_index],
            defaults={
                'vehicle_type': vehicle_type,
                'brand': brand,
                'model': model,
                'capacity': capacity,
                'is_active': True,
            },
        )
        offer, _ = RideOffer.objects.using(database).update_or_create(
            driver=driver,
            vehicle=vehicle,
            defaults={'is_active': True},
        )
        seeded_offers[driver_number] = offer
        capacities[driver_number] = capacity

    for data in SEED_SCHEDULES:
        driver_number = data['driver']
        RideSchedule.objects.using(database).update_or_create(
            ride_offer=seeded_offers[driver_number],
            departure_time=data['departure_time'],
            defaults={
                'date': _next_weekday(today, data['weekday']),
                'origin': data['origin'],
                'destination': data['destination'],
                'available_seats': capacities[driver_number],
                'total_seats': capacities[driver_number],
                'price': data['price'],
                'is_active': True,
            },
        )


def reverse_seed_schedules(apps, schema_editor):
    if _skip_for_tests(schema_editor):
        return

    database = schema_editor.connection.alias
    User = apps.get_model('auth', 'User')
    Vehicle = apps.get_model('saling_tebeng', 'Vehicle')
    RideOffer = apps.get_model('saling_tebeng', 'RideOffer')

    RideOffer.objects.using(database).filter(
        driver__username__in=SEED_USERNAMES,
    ).delete()
    Vehicle.objects.using(database).filter(
        owner__username__in=SEED_USERNAMES,
        license_plate__in=SEED_LICENSE_PLATES,
    ).delete()
    User.objects.using(database).filter(
        username__in=SEED_USERNAMES,
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('saling_tebeng', '0004_ride_chat'),
    ]

    operations = [
        migrations.RunPython(seed_schedules, reverse_seed_schedules),
    ]
