from django.conf import settings
from django.db import models

BLOOD_GROUPS = [(x, x) for x in ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]]

class DonorProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="donor_profile")
    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS)
    city = models.CharField(max_length=100)
    area = models.CharField(max_length=120, blank=True)
    is_available = models.BooleanField(default=False)
    last_donation_date = models.DateField(null=True, blank=True)
    consent_to_contact = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} ({self.blood_group})"

class BloodBank(models.Model):
    name = models.CharField(max_length=160)
    license_or_registration_id = models.CharField(max_length=100, unique=True)
    contact_phone = models.CharField(max_length=20)
    city = models.CharField(max_length=100)
    address = models.TextField()
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class BloodInventory(models.Model):
    blood_bank = models.ForeignKey(BloodBank, on_delete=models.CASCADE, related_name="inventory")
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS)
    component = models.CharField(max_length=40, default="Whole Blood")
    units_available = models.PositiveIntegerField(default=0)
    last_confirmed_at = models.DateTimeField(auto_now=True)
    class Meta:
        unique_together = ("blood_bank", "blood_group", "component")

class BloodRequest(models.Model):
    STATUS_CHOICES = [
        ("OPEN", "Open"), ("CONTACTED", "Donor contacted"),
        ("FULFILLED", "Fulfilled"), ("CANCELLED", "Cancelled"),
    ]
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="blood_requests")
    patient_name = models.CharField(max_length=120)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS)
    component = models.CharField(max_length=40, default="Whole Blood")
    units_needed = models.PositiveSmallIntegerField()
    hospital_name = models.CharField(max_length=160)
    hospital_phone = models.CharField(max_length=20)
    city = models.CharField(max_length=100)
    area = models.CharField(max_length=120, blank=True)
    needed_by = models.DateTimeField()
    urgency = models.CharField(max_length=20, choices=[("NORMAL","Normal"),("URGENT","Urgent"),("CRITICAL","Critical")], default="URGENT")
    details = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="OPEN")
    verification_status = models.CharField(
        max_length=20,
        choices=[("PENDING", "Pending"), ("VERIFIED", "Verified"), ("REJECTED", "Rejected")],
        default="PENDING",
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_blood_requests",
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    verification_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.blood_group} request at {self.hospital_name}"

class DonorMatch(models.Model):
    request = models.ForeignKey(BloodRequest, on_delete=models.CASCADE, related_name="matches")
    donor = models.ForeignKey(DonorProfile, on_delete=models.CASCADE, related_name="matches")
    created_at = models.DateTimeField(auto_now_add=True)
    contacted = models.BooleanField(default=False)
    class Meta:
        unique_together = ("request", "donor")

class DonorResponse(models.Model):
    RESPONSE_CHOICES = [
        ("CAN_HELP", "Can help"),
        ("NOT_AVAILABLE", "Not available"),
    ]
    request = models.ForeignKey(BloodRequest, on_delete=models.CASCADE, related_name="donor_responses")
    donor = models.ForeignKey(DonorProfile, on_delete=models.CASCADE, related_name="responses")
    response = models.CharField(max_length=20, choices=RESPONSE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("request", "donor")

class NotificationLog(models.Model):
    CHANNEL_CHOICES = [("EMAIL", "Email"), ("SMS", "SMS")]
    STATUS_CHOICES = [("SENT", "Sent"), ("FAILED", "Failed"), ("SKIPPED", "Skipped")]
    channel = models.CharField(max_length=10, choices=CHANNEL_CHOICES)
    recipient = models.CharField(max_length=255)
    message = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    error = models.TextField(blank=True)
    request = models.ForeignKey(
        BloodRequest, on_delete=models.CASCADE, null=True, blank=True, related_name="notifications"
    )
    donor_response = models.ForeignKey(
        DonorResponse, on_delete=models.CASCADE, null=True, blank=True, related_name="notifications"
    )
    created_at = models.DateTimeField(auto_now_add=True)
