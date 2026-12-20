"""Marker icon/color choice for point features (CalTopo-style marker editing).

The choice is stored as a small JSON blob in ``SpatialFeature.feature_subtype``
(``{"icon": "<key>", "color": "#rrggbb"}``) rather than as new persisted
columns, since that field already round-trips through the GIS API untouched.
"""

from __future__ import annotations

import json

DEFAULT_ICON_KEY = "pin"
DEFAULT_COLOR_KEY = "red"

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


def decode_marker_icon(feature_subtype: str | None) -> dict[str, str] | None:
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
    color = data.get("color")
    if not isinstance(icon, str) or not isinstance(color, str):
        return None
    return {"icon": icon, "color": color}
