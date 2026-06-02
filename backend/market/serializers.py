from __future__ import annotations

from typing import Any
from rest_framework import serializers

from .models import Batch, Offer, Purchase, Review
from .utils.blockchain import AMOY_POLYGONSCAN_TX


# ---------------------------------------------------
# Batch Create
# ---------------------------------------------------
class BatchCreateSerializer(serializers.Serializer):
    crop_name = serializers.CharField(max_length=200)
    details = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    quantity_kg = serializers.DecimalField(max_digits=12, decimal_places=3)
    price_per_kg = serializers.DecimalField(max_digits=12, decimal_places=2)
    image_url = serializers.URLField(required=False, allow_blank=True, allow_null=True)
    doc_url = serializers.URLField(required=False, allow_blank=True, allow_null=True)

    def create(self, validated_data: dict[str, Any]) -> Batch:
        # farmer_id will be added explicitly in the view from request.user
        return Batch.objects.create(**validated_data)



# ---------------------------------------------------
# Batch Serializer
# ---------------------------------------------------
class BatchSerializer(serializers.ModelSerializer):
    polygonscan_url = serializers.SerializerMethodField()

    class Meta:
        model = Batch
        fields = [
            "id",
            "crop_name",
            "details",
            "quantity_kg",
            "price_per_kg",
            "image_url",
            "doc_url",
            "is_sold",
            "contract_address",
            "create_tx_hash",
            "qr_code_url",
            "polygonscan_url",
            "farmer_id",
            "created_at",
            "updated_at",
        ]

    def get_polygonscan_url(self, obj: Batch) -> str | None:
        if not obj.create_tx_hash:
            return None
        return AMOY_POLYGONSCAN_TX.format(tx_hash=obj.create_tx_hash)


# ---------------------------------------------------
# Offer Create
# ---------------------------------------------------
class OfferCreateSerializer(serializers.Serializer):
    batch_id = serializers.IntegerField()
    offered_price = serializers.DecimalField(max_digits=12, decimal_places=2)

    def validate_batch_id(self, value):
        if not Batch.objects.filter(id=value).exists():
            raise serializers.ValidationError("Batch does not exist.")
        return value

    def validate_offered_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Price cannot be negative.")
        return value

    def create(self, validated_data: dict[str, Any]) -> Offer:
        # buyer_id will be added from the request user in the view
        raise NotImplementedError("Offer creation handled in view using buyer_id.")


# ---------------------------------------------------
# Offer Serializer
# ---------------------------------------------------
class OfferSerializer(serializers.ModelSerializer):
    batch_crop_name = serializers.CharField(source="batch.crop_name", read_only=True)
    batch_id = serializers.IntegerField(source="batch.id", read_only=True)

    class Meta:
        model = Offer
        fields = [
            "id",
            "batch_id",
            "batch_crop_name",
            "buyer_id",
            "offered_price",
            "is_accepted",
            "is_rejected",
            "reject_reason",
            "accept_tx_hash",
            "created_at",
        ]


# ---------------------------------------------------
# Purchase Serializers
# ---------------------------------------------------
class PurchaseInitiateSerializer(serializers.Serializer):
    offer_id = serializers.IntegerField()

    def validate_offer_id(self, value):
        if not Offer.objects.filter(id=value).exists():
            raise serializers.ValidationError("Offer not found.")
        return value


class PurchaseConfirmSerializer(serializers.Serializer):
    purchase_id = serializers.IntegerField()
    card_number = serializers.CharField(min_length=12, max_length=19)
    cvv = serializers.CharField(min_length=3, max_length=4)
    expiry_month = serializers.IntegerField(min_value=1, max_value=12)
    expiry_year = serializers.IntegerField(min_value=2024, max_value=2100)

    def validate_card_number(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("Card number must be numeric.")
        return value


# ---------------------------------------------------
# Reviews
# ---------------------------------------------------
class ReviewCreateSerializer(serializers.Serializer):
    batch_id = serializers.IntegerField()
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    # IDs will be inserted by view (buyer & farmer)
    buyer_id = serializers.IntegerField(required=False)
    farmer_id = serializers.IntegerField(required=False)

    def validate_batch_id(self, value):
        if not Batch.objects.filter(id=value).exists():
            raise serializers.ValidationError("Batch not found.")
        return value


class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = [
            "id",
            "batch_id",
            "farmer_id",
            "buyer_id",
            "rating",
            "comment",
            "created_at",
        ]
