// WGS84 <-> UTM/MGRS helpers, ported from the desktop client's
// utils/coordinates.py (apps/desktop/sarapp_desktop/utils/coordinates.py)
// so the web LocationBox parses lat/long and USNG/MGRS text the same way
// the desktop one does. Pure math, no deps.

const A = 6378137.0; // WGS84 semi-major axis (m)
const F = 1 / 298.257223563; // WGS84 flattening
const K0 = 0.9996; // UTM scale factor
const E = Math.sqrt(F * (2 - F));
const E2 = E * E;
const E4 = E2 * E2;
const E6 = E2 * E4;
const EP2 = E2 / (1 - E2);

const MGRS_COL_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ";
const MGRS_ROW_LETTERS = "ABCDEFGHJKLMNPQRSTUV";
const LAT_BANDS = "CDEFGHJKLMNPQRSTUVWXX"; // last entry (X) spans 72-84

export interface LatLon {
  lat: number;
  lon: number;
}

interface UtmCoordinate {
  zoneNumber: number;
  easting: number;
  northing: number;
}

function latLonToUtm(lat: number, lon: number): UtmCoordinate {
  if (lat < -80 || lat > 84) throw new Error("Latitude out of UTM range (-80 to 84)");

  let zoneNumber = Math.floor((lon + 180) / 6) + 1;
  if (lat >= 56 && lat < 64 && lon >= 3 && lon < 12) zoneNumber = 32;
  if (lat >= 72 && lat < 84) {
    if (lon >= 0 && lon < 9) zoneNumber = 31;
    else if (lon >= 9 && lon < 21) zoneNumber = 33;
    else if (lon >= 21 && lon < 33) zoneNumber = 35;
    else if (lon >= 33 && lon < 42) zoneNumber = 37;
  }

  const lonOrigin = ((zoneNumber - 1) * 6 - 180 + 3) * (Math.PI / 180);
  const latRad = lat * (Math.PI / 180);
  const lonRad = lon * (Math.PI / 180);

  const n = A / Math.sqrt(1 - E2 * Math.sin(latRad) ** 2);
  const t = Math.tan(latRad) ** 2;
  const c = EP2 * Math.cos(latRad) ** 2;
  const aTerm = Math.cos(latRad) * (lonRad - lonOrigin);

  const m =
    A *
    ((1 - E2 / 4 - (3 * E4) / 64 - (5 * E6) / 256) * latRad -
      ((3 * E2) / 8 + (3 * E4) / 32 + (45 * E6) / 1024) * Math.sin(2 * latRad) +
      ((15 * E4) / 256 + (45 * E6) / 1024) * Math.sin(4 * latRad) -
      ((35 * E6) / 3072) * Math.sin(6 * latRad));

  let easting =
    K0 * n * (aTerm + ((1 - t + c) * aTerm ** 3) / 6 + ((5 - 18 * t + t ** 2 + 72 * c - 58 * EP2) * aTerm ** 5) / 120) +
    500000.0;

  let northing =
    K0 *
    (m +
      n *
        Math.tan(latRad) *
        ((aTerm ** 2) / 2 +
          ((5 - t + 9 * c + 4 * c ** 2) * aTerm ** 4) / 24 +
          ((61 - 58 * t + t ** 2 + 600 * c - 330 * EP2) * aTerm ** 6) / 720));
  if (lat < 0) northing += 10000000.0;

  return { zoneNumber, easting, northing };
}

function utmToLatLon(zoneNumber: number, northern: boolean, easting: number, northing: number): LatLon {
  const x = easting - 500000.0;
  const y = northern ? northing : northing - 10000000.0;

  const m = y / K0;
  const mu = m / (A * (1 - E2 / 4 - (3 * E4) / 64 - (5 * E6) / 256));

  const e1 = (1 - Math.sqrt(1 - E2)) / (1 + Math.sqrt(1 - E2));
  const phi1 =
    mu +
    ((3 * e1) / 2 - (27 * e1 ** 3) / 32) * Math.sin(2 * mu) +
    ((21 * e1 ** 2) / 16 - (55 * e1 ** 4) / 32) * Math.sin(4 * mu) +
    ((151 * e1 ** 3) / 96) * Math.sin(6 * mu);

  const n1 = A / Math.sqrt(1 - E2 * Math.sin(phi1) ** 2);
  const t1 = Math.tan(phi1) ** 2;
  const c1 = EP2 * Math.cos(phi1) ** 2;
  const r1 = (A * (1 - E2)) / (1 - E2 * Math.sin(phi1) ** 2) ** 1.5;
  const d = x / (n1 * K0);

  const latRad =
    phi1 -
    ((n1 * Math.tan(phi1)) / r1) *
      ((d ** 2) / 2 -
        ((5 + 3 * t1 + 10 * c1 - 4 * c1 ** 2 - 9 * EP2) * d ** 4) / 24 +
        ((61 + 90 * t1 + 298 * c1 + 45 * t1 ** 2 - 252 * EP2 - 3 * c1 ** 2) * d ** 6) / 720);
  const lonRad =
    (d -
      ((1 + 2 * t1 + c1) * d ** 3) / 6 +
      ((5 - 2 * c1 + 28 * t1 - 3 * c1 ** 2 + 8 * EP2 + 24 * t1 ** 2) * d ** 5) / 120) /
    Math.cos(phi1);

  const lonOrigin = ((zoneNumber - 1) * 6 - 180 + 3) * (Math.PI / 180);
  const lon = (lonRad * 180) / Math.PI + (lonOrigin * 180) / Math.PI;
  const lat = (latRad * 180) / Math.PI;
  return { lat, lon };
}

const DECIMAL_PAIR_RE =
  /^\s*([+-]?\d+(?:\.\d+)?)\s*(?:deg|°)?\s*([NSns])?\s*[,;\s]\s*([+-]?\d+(?:\.\d+)?)\s*(?:deg|°)?\s*([EWew])?\s*$/;

const DMS_COMPONENT_RE =
  /(?<deg>\d+(?:\.\d+)?)\s*(?:deg|°)?\s*(?:(?<min>\d+(?:\.\d+)?)\s*(?:'|min)?\s*(?:(?<sec>\d+(?:\.\d+)?)\s*(?:"|sec)?\s*)?)?(?<hemi>[NSEWnsew])?/gi;

/**
 * Parse free text as a decimal-degree or DMS lat/lon pair. Accepts
 * "34.1234, -117.5678", "34.1234 N 117.5678 W", and DMS forms like
 * `34°7'22.8"N 117°27'21.6"W`. Returns null if the text does not look like
 * a coordinate pair.
 */
export function parseLatLon(text: string): LatLon | null {
  const candidate = (text ?? "").trim();
  if (!candidate) return null;

  const match = DECIMAL_PAIR_RE.exec(candidate);
  if (match) {
    const [, latRaw, latHemi, lonRaw, lonHemi] = match;
    let lat = parseFloat(latRaw);
    let lon = parseFloat(lonRaw);
    if (latHemi && latHemi.toUpperCase() === "S") lat = -Math.abs(lat);
    if (lonHemi && lonHemi.toUpperCase() === "W") lon = -Math.abs(lon);
    if (Math.abs(lat) <= 90 && Math.abs(lon) <= 180) return { lat, lon };
    return null;
  }

  return parseDmsPair(candidate);
}

function parseDmsPair(text: string): LatLon | null {
  const matches = [...text.matchAll(DMS_COMPONENT_RE)].filter((m) => m.groups?.deg);
  if (matches.length !== 2) return null;

  let hasMinutes = true;
  let hasHemi = false;
  const values: { value: number; hemi: string }[] = [];
  for (const m of matches) {
    const degrees = parseFloat(m.groups!.deg);
    const minutes = parseFloat(m.groups!.min ?? "0");
    const seconds = parseFloat(m.groups!.sec ?? "0");
    const hemi = (m.groups!.hemi ?? "").toUpperCase();
    hasMinutes = hasMinutes && m.groups!.min !== undefined;
    hasHemi = hasHemi || Boolean(hemi);
    let value = degrees + minutes / 60 + seconds / 3600;
    if (hemi === "S" || hemi === "W") value = -value;
    values.push({ value, hemi });
  }
  // Require an explicit hemisphere letter or a genuine D-M-S structure, so
  // two bare numbers in ordinary free text (e.g. "Trail 5 / Site 12") are
  // never mistaken for a coordinate pair.
  if (!hasHemi && !hasMinutes) return null;

  const [first, second] = values;
  let lat: number;
  let lon: number;
  if ((first.hemi === "E" || first.hemi === "W") && (second.hemi === "N" || second.hemi === "S")) {
    lon = first.value;
    lat = second.value;
  } else {
    lat = first.value;
    lon = second.value;
  }
  if (Math.abs(lat) <= 90 && Math.abs(lon) <= 180) return { lat, lon };
  return null;
}

const MGRS_RE = /^\s*(\d{1,2})\s*([C-HJ-NP-X])\s*([A-HJ-NP-Z]{2})\s*(\d+)\s*(\d+)?\s*$/i;

/**
 * Parse a USNG/MGRS grid string back to WGS84 lat/lon. Accepts spaced
 * ("11S MT 12345 67890") or glued ("11SMT1234567890") forms, at any
 * precision from 0 to 5 digits per easting/northing. Returns null if the
 * text does not look like a grid reference.
 */
export function parseMgrs(text: string): LatLon | null {
  const candidate = (text ?? "").trim();
  if (!candidate) return null;
  const match = MGRS_RE.exec(candidate);
  if (!match) return null;

  const zoneNumber = parseInt(match[1], 10);
  if (zoneNumber < 1 || zoneNumber > 60) return null;
  const square = match[3].toUpperCase();
  let digitsA = match[4];
  let digitsB = match[5];
  if (digitsB === undefined) {
    if (digitsA.length % 2 !== 0) return null;
    const half = digitsA.length / 2;
    digitsB = digitsA.slice(half);
    digitsA = digitsA.slice(0, half);
  }
  if (digitsA.length !== digitsB.length || digitsA.length > 5) return null;

  const precision = digitsA.length;
  const scale = 10 ** (5 - precision);
  const eastingInSquare = digitsA ? parseInt(digitsA, 10) * scale : 0;
  const northingInSquare = digitsB ? parseInt(digitsB, 10) * scale : 0;

  const bandIndex = LAT_BANDS.indexOf(match[2].toUpperCase());
  if (bandIndex < 0) return null;
  const colLetterIndex = MGRS_COL_LETTERS.indexOf(square[0]);
  const rowLetterIndex = MGRS_ROW_LETTERS.indexOf(square[1]);
  if (colLetterIndex < 0 || rowLetterIndex < 0) return null;

  const colSet = (zoneNumber - 1) % 3;
  const colIndex = (((colLetterIndex - colSet * 8) % 24) + 24) % 24;
  if (colIndex > 7) return null;
  const easting = (colIndex + 1) * 100000 + eastingInSquare;

  const rowSet = (zoneNumber - 1) % 2;
  const rowOffset = rowSet === 1 ? 5 : 0;
  const rowValue = (((rowLetterIndex - rowOffset) % 20) + 20) % 20;

  const northern = bandIndex >= 10;
  const latMin = bandIndex * 8 - 80;
  const lonCenter = (zoneNumber - 1) * 6 - 180 + 3;
  const probeLat = northern ? Math.min(84.0, latMin + 0.01) : Math.max(-80.0, latMin + 0.01);

  let approxNorthing: number;
  try {
    approxNorthing = latLonToUtm(probeLat, lonCenter).northing;
  } catch {
    return null;
  }
  const bestCycle = Math.round((approxNorthing - rowValue * 100000) / 2_000_000);
  const candidateNorthing = rowValue * 100000 + bestCycle * 2_000_000 + northingInSquare;

  try {
    return utmToLatLon(zoneNumber, northern, easting, candidateNorthing);
  } catch {
    return null;
  }
}
