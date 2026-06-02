from __future__ import annotations

import os
from django.conf import settings
import qrcode


def ensure_media_dir() -> str:
    """
    Ensures MEDIA_ROOT exists and returns the absolute path.
    Prevents runtime crashes due to missing directories.
    """
    media_dir = settings.MEDIA_ROOT
    os.makedirs(media_dir, exist_ok=True)
    return media_dir


def generate_batch_qr(batch_id: int) -> str:
    """
    Generates a QR code for the batch.
    The QR links to the PUBLIC batch endpoint:
    /api/market/public/batch/<id>/

    Returns a full URL to the saved QR image (MEDIA URL).
    """
    # Ensure directory exists
    media_dir = ensure_media_dir()

    # Correct public batch URL
    #qr_target_url = f"/api/market/public/batch/{batch_id}/"
    qr_target_url = f"http://localhost:8081/scan/{batch_id}"

    # Generate QR with URL only (cleaner)
    img = qrcode.make(qr_target_url)

    # Filename
    filename = f"batch_{batch_id}_qr.png"
    filepath = os.path.join(media_dir, filename)

    # Save QR to MEDIA_ROOT
    img.save(filepath)

    # Build final accessible media URL
    media_url = settings.MEDIA_URL
    if not media_url.endswith("/"):
        media_url += "/"

    return f"{media_url}{filename}"
