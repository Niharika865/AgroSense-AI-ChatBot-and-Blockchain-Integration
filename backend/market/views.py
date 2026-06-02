from __future__ import annotations
import secrets

from django.db.models import Q
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
#from accounts.models import Buyer

from .models import Batch, Offer, Purchase, Review
from .serializers import (
    BatchCreateSerializer,
    BatchSerializer,
    OfferCreateSerializer,
    OfferSerializer,
    PurchaseConfirmSerializer,
    PurchaseInitiateSerializer,
    ReviewCreateSerializer,
    ReviewSerializer,
)
from .utils.blockchain import (
    CONTRACT_ADDRESS,
    create_batch_on_chain,
    get_batch_on_chain,
    get_tx_info,
    get_signer_address,
    transfer_batch_on_chain,
)
from .utils.qr import generate_batch_qr

# Import buyer/farmer models from accounts to return real user info where necessary
try:
    from accounts.models import Farmer, Buyer
except Exception:
    # If accounts app is structured differently, import path may vary.
    Farmer = None
    Buyer = None


# ----------------------
# Batch creation
# ----------------------
class CreateBatchView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        print("CREATE BATCH VIEW CALLED")
        print("REQUEST DATA:", request.data)
        print("USER:", request.user)

        # Only farmers can create batches
        if getattr(request.user, "user_type", None) != "farmer":
            return Response({"detail": "Only farmers can create batches"}, status=status.HTTP_403_FORBIDDEN)

        serializer = BatchCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Create batch with farmer linkage directly from authenticated user
        batch = Batch.objects.create(
            **serializer.validated_data,
            farmer_id=getattr(request.user, "id"),
            contract_address=None,
            create_tx_hash=None,
            qr_code_url=None
    )



        # Attempt to create on-chain (record-only tx; price set to 0 on-chain intentionally)
        try:
            tx = create_batch_on_chain(batch.crop_name, batch.details or "")
            batch.create_tx_hash = getattr(tx, "tx_hash", None)
            batch.contract_address = CONTRACT_ADDRESS
        except Exception as e:
            # If blockchain write fails, keep the off-chain batch and surface the error to the client
            err_msg = str(e)
            batch.create_tx_hash = None
            batch.contract_address = None
            batch.save(update_fields=["create_tx_hash", "contract_address"])
            data = BatchSerializer(batch).data
            data["blockchain_error"] = err_msg
            return Response(
                {"detail": "Batch created off-chain but blockchain write failed", "batch": data, "error": err_msg},
                status=status.HTTP_201_CREATED,
            )

        # Generate QR code image (stores into MEDIA and returns URL) and save
        try:
            qr_url = generate_batch_qr(batch.id)
            batch.qr_code_url = qr_url
        except Exception:
            batch.qr_code_url = None

        batch.save(update_fields=["create_tx_hash", "contract_address", "qr_code_url"])
        data = BatchSerializer(batch).data
        data["tx_hash"] = batch.create_tx_hash
        data["polygonscan_url"] = f"https://amoy.polygonscan.com/tx/{batch.create_tx_hash}" if batch.create_tx_hash else None
        return Response(data, status=status.HTTP_201_CREATED)


# ----------------------
# Public listing (all unsold)
# ----------------------
class ListBatchesView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        """
        Returns all unsold batches in reverse chronological order.
        Optional query param: ?q=search_term to filter by crop name or details.
        """
        q = request.query_params.get("q", "").strip()
        qs = Batch.objects.filter(Q(is_sold=False)).order_by("-created_at")
        if q:
            qs = qs.filter(Q(crop_name__icontains=q) | Q(details__icontains=q))

        result = []

        for batch in qs:
            data = BatchSerializer(batch).data

            farmer_info = None

            try:
                if Farmer:
                    farmer = Farmer.objects.filter(id=batch.farmer_id).first()
                    if farmer:
                        farmer_info = {
                            "id": farmer.id,
                            "name": getattr(farmer, "name", None),
                            "email": getattr(farmer, "email", None),
                            "phone": getattr(farmer, "phone", None),
                        }
            except Exception:
                farmer_info = None

            data["farmer"] = farmer_info
            result.append(data)

        return Response(result)


# ----------------------
# Farmer-specific "my batches"
# ----------------------
class MyBatchesView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """
        Returns batches belonging to the authenticated farmer only.
        Prevents other farmers from seeing batches that do not belong to them.
        """
        if getattr(request.user, "user_type", None) != "farmer":
            return Response({"detail": "Only farmers can view their batches"}, status=status.HTTP_403_FORBIDDEN)

        farmer_id = getattr(request.user, "id")
        qs = Batch.objects.filter(farmer_id=farmer_id).order_by("-created_at")
        return Response(BatchSerializer(qs, many=True).data)


# ----------------------
# Retrieve single batch
# ----------------------
class RetrieveBatchView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, batch_id: int):
        batch = Batch.objects.filter(id=batch_id).first()
        if not batch:
            return Response({"detail": "Batch not found"}, status=status.HTTP_404_NOT_FOUND)

        data = BatchSerializer(batch).data

        farmer_info = None
        try:
            if Farmer:
                farmer = Farmer.objects.filter(id=batch.farmer_id).first()
                if farmer:
                    farmer_info = {
                        "id": farmer.id,
                        "name": getattr(farmer, "name", None),
                        "email": getattr(farmer, "email", None),
                        "phone": getattr(farmer, "phone", None),
                    }
        except Exception:
            farmer_info = None

        data["farmer"] = farmer_info

        try:
            data["on_chain"] = get_batch_on_chain(batch.id)
        except Exception:
            data["on_chain"] = None

        return Response(data)



# ----------------------
# Offer creation (by buyers)
# ----------------------
class CreateOfferView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        # Only buyers can create offers
        if getattr(request.user, "user_type", None) != "buyer":
            return Response({"detail": "Only buyers can create offers"}, status=status.HTTP_403_FORBIDDEN)

        serializer = OfferCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        batch_id = serializer.validated_data["batch_id"]
        offered_price = serializer.validated_data["offered_price"]

        # Validate batch exists
        batch = Batch.objects.filter(id=batch_id).first()
        if not batch:
            return Response({"detail": "Batch not found"}, status=status.HTTP_404_NOT_FOUND)

        # Prevent owner from making offers on own batch
        #if getattr(request.user, "id") == getattr(batch, "farmer_id", None):
        if request.user.user_type == "farmer" and request.user.id == batch.farmer_id:
            return Response({"detail": "Owner cannot make an offer on their own batch"}, status=status.HTTP_400_BAD_REQUEST)

        buyer = Buyer.objects.filter(id=request.user.id).first()

        offer = Offer.objects.create(
            batch_id=batch_id,
            buyer_id=request.user.id,
            buyer_wallet=buyer.wallet_address,
            offered_price=offered_price
        )
        return Response(OfferSerializer(offer).data, status=status.HTTP_201_CREATED)


# ----------------------
# List offers for a given batch (public)
# ----------------------
class ListOffersForBatchView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, batch_id: int):
        qs = Offer.objects.filter(batch_id=batch_id).order_by("-created_at")
        return Response(OfferSerializer(qs, many=True).data)


# ----------------------
# Offers visible to farmer (offers made on farmer's batches)
# ----------------------
class OffersForFarmerView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """
        Returns all offers for batches owned by the authenticated farmer.
        Frontend farmer dashboard should call this endpoint to display incoming offers,
        pending offers, accepted/rejected history, and buyer details (if available).
        """
        if getattr(request.user, "user_type", None) != "farmer":
            return Response({"detail": "Only farmers can view offers for their batches"}, status=status.HTTP_403_FORBIDDEN)

        farmer_id = getattr(request.user, "id")
        qs = Offer.objects.filter(batch__farmer_id=farmer_id).select_related("batch").order_by("-created_at")
        serialized = []
        for offer in qs:
            buyer_info = None
            try:
                if Buyer:
                    buyer = Buyer.objects.filter(id=offer.buyer_id).first()
                    if buyer:
                        buyer_info = {
                            "id": buyer.id,
                            "name": getattr(buyer, "name", None),
                            "email": getattr(buyer, "email", None),
                            "phone": getattr(buyer, "phone", None),
                            "business_name": getattr(buyer, "business_name", None),
                        }
            except Exception:
                buyer_info = None

            serialized.append(
                {
                    "id": offer.id,
                    "batch_id": offer.batch_id,
                    "batch": BatchSerializer(offer.batch).data if getattr(offer, "batch", None) else None,
                    "offered_price": str(offer.offered_price),
                    "is_accepted": bool(getattr(offer, "is_accepted", False)),
                    "is_rejected": bool(getattr(offer, "is_rejected", False)),
                    "accept_tx_hash": getattr(offer, "accept_tx_hash", None),
                    "reject_reason": getattr(offer, "reject_reason", None),
                    "created_at": getattr(offer, "created_at", None),
                    "buyer": buyer_info,
                }
            )
        return Response(serialized)


# ----------------------
# Accept an offer (farmer)
# ----------------------
class AcceptOfferView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, offer_id: int):
        # Only farmers can accept offers
        if getattr(request.user, "user_type", None) != "farmer":
            return Response({"detail": "Only farmers can accept offers"}, status=status.HTTP_403_FORBIDDEN)

        offer = Offer.objects.filter(id=offer_id).select_related("batch").first()
        if not offer:
            return Response({"detail": "Offer not found"}, status=status.HTTP_404_NOT_FOUND)

        batch = getattr(offer, "batch", None)
        if not batch:
            return Response({"detail": "Related batch not found"}, status=status.HTTP_404_NOT_FOUND)

        # Ensure the authenticated farmer owns this batch
        if getattr(batch, "farmer_id", None) != getattr(request.user, "id"):
            return Response({"detail": "You are not authorized to accept offers for this batch"}, status=status.HTTP_403_FORBIDDEN)

        if getattr(offer, "is_accepted", False):
            return Response({"detail": "Offer already accepted", "tx_hash": getattr(offer, "accept_tx_hash", None)})

        # Disallow accepting offers if batch is already sold (off-chain)
        if getattr(batch, "is_sold", False):
            return Response({"detail": "Batch already sold"}, status=status.HTTP_409_CONFLICT)

        # Check on-chain state; if contract expects 0-value transactions or specific constraints, handle accordingly
        try:
            on_chain = get_batch_on_chain(offer.batch_id) or {}
        except Exception:
            on_chain = {}

        # Keep the existing contract constraint check: if on-chain price is non-zero, block record-only acceptance
        '''price_on_chain = on_chain.get("price_per_kg_wei")
        if price_on_chain not in (None, "0", 0):
            return Response(
                {
                    "detail": "On-chain batch price is not zero. For 0-value acceptance, create a new batch or adjust on-chain price.",
                    "price_per_kg_wei": price_on_chain,
                    "price_per_kg_eth": on_chain.get("price_per_kg_eth"),
                },
                status=status.HTTP_409_CONFLICT,
            )'''

        # Execute blockchain write to record the sale (backend signer executes buyBatch)
        try:
            buyer = Buyer.objects.filter(id=offer.buyer_id).first()

            if not buyer:
                return Response(
                    {"detail": "Buyer not found"},
                    status=status.HTTP_404_NOT_FOUND
                )

            if not buyer.wallet_address:
                return Response(
                    {"detail": "Buyer wallet address not registered"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            tx = transfer_batch_on_chain(
                batch_id=offer.batch_id,
                new_owner=buyer.wallet_address
            )    
        except Exception as e:
            msg = str(e)
            return Response({"detail": "Blockchain transaction failed", "error": msg}, status=status.HTTP_400_BAD_REQUEST)

        # Mark offer accepted and save tx
        offer.is_accepted = True
        offer.accept_tx_hash = getattr(tx, "tx_hash", None)
        # clear rejection flags if present
        if hasattr(offer, "is_rejected"):
            offer.is_rejected = False
            offer.reject_reason = ""
        offer.save(update_fields=[f for f in ("is_accepted", "accept_tx_hash", "is_rejected", "reject_reason") if hasattr(offer, f)])

        # Mark batch sold flag (off-chain)
        try:
            # Create purchase record
            Purchase.objects.create(
                offer=offer,
                buyer_id=offer.buyer_id,
                amount=offer.offered_price,
                status=Purchase.STATUS_CONFIRMED
            )

            # Mark batch sold
            batch.is_sold = True
            batch.save(update_fields=["is_sold"])
        except Exception:
            pass

        return Response({"tx_hash": getattr(tx, "tx_hash", None), "polygonscan_url": getattr(tx, "polygonscan_url", None)})


# ----------------------
# Reject an offer (farmer)
# ----------------------
class RejectOfferView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, offer_id: int):
        # Only farmers can reject offers
        if getattr(request.user, "user_type", None) != "farmer":
            return Response({"detail": "Only farmers can reject offers"}, status=status.HTTP_403_FORBIDDEN)

        offer = Offer.objects.filter(id=offer_id).select_related("batch").first()
        if not offer:
            return Response({"detail": "Offer not found"}, status=status.HTTP_404_NOT_FOUND)

        batch = getattr(offer, "batch", None)
        if not batch or getattr(batch, "farmer_id", None) != getattr(request.user, "id"):
            return Response({"detail": "You are not authorized to reject offers for this batch"}, status=status.HTTP_403_FORBIDDEN)

        # Optionally accept a rejection reason in request body
        reason = request.data.get("reason", "")

        # Set rejected flag if model supports it
        if hasattr(offer, "is_rejected"):
            offer.is_rejected = True
            if hasattr(offer, "reject_reason"):
                offer.reject_reason = reason or ""
            # ensure is_accepted is false
            offer.is_accepted = False
            offer.save(update_fields=[f for f in ("is_rejected", "reject_reason", "is_accepted") if hasattr(offer, f)])
        else:
            # fallback: set is_accepted False and leave accept_tx_hash as None
            offer.is_accepted = False
            offer.save(update_fields=[f for f in ("is_accepted",) if hasattr(offer, f)])

        return Response({"detail": "Offer rejected"}, status=status.HTTP_200_OK)


# ----------------------
# Offer history for farmer (accepted/rejected/all)
# ----------------------
class OfferHistoryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if getattr(request.user, "user_type", None) != "farmer":
            return Response(
                {"detail": "Only farmers can view offer history"},
                status=status.HTTP_403_FORBIDDEN
            )

        farmer_id = getattr(request.user, "id")

        qs = Offer.objects.filter(
            batch__farmer_id=farmer_id
        ).select_related("batch").order_by("-created_at")

        data = []

        for offer in qs:

            buyer_info = None

            try:
                if Buyer:
                    buyer = Buyer.objects.filter(id=offer.buyer_id).first()

                    if buyer:
                        buyer_info = {
                            "id": buyer.id,
                            "name": buyer.name,
                            "email": buyer.email,
                            "business_name": getattr(buyer, "business_name", None),
                        }

            except Exception:
                buyer_info = None

            data.append(
                {
                    "id": offer.id,
                    "batch_id": offer.batch_id,
                    "offered_price": str(offer.offered_price),
                    "is_accepted": bool(getattr(offer, "is_accepted", False)),
                    "is_rejected": bool(getattr(offer, "is_rejected", False)),
                    "accept_tx_hash": getattr(offer, "accept_tx_hash", None),
                    "reject_reason": getattr(offer, "reject_reason", None),
                    "created_at": getattr(offer, "created_at", None),

                    # ✅ FIX: include buyer info
                    "buyer": buyer_info,
                }
            )

        return Response(data)

# ----------------------
# Buyer - My Offers
# ----------------------
class BuyerOffersView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if getattr(request.user, "user_type", None) != "buyer":
            return Response({"detail": "Only buyers can view their offers"}, status=status.HTTP_403_FORBIDDEN)

        buyer_id = getattr(request.user, "id")

        qs = Offer.objects.filter(buyer_id=buyer_id).select_related("batch").order_by("-created_at")

        result = []

        for offer in qs:

            batch_info = None
            farmer_info = None

            if offer.batch:
                batch_info = BatchSerializer(offer.batch).data

                try:
                    if Farmer:
                        farmer = Farmer.objects.filter(id=offer.batch.farmer_id).first()
                        if farmer:
                            farmer_info = {
                                "id": farmer.id,
                                "name": farmer.name,
                                "email": farmer.email,
                             }
                except Exception:
                    farmer_info = None

                batch_info["farmer"] = farmer_info

            result.append({
                "id": offer.id,
                "batch_id": offer.batch_id,
                "batch": batch_info,
                "offered_price": str(offer.offered_price),
                "is_accepted": offer.is_accepted,
                "is_rejected": offer.is_rejected,
                "reject_reason": offer.reject_reason,
                "accept_tx_hash": offer.accept_tx_hash,
                "created_at": offer.created_at,
            })

        return Response(result)


# ----------------------
# Buyer - My Purchases
# ----------------------
class BuyerPurchasesView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if getattr(request.user, "user_type", None) != "buyer":
            return Response({"detail": "Only buyers can view purchases"}, status=status.HTTP_403_FORBIDDEN)

        buyer_id = getattr(request.user, "id")

        purchases = Purchase.objects.filter(buyer_id=buyer_id).select_related("offer__batch").order_by("-created_at")

        result = []

        for purchase in purchases:

            batch_data = None
            farmer_info = None

            if purchase.offer and purchase.offer.batch:

                batch = purchase.offer.batch
                batch_data = BatchSerializer(batch).data

                try:
                    if Farmer:
                        farmer = Farmer.objects.filter(id=batch.farmer_id).first()

                        if farmer:
                            farmer_info = {
                                "id": farmer.id,
                                "name": farmer.name,
                                "email": farmer.email
                            }

                except Exception:
                    farmer_info = None

                batch_data["farmer"] = farmer_info

            result.append({
                "id": purchase.id,
                "offer_id": purchase.offer_id,
                "batch": batch_data,
                "amount": str(purchase.amount),
                "status": purchase.status,
                "card_last4": purchase.card_last4,
                "payment_ref": purchase.payment_ref,
                "created_at": purchase.created_at,
            })

        return Response(result)


# ----------------------
# Blockchain helpers
# ----------------------
class BlockchainTxView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, tx_hash: str):
        try:
            return Response(get_tx_info(tx_hash))
        except Exception as e:
            return Response({"detail": "Error fetching tx info", "error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class BlockchainBatchView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, batch_id: int):
        try:
            return Response(get_batch_on_chain(batch_id))
        except Exception as e:
            return Response({"detail": "Error fetching on-chain batch", "error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ----------------------
# Public batch endpoint
# ----------------------
class PublicBatchView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, batch_id: int):

        batch = Batch.objects.filter(id=batch_id).first()

        if not batch:
            return Response({"detail": "Batch not found"}, status=status.HTTP_404_NOT_FOUND)

        # --------------------
        # Farmer information
        # --------------------
        farmer_info = None

        try:
            if Farmer:
                farmer = Farmer.objects.filter(id=batch.farmer_id).first()

                if farmer:
                    farmer_info = {
                        "id": farmer.id,
                        "name": getattr(farmer, "name", None),
                        "email": getattr(farmer, "email", None),
                        "phone": getattr(farmer, "phone", None),
                        "farm_location": getattr(farmer, "farm_location", None),
                    }
        except Exception:
            farmer_info = None


        # --------------------
        # Buyer information (if sold)
        # --------------------
        buyer_info = None

        '''try:
            purchase = Purchase.objects.filter(offer__batch=batch).select_related("offer").first()

            if purchase:
                buyer = Buyer.objects.filter(id=purchase.buyer_id).first()

                if buyer:
                    buyer_info = {
                        "id": buyer.id,
                        "name": getattr(buyer, "name", None),
                        "business_name": getattr(buyer, "business_name", None),
                    }

        except Exception:
            buyer_info = None
            '''
        
        # --------------------
# Buyer information (if sold)
# --------------------


        try:
            # find accepted offer for this batch
            accepted_offer = Offer.objects.filter(batch=batch, is_accepted=True).first()

            if accepted_offer:
                buyer = Buyer.objects.filter(id=accepted_offer.buyer_id).first()

                if buyer:
                    buyer_info = {
                        "id": buyer.id,
                        "name": buyer.name,
                        "business_name": getattr(buyer, "business_name", None),
                }

        except Exception:
            buyer_info = None



        # --------------------
        # Blockchain data
        # --------------------
        try:
            on_chain = get_batch_on_chain(batch_id)
        except Exception:
            on_chain = None


        # --------------------
        # Final Response
        # --------------------
        return Response({

            "batch": {
                "id": batch.id,
                "crop_name": batch.crop_name,
                "details": batch.details,
                "quantity": batch.quantity_kg,
                "price": batch.price_per_kg,
                "created_at": batch.created_at,
                "is_sold": batch.is_sold,
                "qr_code": batch.qr_code_url,
            },

            "farmer": farmer_info,

            "buyer": buyer_info,

            "blockchain_proof": {
                "tx_hash": batch.create_tx_hash,
                "polygonscan_url": f"https://amoy.polygonscan.com/tx/{batch.create_tx_hash}" if batch.create_tx_hash else None,
                "contract_address": batch.contract_address,
                "current_owner": on_chain.get("current_owner") if isinstance(on_chain, dict) else None,
                 "last_price": batch.price_per_kg,
                "created_at": batch.created_at,
            }

        })


# ----------------------
# Purchase flow
# ----------------------
class InitiatePurchaseView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if getattr(request.user, "user_type", None) != "buyer":
            return Response({"detail": "Only buyers can initiate purchase"}, status=status.HTTP_403_FORBIDDEN)

        serializer = PurchaseInitiateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        offer = Offer.objects.filter(id=serializer.validated_data["offer_id"]).select_related("batch").first()
        if not offer:
            return Response({"detail": "Offer not found"}, status=status.HTTP_404_NOT_FOUND)

        if not getattr(offer, "is_accepted", False):
            return Response({"detail": "Offer not accepted yet"}, status=status.HTTP_409_CONFLICT)

        if offer.buyer_id != getattr(request.user, "id"):
            return Response({"detail": "This offer does not belong to you"}, status=status.HTTP_403_FORBIDDEN)

        if Purchase.objects.filter(offer=offer, buyer_id=offer.buyer_id, status=Purchase.STATUS_CONFIRMED).exists():
            return Response({"detail": "Purchase already completed for this offer"}, status=status.HTTP_409_CONFLICT)

        purchase = Purchase.objects.create(
            offer=offer,
            buyer_id=offer.buyer_id,
            amount=offer.offered_price,
            status=Purchase.STATUS_INITIATED,
        )
        session_token = secrets.token_hex(8)
        purchase.payment_ref = f"SESSION-{session_token}"
        purchase.save(update_fields=["payment_ref"])
        return Response({"purchase_id": purchase.id, "payment_session": purchase.payment_ref, "amount": str(purchase.amount)})


class ConfirmPurchaseView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if getattr(request.user, "user_type", None) != "buyer":
            return Response({"detail": "Only buyers can confirm purchase"}, status=status.HTTP_403_FORBIDDEN)

        serializer = PurchaseConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        purchase = Purchase.objects.filter(id=serializer.validated_data["purchase_id"]).select_related("offer__batch").first()
        if not purchase:
            return Response({"detail": "Purchase not found"}, status=status.HTTP_404_NOT_FOUND)
        if purchase.buyer_id != getattr(request.user, "id"):
            return Response({"detail": "This purchase does not belong to you"}, status=status.HTTP_403_FORBIDDEN)
        if purchase.status == Purchase.STATUS_CONFIRMED:
            return Response({"detail": "Purchase already confirmed"}, status=status.HTTP_409_CONFLICT)

        # Fake payment validation
        card_number = serializer.validated_data.get("card_number", "")
        cvv = serializer.validated_data.get("cvv", "")
        if not (card_number.isdigit() and cvv.isdigit()):
            return Response({"detail": "Invalid payment details"}, status=status.HTTP_400_BAD_REQUEST)

        purchase.card_last4 = card_number[-4:]
        purchase.status = Purchase.STATUS_CONFIRMED
        purchase.payment_ref = purchase.payment_ref or secrets.token_hex(8)

        # Mark batch sold
        try:
            purchase.offer.batch.is_sold = True
            purchase.offer.batch.save(update_fields=["is_sold"])
        except Exception:
            pass

        purchase.save(update_fields=["card_last4", "status", "payment_ref"])
        return Response(
            {
                "status": "paid",
                "purchase_id": purchase.id,
                "card_last4": purchase.card_last4,
                "payment_ref": purchase.payment_ref,
            },
            status=status.HTTP_200_OK,
        )


# ----------------------
# Reviews
# ----------------------
class PostReviewView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if getattr(request.user, "user_type", None) != "buyer":
            return Response({"detail": "Only buyers can post reviews"}, status=status.HTTP_403_FORBIDDEN)

        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        batch_id = serializer.validated_data["batch_id"]

        # Ensure a confirmed purchase exists for this buyer and batch
        purchase_exists = Purchase.objects.filter(
            buyer_id=getattr(request.user, "id"),
            status=Purchase.STATUS_CONFIRMED,
            offer__batch_id=batch_id,
        ).exists()
        if not purchase_exists:
            return Response({"detail": "You must complete a purchase for this batch to review"}, status=status.HTTP_403_FORBIDDEN)

        batch = Batch.objects.filter(id=batch_id).first()
        if not batch:
            return Response({"detail": "Batch not found"}, status=status.HTTP_404_NOT_FOUND)

        review = Review.objects.create(
            batch=batch,
            farmer_id=batch.farmer_id,
            buyer_id=getattr(request.user, "id"),
            rating=serializer.validated_data["rating"],
            comment=serializer.validated_data.get("comment", ""),
        )
        return Response(
            {
                "id": review.id,
                "batch_id": batch.id,
                "farmer_id": review.farmer_id,
                "buyer_id": review.buyer_id,
                "rating": review.rating,
                "comment": review.comment,
                "created_at": review.created_at,
            },
            status=status.HTTP_201_CREATED,
        )


class ListReviewsForFarmerView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, farmer_id: int):
        reviews = Review.objects.filter(farmer_id=farmer_id).order_by("-created_at")
        data = [
            {
                "id": r.id,
                "batch_id": r.batch_id,
                "farmer_id": r.farmer_id,
                "buyer_id": r.buyer_id,
                "rating": r.rating,
                "comment": r.comment,
                "created_at": r.created_at,
            }
            for r in reviews
        ]
        return Response(data)