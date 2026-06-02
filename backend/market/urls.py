from django.urls import path

from .views import (
    CreateBatchView,
    ListBatchesView,
    MyBatchesView,
    RetrieveBatchView,

    CreateOfferView,
    ListOffersForBatchView,
    OffersForFarmerView,
    OfferHistoryView,
    AcceptOfferView,
    RejectOfferView,

    InitiatePurchaseView,
    ConfirmPurchaseView,

    PostReviewView,
    ListReviewsForFarmerView,

    BlockchainTxView,
    BlockchainBatchView,

    PublicBatchView,

    # --------- NEW BUYER ENDPOINTS ---------
    BuyerOffersView,
    BuyerPurchasesView,
)

urlpatterns = [
    # -----------------------------------
    # BATCH ROUTES
    # -----------------------------------
    path("batches/create/", CreateBatchView.as_view(), name="create-batch"),
    path("batches/", ListBatchesView.as_view(), name="list-batches"),
    path("batches/my/", MyBatchesView.as_view(), name="my-batches"),
    path("batches/<int:batch_id>/", RetrieveBatchView.as_view(), name="retrieve-batch"),

    # -----------------------------------
    # OFFER ROUTES
    # -----------------------------------
    path("offers/create/", CreateOfferView.as_view(), name="create-offer"),
    path("offers/<int:batch_id>/", ListOffersForBatchView.as_view(), name="list-offers-for-batch"),
    path("offers/farmer/", OffersForFarmerView.as_view(), name="offers-for-farmer"),
    path("offers/history/", OfferHistoryView.as_view(), name="offer-history"),
    path("offers/<int:offer_id>/accept/", AcceptOfferView.as_view(), name="accept-offer"),
    path("offers/<int:offer_id>/reject/", RejectOfferView.as_view(), name="reject-offer"),

    # --------- NEW ROUTES FOR BUYER ---------
    path("offers/buyer/", BuyerOffersView.as_view(), name="buyer-offers"),
    path("purchase/buyer/", BuyerPurchasesView.as_view(), name="buyer-purchases"),

    # -----------------------------------
    # PURCHASE ROUTES
    # -----------------------------------
    path("purchase/initiate/", InitiatePurchaseView.as_view(), name="purchase-initiate"),
    path("purchase/confirm/", ConfirmPurchaseView.as_view(), name="purchase-confirm"),

    # -----------------------------------
    # REVIEW ROUTES
    # -----------------------------------
    path("reviews/post/", PostReviewView.as_view(), name="post-review"),
    path("reviews/farmer/<int:farmer_id>/", ListReviewsForFarmerView.as_view(), name="list-reviews-farmer"),

    # -----------------------------------
    # BLOCKCHAIN ROUTES
    # -----------------------------------
    path("blockchain/tx/<str:tx_hash>/", BlockchainTxView.as_view(), name="blockchain-tx"),
    path("blockchain/batch/<int:batch_id>/", BlockchainBatchView.as_view(), name="blockchain-batch"),

    # -----------------------------------
    # PUBLIC QR / PUBLIC BATCH VIEW
    # -----------------------------------
    path("public/batch/<int:batch_id>/", PublicBatchView.as_view(), name="public-batch"),
]
