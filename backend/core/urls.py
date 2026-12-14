from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    RegisterView, DonorRegisterView, DonorViewSet, BloodBankViewSet,
    InventoryViewSet, BloodRequestViewSet, dashboard_stats, open_requests,
    respond_to_request, donor_profile, my_responses, admin_dashboard,
)

router = DefaultRouter()
router.register("donors", DonorViewSet, basename="donor")
router.register("blood-banks", BloodBankViewSet, basename="blood-bank")
router.register("inventory", InventoryViewSet, basename="inventory")
router.register("requests", BloodRequestViewSet, basename="blood-request")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/donor-register/", DonorRegisterView.as_view(), name="donor-register"),
    path("dashboard/", dashboard_stats, name="dashboard"),
    path("open-requests/", open_requests, name="open-requests"),
    path("respond/", respond_to_request, name="respond"),
    path("donor-profile/", donor_profile, name="donor-profile"),
    path("my-responses/", my_responses, name="my-responses"),
    path("admin-dashboard/", admin_dashboard, name="admin-dashboard"),
    path("", include(router.urls)),
]
