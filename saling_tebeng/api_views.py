from django.db import transaction
from django.db.models import Q
from django.urls import reverse
from django.utils.dateparse import parse_date
from django.utils import timezone
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from saling_beli.models import UserNotification

from .models import (
    RideBooking,
    RideChatMessage,
    RideConversation,
    RideOffer,
    RideRequest,
    RideSchedule,
    Vehicle,
)
from .serializers import (
    RideBookingSerializer,
    RideChatMessageSerializer,
    RideConversationSerializer,
    RideOfferSerializer,
    RideRequestSerializer,
    RideScheduleSerializer,
    VehicleSerializer,
)
from .views import _create_booking


class IsOwnerOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        if isinstance(obj, Vehicle):
            return obj.owner_id == request.user.id
        if isinstance(obj, RideOffer):
            return obj.driver_id == request.user.id
        if isinstance(obj, RideSchedule):
            return obj.ride_offer.driver_id == request.user.id
        return False


class VehicleViewSet(viewsets.ModelViewSet):
    serializer_class = VehicleSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        return Vehicle.objects.select_related('owner').filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def destroy(self, request, *args, **kwargs):
        vehicle = self.get_object()
        vehicle.is_active = False
        vehicle.save(update_fields=['is_active'])
        return Response(status=status.HTTP_204_NO_CONTENT)


class RideOfferViewSet(viewsets.ModelViewSet):
    serializer_class = RideOfferSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def get_queryset(self):
        queryset = RideOffer.objects.select_related('driver', 'vehicle')
        if self.request.user.is_authenticated:
            return queryset.filter(Q(is_active=True) | Q(driver=self.request.user))
        return queryset.filter(is_active=True)

    def perform_create(self, serializer):
        serializer.save(driver=self.request.user)

    def destroy(self, request, *args, **kwargs):
        offer = self.get_object()
        with transaction.atomic():
            offer.is_active = False
            offer.save(update_fields=['is_active'])
            schedules = offer.schedules.all()
            schedules.update(is_active=False)
            RideBooking.objects.filter(
                ride_schedule__in=schedules,
            ).exclude(status='completed').update(status='cancelled')
        return Response(status=status.HTTP_204_NO_CONTENT)


class RideScheduleViewSet(viewsets.ModelViewSet):
    serializer_class = RideScheduleSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def get_queryset(self):
        queryset = RideSchedule.objects.select_related(
            'ride_offer__driver',
            'ride_offer__vehicle',
        )
        if self.request.user.is_authenticated:
            queryset = queryset.filter(
                Q(is_active=True, ride_offer__is_active=True)
                | Q(ride_offer__driver=self.request.user)
            )
        else:
            queryset = queryset.filter(is_active=True, ride_offer__is_active=True)

        origin = self.request.query_params.get('origin')
        destination = self.request.query_params.get('destination')
        ride_date = self.request.query_params.get('date')
        if origin:
            queryset = queryset.filter(origin__icontains=origin.strip())
        if destination:
            queryset = queryset.filter(destination__icontains=destination.strip())
        if ride_date:
            parsed_date = parse_date(ride_date)
            if parsed_date is None:
                raise ValidationError({
                    'date': 'Format tanggal tidak valid (YYYY-MM-DD).'
                })
            queryset = queryset.filter(date=parsed_date)
        return queryset.order_by('date', 'departure_time', 'id')

    def perform_create(self, serializer):
        offer = serializer.validated_data['ride_offer']
        if offer.driver_id != self.request.user.id:
            raise PermissionDenied('Tawaran harus milik akun Anda.')
        serializer.save()

    def perform_update(self, serializer):
        offer = serializer.validated_data.get(
            'ride_offer',
            serializer.instance.ride_offer,
        )
        if offer.driver_id != self.request.user.id:
            raise PermissionDenied('Tawaran harus milik akun Anda.')
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        schedule = self.get_object()
        with transaction.atomic():
            schedule.is_active = False
            schedule.save(update_fields=['is_active'])
            schedule.bookings.exclude(status='completed').update(status='cancelled')
        return Response(status=status.HTTP_204_NO_CONTENT)


class RideRequestViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = RideRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return RideRequest.objects.filter(
            passenger=self.request.user,
        ).order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(passenger=self.request.user)


class RideBookingViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = RideBookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return RideBooking.objects.filter(
            Q(passenger=self.request.user)
            | Q(ride_schedule__ride_offer__driver=self.request.user)
        ).select_related(
            'passenger',
            'ride_schedule__ride_offer__driver',
            'ride_schedule__ride_offer__vehicle',
        ).order_by('-booked_at')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        schedule = serializer.validated_data['ride_schedule']
        ride_date = serializer.validated_data['ride_date']
        seats = serializer.validated_data.get('seats', 1)

        booking, error = _create_booking(
            request.user,
            schedule.pk,
            ride_date,
            seats,
        )
        if error:
            return Response(
                {'detail': error},
                status=status.HTTP_400_BAD_REQUEST,
            )
        output = self.get_serializer(booking)
        return Response(output.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        booking = self.get_object()
        if booking.passenger_id != request.user.id:
            raise PermissionDenied('Hanya penumpang yang dapat membatalkan booking.')
        if booking.status not in ('pending', 'confirmed'):
            return Response(
                {'detail': 'Booking ini sudah tidak bisa dibatalkan.'},
                status=status.HTTP_409_CONFLICT,
            )
        booking.status = 'cancelled'
        booking.save(update_fields=['status'])
        return Response(self.get_serializer(booking).data)


class RideConversationViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = RideConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return RideConversation.objects.filter(
            Q(passenger=self.request.user)
            | Q(ride_schedule__ride_offer__driver=self.request.user)
        ).select_related(
            'passenger',
            'ride_schedule__ride_offer__driver',
        ).order_by('-updated_at')


class RideChatMessageViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = RideChatMessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = RideChatMessage.objects.filter(
            Q(conversation__passenger=self.request.user)
            | Q(conversation__ride_schedule__ride_offer__driver=self.request.user)
        ).select_related('sender', 'conversation')
        conversation_id = self.request.query_params.get('conversation')
        if conversation_id:
            queryset = queryset.filter(conversation_id=conversation_id)
        return queryset

    def perform_create(self, serializer):
        conversation = serializer.validated_data['conversation']
        if (
            conversation.passenger_id != self.request.user.id
            and conversation.ride_schedule.ride_offer.driver_id != self.request.user.id
        ):
            raise PermissionDenied('Kamu tidak memiliki akses ke percakapan ini.')

        recipient = (
            conversation.passenger
            if conversation.ride_schedule.ride_offer.driver_id == self.request.user.id
            else conversation.ride_schedule.ride_offer.driver
        )
        with transaction.atomic():
            message = serializer.save(sender=self.request.user)
            RideConversation.objects.filter(pk=conversation.pk).update(
                updated_at=timezone.now(),
            )
            chat_url = reverse(
                'saling_tebeng:ride_chat',
                args=[conversation.ride_schedule_id],
            )
            if recipient.id == conversation.ride_schedule.ride_offer.driver_id:
                chat_url = (
                    f'{chat_url}?peer={conversation.passenger_id}'
                    f'&tanggal={conversation.ride_schedule.date.isoformat()}'
                )
            else:
                chat_url = (
                    f'{chat_url}?tanggal='
                    f'{conversation.ride_schedule.date.isoformat()}'
                )
            UserNotification.objects.create(
                user=recipient,
                title=f'Pesan nebeng dari @{self.request.user.username}',
                message=message.message[:200],
                notification_type=UserNotification.NotifType.CHAT,
                link=chat_url,
            )
