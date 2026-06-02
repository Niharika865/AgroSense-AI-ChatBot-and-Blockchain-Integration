from __future__ import annotations

import secrets
from django.contrib.auth.hashers import check_password, make_password
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


# --------------------------------------------------------
# FARMER MODEL
# --------------------------------------------------------
class Farmer(TimeStampedModel):
    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30, blank=True)
    password_hash = models.CharField(max_length=200)

    # Profile
    verified = models.BooleanField(default=False)
    farm_location = models.CharField(max_length=500, blank=True)
    farm_gps_latitude = models.DecimalField(max_digits=10, decimal_places=8, null=True, blank=True)
    farm_gps_longitude = models.DecimalField(max_digits=11, decimal_places=8, null=True, blank=True)
    land_area = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    soil_type = models.CharField(max_length=100, blank=True)
    crops_grown = models.TextField(blank=True)  # comma-separated list

    def set_password(self, raw_password: str) -> None:
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password(raw_password, self.password_hash)

    def __str__(self):
        return f"Farmer<{self.email}>"


# --------------------------------------------------------
# BUYER MODEL
# --------------------------------------------------------
class Buyer(TimeStampedModel):
    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30, blank=True)
    password_hash = models.CharField(max_length=200)

    verified = models.BooleanField(default=False)
    business_name = models.CharField(max_length=200, blank=True)
    business_type = models.CharField(max_length=100, blank=True)
    location = models.CharField(max_length=500, blank=True)
    business_description = models.TextField(blank=True)
    wallet_address = models.CharField(max_length=255, blank=True, null=True)
    
    def set_password(self, raw_password: str) -> None:
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password(raw_password, self.password_hash)

    def __str__(self):
        return f"Buyer<{self.email}>"


# --------------------------------------------------------
# AUTH TOKEN
# --------------------------------------------------------
class AuthToken(models.Model):
    USER_TYPE_FARMER = "farmer"
    USER_TYPE_BUYER = "buyer"

    USER_TYPE_CHOICES = [
        (USER_TYPE_FARMER, "Farmer"),
        (USER_TYPE_BUYER, "Buyer"),
    ]

    key = models.CharField(max_length=64, unique=True, db_index=True)
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES)
    user_id = models.PositiveIntegerField()  # links to Farmer.id or Buyer.id
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    @staticmethod
    def generate_key() -> str:
        return secrets.token_hex(32)

    @classmethod
    def create_for_farmer(cls, farmer: Farmer) -> "AuthToken":
        return cls.objects.create(
            key=cls.generate_key(),
            user_type=cls.USER_TYPE_FARMER,
            user_id=farmer.id,
        )

    @classmethod
    def create_for_buyer(cls, buyer: Buyer) -> "AuthToken":
        return cls.objects.create(
            key=cls.generate_key(),
            user_type=cls.USER_TYPE_BUYER,
            user_id=buyer.id,
        )

    def __str__(self):
        return f"AuthToken<{self.user_type}:{self.user_id}>"
