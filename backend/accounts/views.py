from __future__ import annotations

from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from eth_account import Account

from .models import AuthToken, Buyer, Farmer
from .serializers import (
    BuyerLoginSerializer,
    BuyerProfileResponseSerializer,
    BuyerProfileSerializer,
    BuyerRegisterSerializer,
    FarmerLoginSerializer,
    FarmerProfileResponseSerializer,
    FarmerProfileSerializer,
    FarmerRegisterSerializer,
)


class FarmerRegisterView(APIView):
    def post(self, request):
        serializer = FarmerRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        farmer = serializer.save()
        token = AuthToken.create_for_farmer(farmer)
        return Response(
            {
                "id": farmer.id,
                "name": farmer.name,
                "email": farmer.email,
                "phone": farmer.phone,
                "verified": farmer.verified,
                "token": token.key,
                "user_type": "farmer",
            },
            status=status.HTTP_201_CREATED,
        )


class FarmerLoginView(APIView):
    def post(self, request):
        serializer = FarmerLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        farmer = serializer.validated_data["farmer"]
        token = AuthToken.create_for_farmer(farmer)
        return Response(
            {
                "id": farmer.id,
                "name": farmer.name,
                "email": farmer.email,
                "phone": farmer.phone,
                "verified": farmer.verified,
                "token": token.key,
                "user_type": "farmer",
            }
        )


class BuyerRegisterView(APIView):
    def post(self, request):
        serializer = BuyerRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        buyer = serializer.save()
        token = AuthToken.create_for_buyer(buyer)
        return Response(
        {
            "id": buyer.id,
            "name": buyer.name,
            "email": buyer.email,
            "phone": buyer.phone,
            "verified": buyer.verified,
            "wallet_address": buyer.wallet_address,
            "token": token.key,
            "user_type": "buyer",
        },
        status=status.HTTP_201_CREATED,
        )

class BuyerLoginView(APIView):
    def post(self, request):
        serializer = BuyerLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        buyer = serializer.validated_data["buyer"]
        token = AuthToken.create_for_buyer(buyer)
        return Response(
            {
                "id": buyer.id,
                "name": buyer.name,
                "email": buyer.email,
                "phone": buyer.phone,
                "verified": buyer.verified,
                "wallet_address": buyer.wallet_address,
                "token": token.key,
                "user_type": "buyer",
            }
        )


class VerifiedFarmerView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        # Only farmers can create/update their profile
        if getattr(request.user, "user_type", None) != "farmer":
            return Response({"detail": "Only farmers can update their profile"}, status=status.HTTP_403_FORBIDDEN)
        
        farmer_id = getattr(request.user, "id")
        try:
            farmer = Farmer.objects.get(id=farmer_id)
        except Farmer.DoesNotExist:
            return Response({"detail": "Farmer not found"}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = FarmerProfileSerializer(farmer, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated_farmer = serializer.save()
        
        # Return full profile data
        response_data = {
            "id": updated_farmer.id,
            "name": updated_farmer.name,
            "email": updated_farmer.email,
            "phone": updated_farmer.phone,
            "verified": updated_farmer.verified,
            "farm_location": updated_farmer.farm_location,
            "farm_gps_latitude": str(updated_farmer.farm_gps_latitude) if updated_farmer.farm_gps_latitude else None,
            "farm_gps_longitude": str(updated_farmer.farm_gps_longitude) if updated_farmer.farm_gps_longitude else None,
            "land_area": str(updated_farmer.land_area) if updated_farmer.land_area else None,
            "soil_type": updated_farmer.soil_type,
            "crops_grown": updated_farmer.crops_grown,
            "created_at": updated_farmer.created_at,
            "updated_at": updated_farmer.updated_at,
        }
        return Response(response_data, status=status.HTTP_200_OK)

    def get(self, request):
        # Only farmers can view their own profile
        if getattr(request.user, "user_type", None) != "farmer":
            return Response({"detail": "Only farmers can view their profile"}, status=status.HTTP_403_FORBIDDEN)
        
        farmer_id = getattr(request.user, "id")
        try:
            farmer = Farmer.objects.get(id=farmer_id)
        except Farmer.DoesNotExist:
            return Response({"detail": "Farmer not found"}, status=status.HTTP_404_NOT_FOUND)
        
        response_data = {
            "id": farmer.id,
            "name": farmer.name,
            "email": farmer.email,
            "phone": farmer.phone,
            "verified": farmer.verified,
            "farm_location": farmer.farm_location,
            "farm_gps_latitude": str(farmer.farm_gps_latitude) if farmer.farm_gps_latitude else None,
            "farm_gps_longitude": str(farmer.farm_gps_longitude) if farmer.farm_gps_longitude else None,
            "land_area": str(farmer.land_area) if farmer.land_area else None,
            "soil_type": farmer.soil_type,
            "crops_grown": farmer.crops_grown,
            "created_at": farmer.created_at,
            "updated_at": farmer.updated_at,
        }
        return Response(response_data, status=status.HTTP_200_OK)


class VerifiedBuyerView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        # Only buyers can create/update their profile
        if getattr(request.user, "user_type", None) != "buyer":
            return Response({"detail": "Only buyers can update their profile"}, status=status.HTTP_403_FORBIDDEN)
        
        buyer_id = getattr(request.user, "id")
        try:
            buyer = Buyer.objects.get(id=buyer_id)
        except Buyer.DoesNotExist:
            return Response({"detail": "Buyer not found"}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = BuyerProfileSerializer(buyer, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated_buyer = serializer.save()
        
        # Return full profile data
        response_data = {
            "id": updated_buyer.id,
            "name": updated_buyer.name,
            "email": updated_buyer.email,
            "phone": updated_buyer.phone,
            "verified": updated_buyer.verified,
            "business_name": updated_buyer.business_name,
            "business_type": updated_buyer.business_type,
            "location": updated_buyer.location,
            "business_description": updated_buyer.business_description,
            "wallet_address": updated_buyer.wallet_address,
            "created_at": updated_buyer.created_at,
            "updated_at": updated_buyer.updated_at,
        }
        return Response(response_data, status=status.HTTP_200_OK)

    def get(self, request):
        # Only buyers can view their own profile
        if getattr(request.user, "user_type", None) != "buyer":
            return Response({"detail": "Only buyers can view their profile"}, status=status.HTTP_403_FORBIDDEN)
        
        buyer_id = getattr(request.user, "id")
        try:
            buyer = Buyer.objects.get(id=buyer_id)
        except Buyer.DoesNotExist:
            return Response({"detail": "Buyer not found"}, status=status.HTTP_404_NOT_FOUND)
        
        response_data = {
            "id": buyer.id,
            "name": buyer.name,
            "email": buyer.email,
            "phone": buyer.phone,
            "verified": buyer.verified,
            "business_name": buyer.business_name,
            "business_type": buyer.business_type,
            "wallet_address": buyer.wallet_address,
            "location": buyer.location,
            "business_description": buyer.business_description,
            "created_at": buyer.created_at,
            "updated_at": buyer.updated_at,
        }
        return Response(response_data, status=status.HTTP_200_OK)


