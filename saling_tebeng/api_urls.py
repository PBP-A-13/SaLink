from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import (
    RideBookingViewSet,
    RideChatMessageViewSet,
    RideConversationViewSet,
    RideOfferViewSet,
    RideRequestViewSet,
    RideScheduleViewSet,
    VehicleViewSet,
)

router = DefaultRouter()
router.register(r'vehicles', VehicleViewSet, basename='api-vehicle')
router.register(r'offers', RideOfferViewSet, basename='api-ride-offer')
router.register(r'schedules', RideScheduleViewSet, basename='api-ride-schedule')
router.register(r'requests', RideRequestViewSet, basename='api-ride-request')
router.register(r'bookings', RideBookingViewSet, basename='api-ride-booking')
router.register(
    r'conversations',
    RideConversationViewSet,
    basename='api-ride-conversation',
)
router.register(
    r'messages',
    RideChatMessageViewSet,
    basename='api-ride-message',
)

urlpatterns = [
    path('', include(router.urls)),
]
