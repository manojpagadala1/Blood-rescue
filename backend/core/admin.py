from django.contrib import admin
from .models import (
    DonorProfile, BloodBank, BloodInventory, BloodRequest,
    DonorMatch, DonorResponse, NotificationLog,
)

@admin.register(DonorProfile)
class DonorProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "blood_group", "city", "is_available", "consent_to_contact")
    list_filter = ("blood_group", "city", "is_available", "consent_to_contact")
    search_fields = ("full_name", "phone", "city")

@admin.register(BloodRequest)
class BloodRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "blood_group", "city", "urgency", "status", "verification_status", "needed_by")
    list_filter = ("status", "verification_status", "urgency", "blood_group", "city")
    search_fields = ("patient_name", "hospital_name", "city")

admin.site.register(BloodBank)
admin.site.register(BloodInventory)
admin.site.register(DonorMatch)
admin.site.register(DonorResponse)
admin.site.register(NotificationLog)
