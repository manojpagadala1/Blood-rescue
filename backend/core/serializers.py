from django.contrib.auth.models import User
from rest_framework import serializers
from .models import (
    DonorProfile, BloodBank, BloodInventory, BloodRequest, DonorMatch,
    DonorResponse, NotificationLog,
)

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    class Meta:
        model = User
        fields = ("id", "username", "email", "password")
    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

class DonorProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = DonorProfile
        fields = "__all__"
        read_only_fields = ("user", "created_at")

class DonorPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = DonorProfile
        fields = ("id", "full_name", "blood_group", "city", "area", "is_available", "created_at")

class DonorRegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    full_name = serializers.CharField(max_length=120)
    phone = serializers.CharField(max_length=20)
    blood_group = serializers.ChoiceField(choices=[x[0] for x in DonorProfile._meta.get_field("blood_group").choices])
    city = serializers.CharField(max_length=100)
    area = serializers.CharField(max_length=120, required=False, allow_blank=True)
    consent_to_contact = serializers.BooleanField()

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("This username is already registered.")
        return value

    def validate_consent_to_contact(self, value):
        if not value:
            raise serializers.ValidationError("Consent to contact is required for donor registration.")
        return value

    def create(self, validated_data):
        profile_data = {
            key: validated_data.pop(key)
            for key in ("full_name", "phone", "blood_group", "city", "consent_to_contact")
        }
        profile_data["area"] = validated_data.pop("area", "")
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
        )
        profile = DonorProfile.objects.create(user=user, is_available=True, **profile_data)
        return {"user": user, "profile": profile}

class BloodBankSerializer(serializers.ModelSerializer):
    class Meta:
        model = BloodBank
        fields = "__all__"

class BloodInventorySerializer(serializers.ModelSerializer):
    blood_bank_name = serializers.CharField(source="blood_bank.name", read_only=True)
    class Meta:
        model = BloodInventory
        fields = "__all__"

class BloodRequestSerializer(serializers.ModelSerializer):
    requester_username = serializers.CharField(source="requester.username", read_only=True)
    class Meta:
        model = BloodRequest
        fields = "__all__"
        read_only_fields = (
            "requester", "created_at", "status", "verification_status",
            "verified_by", "verified_at", "verification_notes",
        )

class DonorMatchSerializer(serializers.ModelSerializer):
    donor_name = serializers.CharField(source="donor.full_name", read_only=True)
    donor_city = serializers.CharField(source="donor.city", read_only=True)
    class Meta:
        model = DonorMatch
        fields = ("id", "request", "donor", "donor_name", "donor_city", "created_at", "contacted")

class DonorResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = DonorResponse
        fields = ("id", "request", "response", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")

class NotificationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationLog
        fields = ("id", "channel", "recipient", "message", "status", "error", "created_at")
