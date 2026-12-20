"""Custom marker icon images (SARTopo-style), stored as incident attachments.

Mirrors the existing task-attachment pattern (modules/operations/taskings/
attachments.py): the image's bytes live in the shared GridFS-backed
attachments collection, and the GIS feature only carries a reference
(attachment id) in its `feature_subtype` icon config.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from utils import incident_context
from utils.api_client import api_client

OWNER_TYPE = "gis_feature_icon"
MAX_ICON_BYTES = 2 * 1024 * 1024  # 2 MB: plenty for a marker glyph


def _incident_id() -> str:
    incident_id = incident_context.get_active_incident_id()
    if not incident_id:
        raise RuntimeError("No active incident")
    return str(incident_id)


def upload_marker_icon(feature_id: int, source_path: str, uploaded_by: str | None = None) -> dict[str, Any]:
    """Uploads an image file and returns its attachment doc (id, filename, ...)."""
    src = Path(source_path)
    if not src.exists() or not src.is_file():
        raise FileNotFoundError(f"File not found: {source_path}")
    if src.stat().st_size > MAX_ICON_BYTES:
        raise ValueError(f"Icon image is too large (max {MAX_ICON_BYTES // (1024 * 1024)} MB)")
    incident_id = _incident_id()
    return api_client.post_file(
        f"/api/incidents/{incident_id}/attachments",
        file_path=str(src),
        data={
            "owner_type": OWNER_TYPE,
            "owner_id": str(int(feature_id)),
            "category": "Marker Icon",
            "uploaded_by": uploaded_by,
        },
    )


def marker_icon_download_url(attachment_id: int) -> str | None:
    """Full HTTP URL the map's embedded browser can load as an <img> src."""
    try:
        incident_id = _incident_id()
    except RuntimeError:
        return None
    return f"{api_client.base_url}/api/incidents/{incident_id}/attachments/{int(attachment_id)}/download"


__all__ = ["OWNER_TYPE", "upload_marker_icon", "marker_icon_download_url"]
