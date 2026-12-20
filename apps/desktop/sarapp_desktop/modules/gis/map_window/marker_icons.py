"""Marker icon/color choice for point features (CalTopo/SARTopo-style editing).

The choice is stored as a small JSON blob in ``SpatialFeature.feature_subtype``
(``{"icon": "<key>", "color": "#rrggbb"}`` for a built-in shape, or
``{"icon": "custom", "attachment_id": <int>}`` for a user-uploaded image)
rather than as new persisted columns, since that field already round-trips
through the GIS API untouched.
"""

from __future__ import annotations

import json

DEFAULT_ICON_KEY = "pin"
DEFAULT_COLOR_KEY = "red"
CUSTOM_ICON_KEY = "custom"

# Keys match the `markerShapeSvg` cases in map_canvas.py's Leaflet template.
MARKER_ICON_SHAPES: dict[str, str] = {
    "pin": "Pin",
    "dot": "Dot",
    "square": "Square",
    "triangle": "Triangle",
    "diamond": "Diamond",
    "star": "Star",
    "cross": "Cross",
    "flag": "Flag",
}


def encode_marker_icon(icon_key: str, color_hex: str) -> str:
    return json.dumps({"icon": icon_key, "color": color_hex})


def encode_custom_marker_icon(attachment_id: int) -> str:
    return json.dumps({"icon": CUSTOM_ICON_KEY, "attachment_id": int(attachment_id)})


def decode_marker_icon(feature_subtype: str | None) -> dict[str, object] | None:
    """Best-effort parse; returns None for plain/legacy subtype text."""
    if not feature_subtype:
        return None
    try:
        data = json.loads(feature_subtype)
    except (TypeError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    icon = data.get("icon")
    if not isinstance(icon, str):
        return None
    if icon == CUSTOM_ICON_KEY:
        attachment_id = data.get("attachment_id")
        if not isinstance(attachment_id, int):
            return None
        return {"icon": icon, "attachment_id": attachment_id}
    color = data.get("color")
    if not isinstance(color, str):
        return None
    return {"icon": icon, "color": color}
