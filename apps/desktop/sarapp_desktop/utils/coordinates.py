"""WGS84 <-> UTM/MGRS coordinate conversion helpers.

Implemented as pure-Python math (no pyproj dependency) so the desktop
distributable does not need to bundle PROJ's native data files. Formulas
follow the standard Snyder/NGA transverse Mercator projection used for
UTM, which is accurate to well under a meter across the working range
used here (ground search/incident mapping, not survey-grade geodesy).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

_A = 6378137.0  # WGS84 semi-major axis (m)
_F = 1 / 298.257223563  # WGS84 flattening
_K0 = 0.9996  # UTM scale factor
_E = math.sqrt(_F * (2 - _F))
_E2 = _E * _E
_E4 = _E2 * _E2
_E6 = _E2 * _E4
_EP2 = _E2 / (1 - _E2)

_MGRS_COL_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
_MGRS_ROW_LETTERS = "ABCDEFGHJKLMNPQRSTUV"
_LAT_BANDS = "CDEFGHJKLMNPQRSTUVWXX"  # last entry (X) spans 72-84


@dataclass(frozen=True)
class UTMCoordinate:
    zone_number: int
    zone_letter: str
    easting: float
    northing: float

    def __str__(self) -> str:  # pragma: no cover - convenience only
        return f"{self.zone_number}{self.zone_letter} {self.easting:.0f}E {self.northing:.0f}N"


def _latitude_band(lat: float) -> str:
    if lat < -80 or lat > 84:
        raise ValueError("Latitude out of UTM range (-80 to 84)")
    if lat >= 72:
        return "X"
    index = int((lat + 80) // 8)
    index = max(0, min(index, len(_LAT_BANDS) - 1))
    return _LAT_BANDS[index]


def _zone_number(lat: float, lon: float) -> int:
    zone = int((lon + 180) / 6) + 1
    # Norway/Svalbard irregular zone exceptions.
    if 56 <= lat < 64 and 3 <= lon < 12:
        zone = 32
    if 72 <= lat < 84:
        if 0 <= lon < 9:
            zone = 31
        elif 9 <= lon < 21:
            zone = 33
        elif 21 <= lon < 33:
            zone = 35
        elif 33 <= lon < 42:
            zone = 37
    return zone


def latlon_to_utm(lat: float, lon: float) -> UTMCoordinate:
    """Convert a WGS84 lat/lon (degrees) to a UTM coordinate."""
    if not (-80.0 <= lat <= 84.0):
        raise ValueError("Latitude out of UTM range (-80 to 84)")

    zone_number = _zone_number(lat, lon)
    lon_origin = math.radians((zone_number - 1) * 6 - 180 + 3)
    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon)

    n = _A / math.sqrt(1 - _E2 * math.sin(lat_rad) ** 2)
    t = math.tan(lat_rad) ** 2
    c = _EP2 * math.cos(lat_rad) ** 2
    a = math.cos(lat_rad) * (lon_rad - lon_origin)

    m = _A * (
        (1 - _E2 / 4 - 3 * _E4 / 64 - 5 * _E6 / 256) * lat_rad
        - (3 * _E2 / 8 + 3 * _E4 / 32 + 45 * _E6 / 1024) * math.sin(2 * lat_rad)
        + (15 * _E4 / 256 + 45 * _E6 / 1024) * math.sin(4 * lat_rad)
        - (35 * _E6 / 3072) * math.sin(6 * lat_rad)
    )

    easting = (
        _K0
        * n
        * (
            a
            + (1 - t + c) * a**3 / 6
            + (5 - 18 * t + t**2 + 72 * c - 58 * _EP2) * a**5 / 120
        )
        + 500000.0
    )

    northing = _K0 * (
        m
        + n
        * math.tan(lat_rad)
        * (
            a**2 / 2
            + (5 - t + 9 * c + 4 * c**2) * a**4 / 24
            + (61 - 58 * t + t**2 + 600 * c - 330 * _EP2) * a**6 / 720
        )
    )
    if lat < 0:
        northing += 10000000.0

    return UTMCoordinate(zone_number, _latitude_band(lat), easting, northing)


def utm_to_latlon(zone_number: int, zone_letter: str, easting: float, northing: float) -> tuple[float, float]:
    """Convert a UTM coordinate back to WGS84 lat/lon (degrees)."""
    northern = zone_letter.upper() >= "N"
    x = easting - 500000.0
    y = northing if northern else northing - 10000000.0

    m = y / _K0
    mu = m / (_A * (1 - _E2 / 4 - 3 * _E4 / 64 - 5 * _E6 / 256))

    e1 = (1 - math.sqrt(1 - _E2)) / (1 + math.sqrt(1 - _E2))
    phi1 = (
        mu
        + (3 * e1 / 2 - 27 * e1**3 / 32) * math.sin(2 * mu)
        + (21 * e1**2 / 16 - 55 * e1**4 / 32) * math.sin(4 * mu)
        + (151 * e1**3 / 96) * math.sin(6 * mu)
    )

    n1 = _A / math.sqrt(1 - _E2 * math.sin(phi1) ** 2)
    t1 = math.tan(phi1) ** 2
    c1 = _EP2 * math.cos(phi1) ** 2
    r1 = _A * (1 - _E2) / (1 - _E2 * math.sin(phi1) ** 2) ** 1.5
    d = x / (n1 * _K0)

    lat_rad = phi1 - (n1 * math.tan(phi1) / r1) * (
        d**2 / 2
        - (5 + 3 * t1 + 10 * c1 - 4 * c1**2 - 9 * _EP2) * d**4 / 24
        + (61 + 90 * t1 + 298 * c1 + 45 * t1**2 - 252 * _EP2 - 3 * c1**2) * d**6 / 720
    )
    lon_rad = (
        d
        - (1 + 2 * t1 + c1) * d**3 / 6
        + (5 - 2 * c1 + 28 * t1 - 3 * c1**2 + 8 * _EP2 + 24 * t1**2) * d**5 / 120
    ) / math.cos(phi1)

    lon_origin = math.radians((zone_number - 1) * 6 - 180 + 3)
    lon = math.degrees(lon_rad) + math.degrees(lon_origin)
    lat = math.degrees(lat_rad)
    return lat, lon


def latlon_to_mgrs(lat: float, lon: float, precision: int = 5) -> str:
    """Convert a WGS84 lat/lon to an MGRS grid string.

    precision: number of digits per easting/northing component (0-5),
    e.g. precision=5 -> 1 m resolution, precision=3 -> 100 m resolution.
    """
    precision = max(0, min(5, precision))
    utm = latlon_to_utm(lat, lon)

    col_index = int(utm.easting // 100000) - 1
    col_set = (utm.zone_number - 1) % 3
    col_letter = _MGRS_COL_LETTERS[(col_set * 8 + col_index) % len(_MGRS_COL_LETTERS)]

    row_index = int(utm.northing // 100000) % 20
    row_set = (utm.zone_number - 1) % 2
    row_offset = 5 if row_set == 1 else 0
    row_letter = _MGRS_ROW_LETTERS[(row_index + row_offset) % len(_MGRS_ROW_LETTERS)]

    easting_digits = int(utm.easting % 100000)
    northing_digits = int(utm.northing % 100000)

    def _fmt(value: int) -> str:
        text = f"{value:05d}"
        return text[:precision] if precision > 0 else ""

    grid_zone = f"{utm.zone_number}{utm.zone_letter}"
    hundred_km_id = f"{col_letter}{row_letter}"
    if precision == 0:
        return f"{grid_zone} {hundred_km_id}"
    return f"{grid_zone} {hundred_km_id} {_fmt(easting_digits)} {_fmt(northing_digits)}"


def format_dms(value: float, is_latitude: bool) -> str:
    """Format a decimal-degree coordinate as D° M' S\" with hemisphere suffix."""
    hemisphere = ("N" if value >= 0 else "S") if is_latitude else ("E" if value >= 0 else "W")
    magnitude = abs(value)
    degrees = int(magnitude)
    minutes_full = (magnitude - degrees) * 60
    minutes = int(minutes_full)
    seconds = (minutes_full - minutes) * 60
    return f"{degrees}°{minutes}'{seconds:.2f}\"{hemisphere}"


_DECIMAL_PAIR_RE = re.compile(
    r"^\s*([+-]?\d+(?:\.\d+)?)\s*(?:deg|°)?\s*([NSns])?\s*[,;\s]\s*"
    r"([+-]?\d+(?:\.\d+)?)\s*(?:deg|°)?\s*([EWew])?\s*$"
)

_DMS_COMPONENT_RE = re.compile(
    r"(?P<deg>\d+(?:\.\d+)?)\s*(?:deg|°)?\s*"
    r"(?:(?P<min>\d+(?:\.\d+)?)\s*(?:'|min)?\s*"
    r"(?:(?P<sec>\d+(?:\.\d+)?)\s*(?:\"|sec)?\s*)?)?"
    r"(?P<hemi>[NSEWnsew])?",
    re.IGNORECASE,
)


def parse_latlon(text: str) -> tuple[float, float] | None:
    """Parse free text as a decimal-degree or DMS lat/lon pair.

    Accepts "34.1234, -117.5678", "34.1234 N 117.5678 W", and DMS forms like
    "34°7'22.8\"N 117°27'21.6\"W". Returns None if the text does not look
    like a coordinate pair.
    """
    candidate = (text or "").strip()
    if not candidate:
        return None

    match = _DECIMAL_PAIR_RE.match(candidate)
    if match:
        lat_raw, lat_hemi, lon_raw, lon_hemi = match.groups()
        lat = float(lat_raw)
        lon = float(lon_raw)
        if lat_hemi and lat_hemi.upper() == "S":
            lat = -abs(lat)
        if lon_hemi and lon_hemi.upper() == "W":
            lon = -abs(lon)
        if abs(lat) <= 90 and abs(lon) <= 180:
            return lat, lon
        return None

    return _parse_dms_pair(candidate)


def _parse_dms_pair(text: str) -> tuple[float, float] | None:
    matches = [m for m in _DMS_COMPONENT_RE.finditer(text) if m.group("deg")]
    if len(matches) != 2:
        return None
    values: list[tuple[float, str]] = []
    has_minutes = True
    has_hemi = False
    for m in matches:
        degrees = float(m.group("deg"))
        minutes = float(m.group("min") or 0)
        seconds = float(m.group("sec") or 0)
        hemi = (m.group("hemi") or "").upper()
        has_minutes = has_minutes and m.group("min") is not None
        has_hemi = has_hemi or bool(hemi)
        value = degrees + minutes / 60 + seconds / 3600
        if hemi in ("S", "W"):
            value = -value
        values.append((value, hemi))
    # Require an explicit hemisphere letter or a genuine D-M-S structure, so
    # two bare numbers in ordinary free text (e.g. "Trail 5 / Site 12")
    # are never mistaken for a coordinate pair.
    if not (has_hemi or has_minutes):
        return None
    (first, first_hemi), (second, second_hemi) = values
    if first_hemi in ("E", "W") and second_hemi in ("N", "S"):
        lon, lat = first, second
    else:
        lat, lon = first, second
    if abs(lat) <= 90 and abs(lon) <= 180:
        return lat, lon
    return None


_MGRS_RE = re.compile(
    r"^\s*(\d{1,2})\s*([C-HJ-NP-X])\s*([A-HJ-NP-Z]{2})\s*(\d+)\s*(\d+)?\s*$",
    re.IGNORECASE,
)


def parse_mgrs(text: str) -> tuple[float, float] | None:
    """Parse a USNG/MGRS grid string back to WGS84 lat/lon.

    Accepts spaced ("11S MT 12345 67890") or glued ("11SMT1234567890")
    forms, at any precision from 0 to 5 digits per easting/northing.
    Returns None if the text does not look like a grid reference.
    """
    candidate = (text or "").strip()
    if not candidate:
        return None
    match = _MGRS_RE.match(candidate)
    if not match:
        return None

    zone_number = int(match.group(1))
    if not (1 <= zone_number <= 60):
        return None
    zone_band = match.group(2).upper()
    square = match.group(3).upper()
    digits_a = match.group(4)
    digits_b = match.group(5)
    if digits_b is None:
        if len(digits_a) % 2 != 0:
            return None
        half = len(digits_a) // 2
        digits_a, digits_b = digits_a[:half], digits_a[half:]
    if len(digits_a) != len(digits_b) or len(digits_a) > 5:
        return None

    precision = len(digits_a)
    scale = 10 ** (5 - precision)
    easting_in_square = int(digits_a) * scale if digits_a else 0
    northing_in_square = int(digits_b) * scale if digits_b else 0

    try:
        band_index = _LAT_BANDS.index(zone_band)
    except ValueError:
        return None
    try:
        col_letter_index = _MGRS_COL_LETTERS.index(square[0])
        row_letter_index = _MGRS_ROW_LETTERS.index(square[1])
    except ValueError:
        return None

    col_set = (zone_number - 1) % 3
    col_index = (col_letter_index - col_set * 8) % 24
    if col_index > 7:
        return None
    easting = (col_index + 1) * 100000 + easting_in_square

    row_set = (zone_number - 1) % 2
    row_offset = 5 if row_set == 1 else 0
    row_value = (row_letter_index - row_offset) % 20

    northern = band_index >= 10
    lat_min = band_index * 8 - 80
    lon_center = (zone_number - 1) * 6 - 180 + 3
    probe_lat = min(84.0, lat_min + 0.01) if northern else max(-80.0, lat_min + 0.01)
    try:
        approx_northing = latlon_to_utm(probe_lat, lon_center).northing
    except ValueError:
        return None
    best_cycle = round((approx_northing - row_value * 100000) / 2_000_000)
    candidate_northing = row_value * 100000 + best_cycle * 2_000_000 + northing_in_square
    zone_letter = "N" if northern else "M"  # only the N/S side matters to utm_to_latlon

    try:
        lat, lon = utm_to_latlon(zone_number, zone_letter, easting, candidate_northing)
    except Exception:
        return None
    return lat, lon


__all__ = [
    "UTMCoordinate",
    "latlon_to_utm",
    "utm_to_latlon",
    "latlon_to_mgrs",
    "format_dms",
    "parse_latlon",
    "parse_mgrs",
]
