from __future__ import annotations

from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]  # Newest first


# ------------------------------------------------------------
# BATCH MODEL
# ------------------------------------------------------------
class Batch(TimeStampedModel):
    crop_name = models.CharField(max_length=200)
    details = models.TextField(blank=True, null=True)

    quantity_kg = models.DecimalField(
        max_digits=12, decimal_places=3,
        validators=[MinValueValidator(0)]
    )
    price_per_kg = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    # External user reference
    farmer_id = models.IntegerField(validators=[MinValueValidator(1)])

    image_url = models.URLField(blank=True, null=True)
    doc_url = models.URLField(blank=True, null=True)

    is_sold = models.BooleanField(default=False)

    # Blockchain fields (proper length for ETH addresses and tx hashes)
    #contract_address = models.CharField(max_length=50, blank=True, null=True)
    contract_address = models.CharField(max_length=100, blank=True, null=True, default=None)

    #create_tx_hash = models.CharField(max_length=80, blank=True, null=True)
    create_tx_hash = models.CharField(max_length=100, blank=True, null=True, default=None)


    qr_code_url = models.URLField(blank=True, null=True)

    def __str__(self):
        return f"Batch<{self.id}:{self.crop_name}>"


# ------------------------------------------------------------
# OFFER MODEL
# ------------------------------------------------------------
class Offer(TimeStampedModel):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="offers")

    buyer_id = models.IntegerField(validators=[MinValueValidator(1)])

    buyer_wallet = models.CharField(max_length=100, blank=True, null=True)
    
    offered_price = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    # Offer status booleans
    is_accepted = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    reject_reason = models.TextField(blank=True, null=True)

    accept_tx_hash = models.CharField(max_length=80, blank=True, null=True)

    def __str__(self):
        return f"Offer<{self.id}> on Batch {self.batch_id}"


# ------------------------------------------------------------
# PURCHASE MODEL
# ------------------------------------------------------------
class Purchase(TimeStampedModel):
    STATUS_INITIATED = "initiated"
    STATUS_CONFIRMED = "confirmed"

    STATUS_CHOICES = [
        (STATUS_INITIATED, "Initiated"),
        (STATUS_CONFIRMED, "Confirmed"),
    ]

    offer = models.ForeignKey(Offer, on_delete=models.CASCADE, related_name="purchases")

    buyer_id = models.IntegerField(validators=[MinValueValidator(1)])

    amount = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_INITIATED
    )

    card_last4 = models.CharField(max_length=4, blank=True, null=True)
    payment_ref = models.CharField(max_length=64, blank=True, null=True)

    def __str__(self):
        return f"Purchase<{self.id}> for Offer {self.offer_id}"


# ------------------------------------------------------------
# REVIEW MODEL
# ------------------------------------------------------------
class Review(TimeStampedModel):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="reviews")

    farmer_id = models.IntegerField(validators=[MinValueValidator(1)])
    buyer_id = models.IntegerField(validators=[MinValueValidator(1)])

    rating = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Review<{self.id}> Batch {self.batch_id}"
