from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers

from .models import (
    RideBooking,
    RideChatMessage,
    RideConversation,
    RideOffer,
    RideRequest,
    RideSchedule,
    Vehicle,
)


class VehicleSerializer(serializers.ModelSerializer):
    owner = serializers.CharField(source='owner.username', read_only=True)
    capacity = serializers.IntegerField(min_value=1)

    class Meta:
        model = Vehicle
        fields = [
            'id',
            'owner',
            'vehicle_type',
            'brand',
            'model',
            'license_plate',
            'capacity',
            'is_active',
        ]
        read_only_fields = ['id', 'owner']

    def validate(self, attrs):
        vehicle_type = attrs.get(
            'vehicle_type',
            getattr(self.instance, 'vehicle_type', None),
        )
        capacity = attrs.get('capacity', getattr(self.instance, 'capacity', 1))
        max_capacity = {'motor': 2, 'mobil': 8}.get(vehicle_type)
        if max_capacity is not None and capacity > max_capacity:
            raise serializers.ValidationError({
                'capacity': f'Kapasitas {vehicle_type} maksimal {max_capacity} orang.'
            })
        return attrs


class VehicleSummarySerializer(serializers.ModelSerializer):
    owner = serializers.CharField(source='owner.username', read_only=True)

    class Meta:
        model = Vehicle
        fields = ['id', 'owner', 'vehicle_type', 'brand', 'model', 'capacity']
        read_only_fields = fields


class RideOfferSerializer(serializers.ModelSerializer):
    driver = serializers.CharField(source='driver.username', read_only=True)
    vehicle_details = VehicleSummarySerializer(source='vehicle', read_only=True)

    class Meta:
        model = RideOffer
        fields = [
            'id',
            'driver',
            'vehicle',
            'vehicle_details',
            'created_at',
            'is_active',
        ]
        read_only_fields = ['id', 'driver', 'created_at']

    def validate_vehicle(self, vehicle):
        request = self.context.get('request')
        if request and vehicle.owner_id != request.user.id:
            raise serializers.ValidationError('Kendaraan harus milik akun Anda.')
        if not vehicle.is_active:
            raise serializers.ValidationError('Kendaraan ini sudah tidak aktif.')
        return vehicle


class RideScheduleSerializer(serializers.ModelSerializer):
    driver = serializers.CharField(
        source='ride_offer.driver.username',
        read_only=True,
    )
    vehicle = VehicleSummarySerializer(source='ride_offer.vehicle', read_only=True)
    available_seats = serializers.SerializerMethodField()
    total_seats = serializers.IntegerField(min_value=1)

    class Meta:
        model = RideSchedule
        fields = [
            'id',
            'ride_offer',
            'driver',
            'vehicle',
            'date',
            'departure_time',
            'origin',
            'destination',
            'origin_latitude',
            'origin_longitude',
            'destination_latitude',
            'destination_longitude',
            'available_seats',
            'total_seats',
            'price',
            'is_active',
        ]
        read_only_fields = ['id', 'available_seats']

    def get_available_seats(self, obj):
        booked = obj.bookings.filter(
            ride_date=obj.date,
        ).exclude(status='cancelled').aggregate(total=Sum('seats'))['total'] or 0
        return max(0, obj.total_seats - booked)

    def validate(self, attrs):
        ride_offer = attrs.get(
            'ride_offer',
            getattr(self.instance, 'ride_offer', None),
        )
        departure_date = attrs.get('date', getattr(self.instance, 'date', None))
        origin = attrs.get('origin', getattr(self.instance, 'origin', ''))
        destination = attrs.get(
            'destination',
            getattr(self.instance, 'destination', ''),
        )
        total_seats = attrs.get(
            'total_seats',
            getattr(self.instance, 'total_seats', 1),
        )
        price = attrs.get('price', getattr(self.instance, 'price', 0))
        errors = {}

        if departure_date and departure_date < timezone.localdate():
            errors['date'] = 'Tanggal jadwal tidak boleh sebelum hari ini.'
        if origin and destination and origin.strip().casefold() == destination.strip().casefold():
            errors['destination'] = 'Tujuan tidak boleh sama dengan asal.'
        if ride_offer:
            vehicle = ride_offer.vehicle
            if total_seats > vehicle.capacity:
                errors['total_seats'] = 'Jumlah kursi melebihi kapasitas kendaraan.'
            allowed_prices = {'motor': (0, 5000), 'mobil': (0, 7000)}
            if price not in allowed_prices.get(vehicle.vehicle_type, ()):
                errors['price'] = 'Harga tidak sesuai dengan jenis kendaraan.'

        if errors:
            raise serializers.ValidationError(errors)
        return attrs


class RideRequestSerializer(serializers.ModelSerializer):
    passenger = serializers.CharField(source='passenger.username', read_only=True)

    class Meta:
        model = RideRequest
        fields = [
            'id',
            'passenger',
            'date',
            'requested_time',
            'origin',
            'destination',
            'origin_latitude',
            'origin_longitude',
            'destination_latitude',
            'destination_longitude',
            'status',
            'created_at',
        ]
        read_only_fields = ['id', 'passenger', 'status', 'created_at']

    def validate(self, attrs):
        departure_date = attrs.get('date')
        origin = attrs.get('origin', '').strip()
        destination = attrs.get('destination', '').strip()
        errors = {}
        if departure_date and departure_date < timezone.localdate():
            errors['date'] = 'Tanggal perjalanan tidak boleh sebelum hari ini.'
        if origin and destination and origin.casefold() == destination.casefold():
            errors['destination'] = 'Tujuan tidak boleh sama dengan asal.'
        if errors:
            raise serializers.ValidationError(errors)
        return attrs


class RideBookingSerializer(serializers.ModelSerializer):
    passenger = serializers.CharField(source='passenger.username', read_only=True)
    seats = serializers.IntegerField(min_value=1)
    ride_schedule_id = serializers.PrimaryKeyRelatedField(
        source='ride_schedule',
        queryset=RideSchedule.objects.all(),
        write_only=True,
    )
    ride_schedule = RideScheduleSerializer(read_only=True)

    class Meta:
        model = RideBooking
        fields = [
            'id',
            'ride_schedule',
            'ride_schedule_id',
            'ride_date',
            'passenger',
            'seats',
            'status',
            'booked_at',
        ]
        read_only_fields = ['id', 'passenger', 'status', 'booked_at']

    def validate(self, attrs):
        schedule = attrs.get(
            'ride_schedule',
            getattr(self.instance, 'ride_schedule', None),
        )
        seats = attrs.get('seats', getattr(self.instance, 'seats', 1))
        errors = {}
        if schedule and seats > schedule.total_seats:
            errors['seats'] = 'Jumlah kursi melebihi kapasitas perjalanan.'
        if errors:
            raise serializers.ValidationError(errors)
        return attrs


class RideConversationSerializer(serializers.ModelSerializer):
    passenger = serializers.CharField(source='passenger.username', read_only=True)
    driver = serializers.CharField(
        source='ride_schedule.ride_offer.driver.username',
        read_only=True,
    )

    class Meta:
        model = RideConversation
        fields = [
            'id',
            'ride_schedule',
            'passenger',
            'driver',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class RideChatMessageSerializer(serializers.ModelSerializer):
    sender = serializers.CharField(source='sender.username', read_only=True)

    class Meta:
        model = RideChatMessage
        fields = [
            'id',
            'conversation',
            'sender',
            'message',
            'created_at',
            'is_read',
        ]
        read_only_fields = ['id', 'sender', 'created_at', 'is_read']

    def validate_message(self, message):
        if not message.strip():
            raise serializers.ValidationError('Pesan tidak boleh kosong.')
        return message.strip()
