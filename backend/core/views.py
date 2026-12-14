from django.contrib.auth.models import User
from django.db.models import Q, Sum
from django.utils import timezone
from rest_framework import generics, viewsets, permissions, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from .models import (
    DonorProfile, BloodBank, BloodInventory, BloodRequest, DonorMatch,
    DonorResponse, NotificationLog,
)
from .notifications import send_notification
from .serializers import (
    RegisterSerializer, DonorRegisterSerializer, DonorProfileSerializer,
    DonorPublicSerializer, BloodBankSerializer, BloodInventorySerializer,
    BloodRequestSerializer, DonorMatchSerializer, DonorResponseSerializer,
    NotificationLogSerializer,
)

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

class DonorRegisterView(generics.CreateAPIView):
    serializer_class = DonorRegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        refresh = RefreshToken.for_user(result["user"])
        profile = result["profile"]
        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "profile": DonorProfileSerializer(profile).data,
        }, status=status.HTTP_201_CREATED)

class DonorViewSet(viewsets.ModelViewSet):
    serializer_class = DonorProfileSerializer
    def get_serializer_class(self):
        if self.action in ("list", "retrieve"):
            return DonorPublicSerializer
        return DonorProfileSerializer
    def get_queryset(self):
        qs = DonorProfile.objects.all()
        group = self.request.query_params.get("blood_group")
        city = self.request.query_params.get("city")
        if group: qs = qs.filter(blood_group=group)
        if city: qs = qs.filter(city__icontains=city)
        # Public list hides donors who have not consented to contact.
        return qs.filter(consent_to_contact=True, is_available=True)
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    def perform_update(self, serializer):
        serializer.save(user=self.request.user)

class BloodBankViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = BloodBank.objects.filter(is_verified=True)
    serializer_class = BloodBankSerializer
    permission_classes = [permissions.AllowAny]
    def get_queryset(self):
        qs = super().get_queryset()
        city = self.request.query_params.get("city")
        if city: qs = qs.filter(city__icontains=city)
        return qs

class InventoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = BloodInventory.objects.filter(blood_bank__is_verified=True).select_related("blood_bank")
    serializer_class = BloodInventorySerializer
    permission_classes = [permissions.AllowAny]
    def get_queryset(self):
        qs = super().get_queryset()
        group = self.request.query_params.get("blood_group")
        city = self.request.query_params.get("city")
        if group: qs = qs.filter(blood_group=group)
        if city: qs = qs.filter(blood_bank__city__icontains=city)
        return qs

class BloodRequestViewSet(viewsets.ModelViewSet):
    serializer_class = BloodRequestSerializer
    permission_classes = [permissions.AllowAny]
    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return BloodRequest.objects.none()
        if self.request.user.is_staff:
            return BloodRequest.objects.all().order_by("-created_at")
        return BloodRequest.objects.filter(requester=self.request.user).order_by("-created_at")
    def perform_create(self, serializer):
        if self.request.user.is_authenticated:
            requester = self.request.user
        else:
            requester, _ = User.objects.get_or_create(username="public-requester")
            if not requester.has_usable_password():
                requester.set_unusable_password()
                requester.save(update_fields=["password"])
        blood_request = serializer.save(requester=requester)
        matching_donors = DonorProfile.objects.filter(
            blood_group=blood_request.blood_group,
            city__icontains=blood_request.city,
            is_available=True,
            consent_to_contact=True,
        )
        for donor in matching_donors:
            message = (
                f"A new {blood_request.blood_group} blood request is open in "
                f"{blood_request.city}. Please review it on BloodRescue AI."
            )
            if donor.user.email:
                send_notification("EMAIL", donor.user.email, message, request=blood_request)
            send_notification("SMS", donor.phone, message, request=blood_request)
    @action(detail=True, methods=["post"])
    def find_donors(self, request, pk=None):
        blood_request = self.get_object()
        # This is a preliminary directory match, NOT a clinical compatibility decision.
        donors = DonorProfile.objects.filter(
            blood_group=blood_request.blood_group,
            city__icontains=blood_request.city,
            is_available=True,
            consent_to_contact=True,
        ).exclude(user=blood_request.requester)
        created = 0
        for donor in donors:
            _, was_created = DonorMatch.objects.get_or_create(request=blood_request, donor=donor)
            created += int(was_created)
        matches = DonorMatch.objects.filter(request=blood_request).select_related("donor")
        return Response({"new_matches": created, "matches": DonorMatchSerializer(matches, many=True).data})

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAdminUser])
    def verify(self, request, pk=None):
        blood_request = self.get_object()
        verification_status = request.data.get("verification_status")
        if verification_status not in ("VERIFIED", "REJECTED"):
            return Response(
                {"detail": "verification_status must be VERIFIED or REJECTED."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        blood_request.verification_status = verification_status
        blood_request.verified_by = request.user
        blood_request.verified_at = timezone.now()
        blood_request.verification_notes = request.data.get("verification_notes", "")
        blood_request.save(update_fields=[
            "verification_status", "verified_by", "verified_at", "verification_notes"
        ])
        return Response(BloodRequestSerializer(blood_request).data)

@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def dashboard_stats(request):
    return Response({
        "verified_blood_banks": BloodBank.objects.filter(is_verified=True).count(),
        "available_donors": DonorProfile.objects.filter(is_available=True, consent_to_contact=True).count(),
        "open_requests": BloodRequest.objects.filter(status="OPEN").count(),
        "inventory_units": BloodInventory.objects.filter(blood_bank__is_verified=True).aggregate(total=Sum("units_available"))["total"] or 0,
    })

@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def open_requests(request):
    requests = BloodRequest.objects.filter(status="OPEN").order_by("-created_at")
    blood_group = request.query_params.get("blood_group")
    city = request.query_params.get("city")
    urgency = request.query_params.get("urgency")
    if blood_group:
        requests = requests.filter(blood_group=blood_group)
    if city:
        requests = requests.filter(city__icontains=city)
    if urgency:
        requests = requests.filter(urgency=urgency)
    return Response([
        {
            "id": item.id,
            "blood_group": item.blood_group,
            "component": item.component,
            "units_needed": item.units_needed,
            "city": item.city,
            "area": item.area,
            "needed_by": item.needed_by,
            "urgency": item.urgency,
        }
        for item in requests
    ])

@api_view(["POST"])
def respond_to_request(request):
    request_id = request.data.get("request_id")
    response_type = request.data.get("response")
    try:
        blood_request = BloodRequest.objects.get(id=request_id, status="OPEN")
    except BloodRequest.DoesNotExist:
        return Response({"detail": "The request is no longer open."}, status=status.HTTP_404_NOT_FOUND)
    try:
        donor = request.user.donor_profile
    except DonorProfile.DoesNotExist:
        return Response({"detail": "A donor profile is required."}, status=status.HTTP_403_FORBIDDEN)
    serializer = DonorResponseSerializer(data={"request": blood_request.id, "response": response_type})
    serializer.is_valid(raise_exception=True)
    donor_response, _ = DonorResponse.objects.update_or_create(
        request=blood_request,
        donor=donor,
        defaults={"response": serializer.validated_data["response"]},
    )
    if blood_request.requester.email:
        send_notification(
            "EMAIL",
            blood_request.requester.email,
            f"A donor responded '{response_type}' to the {blood_request.blood_group} request.",
            request=blood_request,
            donor_response=donor_response,
        )
    return Response(DonorResponseSerializer(donor_response).data, status=status.HTTP_200_OK)

@api_view(["GET"])
def donor_profile(request):
    try:
        profile = request.user.donor_profile
    except DonorProfile.DoesNotExist:
        return Response({"detail": "A donor profile is required."}, status=status.HTTP_403_FORBIDDEN)
    return Response(DonorProfileSerializer(profile).data)

@api_view(["GET"])
def my_responses(request):
    try:
        donor = request.user.donor_profile
    except DonorProfile.DoesNotExist:
        return Response({"detail": "A donor profile is required."}, status=status.HTTP_403_FORBIDDEN)
    responses = DonorResponse.objects.filter(donor=donor).select_related("request").order_by("-updated_at")
    return Response([
        {
            "id": item.id,
            "request_id": item.request.id,
            "blood_group": item.request.blood_group,
            "city": item.request.city,
            "response": item.response,
            "updated_at": item.updated_at,
        }
        for item in responses
    ])

@api_view(["GET"])
@permission_classes([permissions.IsAdminUser])
def admin_dashboard(request):
    requests = BloodRequest.objects.all().order_by("-created_at")[:50]
    responses = DonorResponse.objects.select_related("request", "donor").order_by("-updated_at")[:50]
    notifications = NotificationLog.objects.all().order_by("-created_at")[:50]
    return Response({
        "counts": {
            "requests": BloodRequest.objects.count(),
            "open_requests": BloodRequest.objects.filter(status="OPEN").count(),
            "donors": DonorProfile.objects.count(),
            "responses": DonorResponse.objects.count(),
            "notifications": NotificationLog.objects.count(),
        },
        "requests": BloodRequestSerializer(requests, many=True).data,
        "responses": DonorResponseSerializer(responses, many=True).data,
        "notifications": NotificationLogSerializer(notifications, many=True).data,
    })
