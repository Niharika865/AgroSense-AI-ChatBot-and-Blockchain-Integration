from django.urls import path
from .views import (
    BuyerLoginView,
    BuyerRegisterView,
    FarmerLoginView,
    FarmerRegisterView,
    VerifiedBuyerView,
    VerifiedFarmerView,
)

urlpatterns = [
    path("farmers/register", FarmerRegisterView.as_view(), name="farmer-register"),
    path("farmers/login", FarmerLoginView.as_view(), name="farmer-login"),
    path("farmers/verified", VerifiedFarmerView.as_view(), name="verified-farmer"),
    path("buyers/register", BuyerRegisterView.as_view(), name="buyer-register"),
    path("buyers/login", BuyerLoginView.as_view(), name="buyer-login"),
    path("buyers/verified", VerifiedBuyerView.as_view(), name="verified-buyer"),
]


