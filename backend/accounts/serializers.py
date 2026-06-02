from __future__ import annotations

from typing import Any
from django.db import IntegrityError
from rest_framework import serializers
from eth_account import Account

from .models import Buyer, Farmer


class FarmerRegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=6)

    def create(self, validated_data: dict[str, Any]) -> Farmer:
        farmer = Farmer(
            name=validated_data["name"],
            email=validated_data["email"].lower(),
            phone=validated_data.get("phone", ""),
        )
        farmer.set_password(validated_data["password"])
        try:
            farmer.save()
        except IntegrityError:
            raise serializers.ValidationError({"email": "Email already registered"})
        return farmer


class FarmerLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        email = attrs.get("email", "").lower()
        password = attrs.get("password", "")
        try:
            farmer = Farmer.objects.get(email=email)
        except Farmer.DoesNotExist:
            raise serializers.ValidationError("Invalid credentials")
        if not farmer.check_password(password):
            raise serializers.ValidationError("Invalid credentials")
        attrs["farmer"] = farmer
        return attrs


class BuyerRegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=6)
    #wallet_address = serializers.CharField(max_length=255, required=True)

    def create(self, validated_data: dict[str, Any]) -> Buyer:
        wallet = Account.create()   # generate wallet
        buyer = Buyer(
            name=validated_data["name"],
            email=validated_data["email"].lower(),
            phone=validated_data.get("phone", ""),
            wallet_address=wallet.address,
        )
        buyer.set_password(validated_data["password"])
        try:
            buyer.save()
        except IntegrityError:
            raise serializers.ValidationError({"email": "Email already registered"})
        return buyer


class BuyerLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        email = attrs.get("email", "").lower()
        password = attrs.get("password", "")
        try:
            buyer = Buyer.objects.get(email=email)
        except Buyer.DoesNotExist:
            raise serializers.ValidationError("Invalid credentials")
        if not buyer.check_password(password):
            raise serializers.ValidationError("Invalid credentials")
        attrs["buyer"] = buyer
        return attrs


class FarmerProfileSerializer(serializers.Serializer):
    farm_location = serializers.CharField(max_length=500, required=False, allow_blank=True)
    farm_gps_latitude = serializers.DecimalField(max_digits=10, decimal_places=8, required=False, allow_null=True)
    farm_gps_longitude = serializers.DecimalField(max_digits=11, decimal_places=8, required=False, allow_null=True)
    land_area = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, allow_null=True)
    soil_type = serializers.CharField(max_length=100, required=False, allow_blank=True)
    crops_grown = serializers.CharField(required=False, allow_blank=True)  # Can be JSON string or comma-separated

    def update(self, instance: Farmer, validated_data: dict[str, Any]) -> Farmer:
        for key, value in validated_data.items():
            setattr(instance, key, value)
        # Mark as verified when profile is submitted
        instance.verified = True
        instance.save()
        return instance


class BuyerProfileSerializer(serializers.Serializer):
    wallet_address = serializers.CharField(max_length=255, required=False)
    business_name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    business_type = serializers.CharField(max_length=100, required=False, allow_blank=True)
    location = serializers.CharField(max_length=500, required=False, allow_blank=True)
    business_description = serializers.CharField(required=False, allow_blank=True)

    def update(self, instance: Buyer, validated_data: dict[str, Any]) -> Buyer:
        for key, value in validated_data.items():
            setattr(instance, key, value)
        # Mark as verified when profile is submitted
        instance.verified = True
        instance.save()
        return instance


class FarmerProfileResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    email = serializers.EmailField()
    phone = serializers.CharField()
    verified = serializers.BooleanField()
    farm_location = serializers.CharField()
    farm_gps_latitude = serializers.DecimalField(max_digits=10, decimal_places=8, allow_null=True)
    farm_gps_longitude = serializers.DecimalField(max_digits=11, decimal_places=8, allow_null=True)
    land_area = serializers.DecimalField(max_digits=12, decimal_places=2, allow_null=True)
    soil_type = serializers.CharField()
    crops_grown = serializers.CharField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class BuyerProfileResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    email = serializers.EmailField()
    phone = serializers.CharField()
    verified = serializers.BooleanField()
    wallet_address = serializers.CharField()
    business_name = serializers.CharField()
    business_type = serializers.CharField()
    location = serializers.CharField()
    business_description = serializers.CharField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


