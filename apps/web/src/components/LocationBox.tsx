import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import * as api from "../api/endpoints";
import type { Facility, SpatialFeature } from "../api/types";
import { parseLatLon, parseMgrs } from "../utils/coordinates";

// Single-field, context-sensitive location input — the web counterpart of
// the desktop client's ui/widgets/location_box.py LocationBox. On blur/
// Enter, typed text is resolved, in order, against: a matching facility, a
// lat/long pair, a USNG/MGRS grid, and finally a geocoded address/POI
// lookup. A GIS object can still be linked explicitly via the adjacent
// button, since picking one from the incident's drawn features is a list
// action rather than something typed.

export interface LocationValue {
  location: string | null;
  location_kind: string;
  location_facility_id: string | null;
  location_geocoded_address: string | null;
  location_latitude: number | null;
  location_longitude: number | null;
  location_feature_id: string | null;
}

export const emptyLocationValue = (text = ""): LocationValue => ({
  location: text,
  location_kind: "free_text",
  location_facility_id: null,
  location_geocoded_address: null,
  location_latitude: null,
  location_longitude: null,
  location_feature_id: null,
});

interface LocationBoxProps {
  incidentId: string;
  value: LocationValue;
  onChange: (patch: LocationValue) => void;
}

function statusFor(v: LocationValue, facilities: Facility[]): string {
  if (v.location_kind === "facility") {
    const facility = facilities.find((f) => f.id === v.location_facility_id);
    if (facility) return `Facility (${facility.facility_type})${facility.address ? ` — ${facility.address}` : ""}`;
    return "Facility";
  }
  if (v.location_kind === "gis_object") return "GIS Object";
  if (v.location_kind === "coordinate" && v.location_latitude != null && v.location_longitude != null) {
    return `(${v.location_latitude.toFixed(6)}, ${v.location_longitude.toFixed(6)})`;
  }
  if (v.location_kind === "geocoded") return "Geocoded address";
  return "";
}

export default function LocationBox({ incidentId, value, onChange }: LocationBoxProps) {
  const [text, setText] = useState(value.location ?? "");
  const [pickerOpen, setPickerOpen] = useState(false);
  const listId = useRef(`location-box-${Math.random().toString(36).slice(2)}`).current;

  const { data: facilities = [] } = useQuery({
    queryKey: ["incident", incidentId, "facilities"],
    queryFn: () => api.listFacilities(incidentId),
    enabled: Boolean(incidentId),
    refetchInterval: 20000,
  });
  const { data: features = [] } = useQuery({
    queryKey: ["incident", incidentId, "gis_features"],
    queryFn: () => api.listSpatialFeatures(incidentId),
    enabled: Boolean(incidentId),
    refetchInterval: 20000,
  });

  const status = statusFor(value, facilities);

  // Resync the editable text if the saved value changes from outside this
  // component (e.g. switching to a different record without remounting).
  useEffect(() => {
    setText(value.location ?? "");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value.location]);

  const matches = useMemo(() => {
    const needle = text.trim().toLowerCase();
    if (!needle) return [];
    return facilities
      .filter((f) => [f.name, f.facility_type, f.address, f.geocoded_address].some((v) => (v ?? "").toLowerCase().includes(needle)))
      .slice(0, 25);
  }, [facilities, text]);

  async function resolve() {
    const trimmed = text.trim();
    if (!trimmed) {
      onChange(emptyLocationValue(""));
      return;
    }
    if (trimmed === (value.location ?? "").trim()) return; // nothing changed since the last resolution

    const exact = facilities.find((f) => f.name.trim().toLowerCase() === trimmed.toLowerCase());
    if (exact) {
      pickFacility(exact);
      return;
    }

    const latlon = parseLatLon(trimmed);
    if (latlon) {
      onChange({
        location: trimmed,
        location_kind: "coordinate",
        location_facility_id: null,
        location_geocoded_address: null,
        location_latitude: latlon.lat,
        location_longitude: latlon.lon,
        location_feature_id: null,
      });
      return;
    }

    const grid = parseMgrs(trimmed);
    if (grid) {
      onChange({
        location: trimmed,
        location_kind: "coordinate",
        location_facility_id: null,
        location_geocoded_address: null,
        location_latitude: grid.lat,
        location_longitude: grid.lon,
        location_feature_id: null,
      });
      return;
    }

    const geocoded = await api.geocodeAddress(trimmed);
    if (geocoded) {
      setText(geocoded.address);
      onChange({
        location: geocoded.address,
        location_kind: "geocoded",
        location_facility_id: null,
        location_geocoded_address: geocoded.address,
        location_latitude: geocoded.latitude,
        location_longitude: geocoded.longitude,
        location_feature_id: null,
      });
      return;
    }

    onChange(emptyLocationValue(trimmed));
  }

  function pickFacility(facility: Facility) {
    setText(facility.name);
    onChange({
      location: facility.name,
      location_kind: "facility",
      location_facility_id: facility.id,
      location_geocoded_address: null,
      location_latitude: facility.latitude,
      location_longitude: facility.longitude,
      location_feature_id: null,
    });
  }

  function pickGisObject(feature: SpatialFeature) {
    const label = feature.label || `Feature ${feature.id}`;
    setText(label);
    onChange({
      location: label,
      location_kind: "gis_object",
      location_facility_id: null,
      location_geocoded_address: null,
      location_latitude: feature.centroid_lat,
      location_longitude: feature.centroid_lon,
      location_feature_id: String(feature.id),
    });
    setPickerOpen(false);
  }

  function clear() {
    setText("");
    onChange(emptyLocationValue(""));
  }

  return (
    <div>
      <div style={{ display: "flex", gap: 8 }}>
        <input
          style={{ flex: 1 }}
          list={listId}
          value={text}
          placeholder="Facility, address, lat/long, or USNG/MGRS grid..."
          onChange={(e) => setText(e.target.value)}
          onBlur={resolve}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              (e.target as HTMLInputElement).blur();
            }
          }}
        />
        <button type="button" className="secondary" style={{ width: "auto" }} onClick={() => setPickerOpen(true)}>
          GIS Object…
        </button>
        {text.trim() && (
          <button type="button" className="secondary" style={{ width: "auto" }} onClick={clear}>
            Clear
          </button>
        )}
      </div>
      <datalist id={listId}>
        {matches.map((f) => (
          <option key={f.id} value={f.name} />
        ))}
      </datalist>
      {status && <div style={{ fontSize: "0.8rem", opacity: 0.7, marginTop: 4 }}>{status}</div>}
      {pickerOpen && (
        <div className="modal-backdrop" onClick={() => setPickerOpen(false)}>
          <div className="modal" style={{ maxWidth: 520 }} onClick={(e) => e.stopPropagation()}>
            <h3>Select GIS Object</h3>
            {features.length === 0 ? (
              <p>No GIS objects are available for this incident.</p>
            ) : (
              <div className="message-list" style={{ maxHeight: 360 }}>
                {features.map((feature) => (
                  <div
                    key={feature.id}
                    className="message"
                    style={{ cursor: "pointer" }}
                    onClick={() => pickGisObject(feature)}
                  >
                    <div className="meta">
                      {[feature.feature_type, feature.geometry_type].filter(Boolean).join(" / ")}
                    </div>
                    <div>{feature.label || `Feature ${feature.id}`}</div>
                  </div>
                ))}
              </div>
            )}
            <div className="modal-actions">
              <button type="button" className="secondary" onClick={() => setPickerOpen(false)}>
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
