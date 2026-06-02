from django.contrib import admin
from django.urls import include, path
from django.http import JsonResponse
from django.conf import settings
from django.conf.urls.static import static


# -------------------------------
# Backend Home Endpoint
# -------------------------------
def api_home(request):
    return JsonResponse({
        "status": "ok",
        "message": "Welcome to AgroSense Backend API",
        "api_base": "/api/"
    })


urlpatterns = [
    path("", api_home, name="api-home"),

    path("admin/", admin.site.urls),

    # ---------------------------
    # Auth & Accounts
    # ---------------------------
    # Correct → /api/... (NOT /api/accounts/accounts/)
    path("api/", include("accounts.urls")),

    # ---------------------------
    # Community (Posts, Comments, Likes)
    # ---------------------------
    # Correct → /api/... (NOT /api/community/community/)
    path("api/", include("community.urls")),

    # ---------------------------
    # Marketplace (Batches, Offers, QR, Blockchain)
    # ---------------------------
    # Correct → /api/... (NOT /api/market/market/)
    path("api/", include("market.urls")),
]


# -------------------------------
# Serve Media & Static Files (DEV only)
# -------------------------------
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
