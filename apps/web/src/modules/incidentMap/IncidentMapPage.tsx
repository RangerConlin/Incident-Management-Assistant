import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import {
  AlertTriangle,
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  Circle,
  CircleDashed,
  CircleDot,
  Compass,
  Crosshair,
  Fingerprint,
  Grid3x3,
  Hand,
  Hexagon,
  Layers,
  LocateFixed,
  Maximize,
  Minus,
  MapPin,
  Move,
  MousePointer2,
  RefreshCw,
  Route,
  Ruler,
  Search,
  Shapes,
  Square,
  Target,
  Trash2,
  X,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { useSession } from "../../auth/SessionContext";
import type { SpatialFeature } from "../../api/types";
import { parseWkt } from "./wkt";
import { useArchiveSpatialFeature, useCreateSpatialFeature, useSpatialFeatures } from "./hooks";
import "./incidentMap.css";

type RibbonTab = "home" | "incident" | "file" | "layers" | "view";
type BottomTab = "feature-table" | "search-results" | "coordinates" | "timeline" | "downloads" | "log";
type Basemap = "osm" | "topo";

// Point/area placement kinds — covers both the Home tab's Quick Add group
// (mirrors QUICK_ADD_KINDS in desktop's modules/gis/map_window/tools/quick_add_tool.py)
// and the Incident tab's Operational Points group (mirrors OPERATIONAL_POINT_TYPES'
// primary entries in modules/gis/map_window/operational_point_types.py). Only one
// can ever be armed at a time, same as desktop's mutually-exclusive tool controllers.
type PlacementKind = "marker" | "hazard" | "clue" | "task_area" | "lz" | "access_pt" | "roadblock" | "medical" | "comms_site";

interface PlacementDef {
  featureType: string;
  layerKey: string;
  styleKey: string;
  label: string;
  icon: typeof MapPin;
  sourceModule: string;
  sourceRecordType: string;
  isArea?: boolean;
}

const PLACEMENT_DEFS: Record<PlacementKind, PlacementDef> = {
  marker: { featureType: "planning_sketch", layerKey: "planning_overlays", styleKey: "planning_sketch", label: "Marker", icon: MapPin, sourceModule: "gis.web_incident_map.quick_add", sourceRecordType: "quick_add" },
  hazard: { featureType: "hazard_zone", layerKey: "hazards", styleKey: "hazard", label: "Hazard", icon: AlertTriangle, sourceModule: "gis.web_incident_map.quick_add", sourceRecordType: "quick_add" },
  clue: { featureType: "clue", layerKey: "clues", styleKey: "clue", label: "Clue", icon: Fingerprint, sourceModule: "gis.web_incident_map.quick_add", sourceRecordType: "quick_add" },
  task_area: { featureType: "task_area", layerKey: "tasks", styleKey: "task_area", label: "Task Area", icon: Hexagon, sourceModule: "gis.web_incident_map.quick_add", sourceRecordType: "quick_add", isArea: true },
  lz: { featureType: "landing_zone", layerKey: "logistics_sites", styleKey: "landing_zone", label: "LZ", icon: MapPin, sourceModule: "gis.web_incident_map", sourceRecordType: "operational_point" },
  access_pt: { featureType: "check_in_point", layerKey: "comm_sites", styleKey: "checkin", label: "Access Pt", icon: MapPin, sourceModule: "gis.web_incident_map", sourceRecordType: "operational_point" },
  roadblock: { featureType: "roadblock", layerKey: "assignments", styleKey: "roadblock", label: "Roadblock", icon: MapPin, sourceModule: "gis.web_incident_map", sourceRecordType: "operational_point" },
  medical: { featureType: "med_unit_location", layerKey: "logistics_sites", styleKey: "med_unit", label: "Medical", icon: MapPin, sourceModule: "gis.web_incident_map", sourceRecordType: "operational_point" },
  comms_site: { featureType: "repeater_site", layerKey: "comm_sites", styleKey: "repeater", label: "Comms Site", icon: MapPin, sourceModule: "gis.web_incident_map", sourceRecordType: "operational_point" },
};

const QUICK_ADD_KINDS: PlacementKind[] = ["marker", "hazard", "clue", "task_area"];
const OPERATIONAL_POINT_KINDS: PlacementKind[] = ["lz", "access_pt", "roadblock", "medical", "comms_site"];

const TASK_AREA_HALF_WIDTH_M = 75;

// Approximate meters-to-degrees square (not a true UTM projection like
// desktop's quick_add_tool.py uses) — fine for a quick-add placeholder area.
function squarePolygonWkt(lat: number, lon: number, halfWidthM: number) {
  const metersPerDegLat = 111_320;
  const metersPerDegLon = 111_320 * Math.cos((lat * Math.PI) / 180);
  const dLat = halfWidthM / metersPerDegLat;
  const dLon = halfWidthM / Math.max(metersPerDegLon, 1);
  const corners: [number, number][] = [
    [lat - dLat, lon - dLon],
    [lat - dLat, lon + dLon],
    [lat + dLat, lon + dLon],
    [lat + dLat, lon - dLon],
    [lat - dLat, lon - dLon],
  ];
  const wkt = `POLYGON((${corners.map(([cLat, cLon]) => `${cLon.toFixed(7)} ${cLat.toFixed(7)}`).join(", ")}))`;
  const lats = corners.map((c) => c[0]);
  const lons = corners.map((c) => c[1]);
  return {
    wkt,
    bounds: { minLat: Math.min(...lats), minLon: Math.min(...lons), maxLat: Math.max(...lats), maxLon: Math.max(...lons) },
  };
}

function buildPlacementFeatureBody(
  kind: PlacementKind,
  lat: number,
  lon: number,
  username: string | null
): Record<string, unknown> {
  const def = PLACEMENT_DEFS[kind];
  const { wkt, bounds } = def.isArea
    ? squarePolygonWkt(lat, lon, TASK_AREA_HALF_WIDTH_M)
    : {
        wkt: `POINT(${lon.toFixed(7)} ${lat.toFixed(7)})`,
        bounds: { minLat: lat, minLon: lon, maxLat: lat, maxLon: lon },
      };
  return {
    feature_type: def.featureType,
    geometry_type: def.isArea ? "POLYGON" : "POINT",
    label: def.label,
    status: "active",
    source_module: def.sourceModule,
    source_record_type: def.sourceRecordType,
    source_record_id: "",
    geometry_wkt: wkt,
    centroid_lat: lat,
    centroid_lon: lon,
    bbox_min_lat: bounds.minLat,
    bbox_min_lon: bounds.minLon,
    bbox_max_lat: bounds.maxLat,
    bbox_max_lon: bounds.maxLon,
    is_planning_only: false,
    is_visible: true,
    is_locked: false,
    layer_key: def.layerKey,
    style_key: def.styleKey,
    created_by: username,
    updated_by: username,
  };
}

// Manually-drawn operational lines/areas — mirrors the "primary" entries of
// OPERATIONAL_LINE_TYPES / OPERATIONAL_AREA_TYPES in desktop's
// modules/gis/map_window/operational_geometry_types.py, using the same
// default layer/style keys from feature_registry.py.
type DrawKind = "containment" | "route" | "task_route" | "op_task_area" | "assignment" | "sketch_point" | "sketch_line" | "sketch_polygon" | "sketch_rectangle";

// "shape" controls how collected vertices become WKT; it's finer-grained
// than the API's geometry_type (e.g. a rectangle is still a POLYGON).
type DrawShape = "point" | "line" | "polygon" | "rectangle";

interface DrawDef {
  featureType: string;
  geometryType: "POINT" | "LINE" | "POLYGON";
  shape: DrawShape;
  layerKey: string;
  styleKey: string;
  label: string;
  icon: typeof Route;
  minVertices: number;
  autoFinishAt?: number;
  // Generic sketches (desktop's Draw group) all become a PLANNING_SKETCH
  // feature tagged with the drawing tool as its subtype, matching
  // incident_map_window.py's _on_draw_completed — distinct from the typed
  // Operational Lines/Areas above.
  sketchSubtype?: string;
  featureLabel?: string;
}

const DRAW_DEFS: Record<DrawKind, DrawDef> = {
  containment: { featureType: "containment_line", geometryType: "LINE", shape: "line", layerKey: "planning_overlays", styleKey: "containment", label: "Containment", icon: Route, minVertices: 2 },
  route: { featureType: "route", geometryType: "LINE", shape: "line", layerKey: "planning_overlays", styleKey: "route", label: "Route", icon: Route, minVertices: 2 },
  task_route: { featureType: "task_route", geometryType: "LINE", shape: "line", layerKey: "tasks", styleKey: "task_route", label: "Task Route", icon: Route, minVertices: 2 },
  op_task_area: { featureType: "task_area", geometryType: "POLYGON", shape: "polygon", layerKey: "tasks", styleKey: "task_area", label: "Task Area", icon: Hexagon, minVertices: 3 },
  assignment: { featureType: "assignment_area", geometryType: "POLYGON", shape: "polygon", layerKey: "assignments", styleKey: "assignment_area", label: "Assignment", icon: Hexagon, minVertices: 3 },
  sketch_point: { featureType: "planning_sketch", geometryType: "POINT", shape: "point", layerKey: "planning_overlays", styleKey: "planning_sketch", label: "Point", icon: Circle, minVertices: 1, autoFinishAt: 1, sketchSubtype: "draw_point", featureLabel: "Point sketch" },
  sketch_line: { featureType: "planning_sketch", geometryType: "LINE", shape: "line", layerKey: "planning_overlays", styleKey: "planning_sketch", label: "Line", icon: Minus, minVertices: 2, sketchSubtype: "draw_line", featureLabel: "Line sketch" },
  sketch_polygon: { featureType: "planning_sketch", geometryType: "POLYGON", shape: "polygon", layerKey: "planning_overlays", styleKey: "planning_sketch", label: "Polygon", icon: Shapes, minVertices: 3, sketchSubtype: "draw_polygon", featureLabel: "Polygon sketch" },
  sketch_rectangle: { featureType: "planning_sketch", geometryType: "POLYGON", shape: "rectangle", layerKey: "planning_overlays", styleKey: "planning_sketch", label: "Rectangle", icon: Square, minVertices: 2, autoFinishAt: 2, sketchSubtype: "draw_rectangle", featureLabel: "Rectangle sketch" },
};

const OPERATIONAL_LINE_KINDS: DrawKind[] = ["containment", "route", "task_route"];
const OPERATIONAL_AREA_KINDS: DrawKind[] = ["op_task_area", "assignment"];
const SKETCH_KINDS: DrawKind[] = ["sketch_point", "sketch_line", "sketch_polygon", "sketch_rectangle"];

function lineToWkt(vertices: L.LatLng[]): string {
  return `LINESTRING(${vertices.map((v) => `${v.lng.toFixed(7)} ${v.lat.toFixed(7)}`).join(", ")})`;
}

function ringToWkt(ring: L.LatLng[]): string {
  const closed = [...ring];
  const first = closed[0];
  const last = closed[closed.length - 1];
  if (first.lat !== last.lat || first.lng !== last.lng) closed.push(first);
  return `POLYGON((${closed.map((v) => `${v.lng.toFixed(7)} ${v.lat.toFixed(7)}`).join(", ")}))`;
}

function polygonToWkt(vertices: L.LatLng[]): string {
  return ringToWkt(vertices);
}

// Builds the rectangle whose corners are the bbox of the collected points
// (any two opposite corners work), mirroring desktop's rectangle_to_wkt.
function rectangleToWkt(vertices: L.LatLng[]): string {
  const lats = vertices.map((v) => v.lat);
  const lons = vertices.map((v) => v.lng);
  const sw = L.latLng(Math.min(...lats), Math.min(...lons));
  const ne = L.latLng(Math.max(...lats), Math.max(...lons));
  return ringToWkt([sw, L.latLng(sw.lat, ne.lng), ne, L.latLng(ne.lat, sw.lng)]);
}

// Length-weighted midpoint (line) / area-weighted centroid via the shoelace
// formula (polygon, rectangle) — mirrors feature_builder.py's centroid_lonlat.
// A single point is its own centroid (handled by the fallback below).
function drawnCentroid(shape: DrawShape, vertices: L.LatLng[]): { lat: number; lon: number } {
  const fallback = {
    lat: vertices.reduce((s, v) => s + v.lat, 0) / vertices.length,
    lon: vertices.reduce((s, v) => s + v.lng, 0) / vertices.length,
  };
  if (shape === "polygon" || shape === "rectangle") {
    const ring = [...vertices];
    if (ring[0].lat !== ring[ring.length - 1].lat || ring[0].lng !== ring[ring.length - 1].lng) ring.push(ring[0]);
    let area2 = 0, cx = 0, cy = 0;
    for (let i = 0; i < ring.length - 1; i++) {
      const x0 = ring[i].lng, y0 = ring[i].lat, x1 = ring[i + 1].lng, y1 = ring[i + 1].lat;
      const cross = x0 * y1 - x1 * y0;
      area2 += cross;
      cx += (x0 + x1) * cross;
      cy += (y0 + y1) * cross;
    }
    if (Math.abs(area2) < 1e-18) return fallback;
    return { lon: cx / (3 * area2), lat: cy / (3 * area2) };
  }
  let total = 0, mx = 0, my = 0;
  for (let i = 0; i < vertices.length - 1; i++) {
    const x0 = vertices[i].lng, y0 = vertices[i].lat, x1 = vertices[i + 1].lng, y1 = vertices[i + 1].lat;
    const length = Math.hypot(x1 - x0, y1 - y0);
    total += length;
    mx += ((x0 + x1) / 2) * length;
    my += ((y0 + y1) / 2) * length;
  }
  if (total < 1e-12) return fallback;
  return { lon: mx / total, lat: my / total };
}

function drawnGeometryWkt(shape: DrawShape, vertices: L.LatLng[]): string {
  if (shape === "point") return `POINT(${vertices[0].lng.toFixed(7)} ${vertices[0].lat.toFixed(7)})`;
  if (shape === "line") return lineToWkt(vertices);
  if (shape === "rectangle") return rectangleToWkt(vertices);
  return polygonToWkt(vertices);
}

function buildDrawnFeatureBody(kind: DrawKind, vertices: L.LatLng[], username: string | null): Record<string, unknown> {
  const def = DRAW_DEFS[kind];
  const wkt = drawnGeometryWkt(def.shape, vertices);
  const { lat, lon } = drawnCentroid(def.shape, vertices);
  const lats = vertices.map((v) => v.lat);
  const lons = vertices.map((v) => v.lng);
  const isSketch = def.sketchSubtype != null;
  return {
    feature_type: def.featureType,
    feature_subtype: def.sketchSubtype ?? null,
    geometry_type: def.geometryType,
    label: def.featureLabel ?? def.label,
    status: "active",
    source_module: "gis.web_incident_map",
    source_record_type: isSketch ? "drawing" : "operational_geometry",
    source_record_id: "",
    geometry_wkt: wkt,
    centroid_lat: lat,
    centroid_lon: lon,
    bbox_min_lat: Math.min(...lats),
    bbox_min_lon: Math.min(...lons),
    bbox_max_lat: Math.max(...lats),
    bbox_max_lon: Math.max(...lons),
    is_planning_only: isSketch,
    is_visible: true,
    is_locked: false,
    layer_key: def.layerKey,
    style_key: def.styleKey,
    created_by: username,
    updated_by: username,
  };
}

const BASEMAPS: Record<Basemap, { label: string; url: string; attribution: string }> = {
  osm: {
    label: "OpenStreetMap",
    url: "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  },
  topo: {
    label: "OpenTopoMap",
    url: "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
    attribution: '&copy; OpenStreetMap contributors, SRTM | &copy; <a href="https://opentopomap.org">OpenTopoMap</a>',
  },
};

const DEFAULT_CENTER: [number, number] = [39.8283, -98.5795]; // CONUS fallback until features/incident load
const DEFAULT_ZOOM = 4;

function formatDms(value: number, isLat: boolean): string {
  const hemisphere = isLat ? (value >= 0 ? "N" : "S") : value >= 0 ? "E" : "W";
  const abs = Math.abs(value);
  const degrees = Math.floor(abs);
  const minutesFull = (abs - degrees) * 60;
  const minutes = Math.floor(minutesFull);
  const seconds = (minutesFull - minutes) * 60;
  return `${degrees}°${minutes}'${seconds.toFixed(1)}"${hemisphere}`;
}

function timestamp(): string {
  return new Date().toLocaleTimeString("en-US", { hour12: false });
}

export default function IncidentMapPage() {
  const navigate = useNavigate();
  const { incidentId, user } = useSession();
  const { data: features = [], isLoading } = useSpatialFeatures(incidentId!);
  const archiveFeature = useArchiveSpatialFeature(incidentId!);
  const createFeature = useCreateSpatialFeature(incidentId!);

  const [ribbonTab, setRibbonTab] = useState<RibbonTab>("home");
  const [bottomTab, setBottomTab] = useState<BottomTab>("feature-table");
  const [bottomCollapsed, setBottomCollapsed] = useState(false);
  const [selectedFeatureId, setSelectedFeatureId] = useState<number | null>(null);
  const [basemap, setBasemap] = useState<Basemap>("osm");
  // Visual parity with desktop's Pan/Select tool buttons only — dragging the
  // map always pans and clicking a feature always selects it either way, so
  // this toggle doesn't change map behavior yet.
  const [navTool, setNavTool] = useState<"pan" | "select">("pan");
  const [searchText, setSearchText] = useState("");
  const [searchResults, setSearchResults] = useState<SpatialFeature[]>([]);
  const [coordLat, setCoordLat] = useState("");
  const [coordLon, setCoordLon] = useState("");
  const [goToReadout, setGoToReadout] = useState<string | null>(null);
  const [cursor, setCursor] = useState<{ lat: number; lon: number } | null>(null);
  const [zoom, setZoom] = useState(DEFAULT_ZOOM);
  const [log, setLog] = useState<string[]>([]);
  const [placementKind, setPlacementKind] = useState<PlacementKind | null>(null);
  const [drawKind, setDrawKind] = useState<DrawKind | null>(null);
  const [drawVertexCount, setDrawVertexCount] = useState(0);

  const appendLog = (message: string) => setLog((prev) => [...prev, `[${timestamp()}] ${message}`]);

  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const tileLayerRef = useRef<L.TileLayer | null>(null);
  const featureLayerGroupRef = useRef<L.LayerGroup | null>(null);
  const layersByFeatureIdRef = useRef<Map<number, L.Path>>(new Map());
  const extentHistoryRef = useRef<{ stack: L.LatLngBounds[]; index: number }>({ stack: [], index: -1 });

  // The map-click listener below is attached once on mount, so it reads
  // armed state and callbacks through this ref rather than closing over
  // values that would go stale.
  const placementLiveRef = useRef<{
    kind: PlacementKind | null;
    mutate: typeof createFeature.mutate;
    appendLog: (message: string) => void;
    username: string | null;
  }>({ kind: null, mutate: createFeature.mutate, appendLog, username: user?.username ?? null });
  useEffect(() => {
    placementLiveRef.current = { kind: placementKind, mutate: createFeature.mutate, appendLog, username: user?.username ?? null };
  });

  // Vertices collected so far for an armed Operational Line/Area draw, plus
  // the dashed preview layer showing them on the map. Both are refs (not
  // state) because they're mutated on every click without needing to
  // re-render the ribbon — only drawVertexCount (for the Finish/cancel hint)
  // is state.
  const drawVerticesRef = useRef<L.LatLng[]>([]);
  const drawPreviewLayerRef = useRef<L.LayerGroup | null>(null);
  const drawLiveRef = useRef<{
    kind: DrawKind | null;
    mutate: typeof createFeature.mutate;
    appendLog: (message: string) => void;
    username: string | null;
  }>({ kind: null, mutate: createFeature.mutate, appendLog, username: user?.username ?? null });
  useEffect(() => {
    drawLiveRef.current = { kind: drawKind, mutate: createFeature.mutate, appendLog, username: user?.username ?? null };
  });

  const clearDraw = () => {
    drawVerticesRef.current = [];
    setDrawVertexCount(0);
    setDrawKind(null);
    drawPreviewLayerRef.current?.clearLayers();
    mapRef.current?.doubleClickZoom.enable();
  };

  const armPlacement = (kind: PlacementKind | null) => {
    if (kind) clearDraw();
    setPlacementKind(kind);
  };

  const armDraw = (kind: DrawKind) => {
    setPlacementKind(null);
    drawVerticesRef.current = [];
    setDrawVertexCount(0);
    drawPreviewLayerRef.current?.clearLayers();
    mapRef.current?.doubleClickZoom.disable();
    setDrawKind(kind);
  };

  const redrawPreview = () => {
    const group = drawPreviewLayerRef.current;
    if (!group) return;
    group.clearLayers();
    const vertices = drawVerticesRef.current;
    if (vertices.length === 0) return;
    if (vertices.length > 1) {
      L.polyline(vertices, { color: "#5b9bd5", weight: 2, dashArray: "6 4" }).addTo(group);
    }
    for (const v of vertices) {
      L.circleMarker(v, { radius: 4, color: "#5b9bd5", weight: 2, fillColor: "#fff", fillOpacity: 1 }).addTo(group);
    }
  };

  const finishDraw = () => {
    const kind = drawLiveRef.current.kind;
    const vertices = drawVerticesRef.current;
    if (!kind) return;
    const def = DRAW_DEFS[kind];
    if (vertices.length < def.minVertices) {
      appendLog(`${def.label} needs at least ${def.minVertices} points — click to add more, or Esc to cancel.`);
      return;
    }
    const body = buildDrawnFeatureBody(kind, vertices, drawLiveRef.current.username);
    drawLiveRef.current.mutate(body, {
      onSuccess: () => drawLiveRef.current.appendLog(`Created ${def.label}.`),
      onError: () => drawLiveRef.current.appendLog(`Could not create the ${def.label.toLowerCase()}.`),
    });
    clearDraw();
  };

  // Esc cancels an armed Quick Add / Operational Point / Line / Area,
  // matching desktop's Escape shortcut.
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setPlacementKind(null);
      if (drawLiveRef.current.kind) {
        appendLog(`Cancelled ${DRAW_DEFS[drawLiveRef.current.kind].label} draw.`);
        clearDraw();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const selectedFeature = useMemo(
    () => features.find((f) => f.id === selectedFeatureId) ?? null,
    [features, selectedFeatureId]
  );

  // -- Map init (once) ----------------------------------------------------
  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current) return;
    const map = L.map(mapContainerRef.current, { center: DEFAULT_CENTER, zoom: DEFAULT_ZOOM });
    mapRef.current = map;
    const tiles = L.tileLayer(BASEMAPS.osm.url, { attribution: BASEMAPS.osm.attribution, maxZoom: 19 });
    tiles.addTo(map);
    tileLayerRef.current = tiles;
    featureLayerGroupRef.current = L.layerGroup().addTo(map);
    drawPreviewLayerRef.current = L.layerGroup().addTo(map);

    map.on("mousemove", (e: L.LeafletMouseEvent) => setCursor({ lat: e.latlng.lat, lon: e.latlng.lng }));
    map.on("zoomend", () => setZoom(map.getZoom()));
    map.on("click", (e: L.LeafletMouseEvent) => {
      if (drawLiveRef.current.kind) {
        const kind = drawLiveRef.current.kind;
        drawVerticesRef.current = [...drawVerticesRef.current, e.latlng];
        setDrawVertexCount(drawVerticesRef.current.length);
        redrawPreview();
        const autoFinishAt = DRAW_DEFS[kind].autoFinishAt;
        if (autoFinishAt != null && drawVerticesRef.current.length >= autoFinishAt) finishDraw();
        return;
      }
      const live = placementLiveRef.current;
      if (!live.kind) return;
      const kind = live.kind;
      const label = PLACEMENT_DEFS[kind].label;
      const body = buildPlacementFeatureBody(kind, e.latlng.lat, e.latlng.lng, live.username);
      live.mutate(body, {
        onSuccess: () => live.appendLog(`Created ${label}.`),
        onError: () => live.appendLog(`Could not create the ${label.toLowerCase()}; click again to retry.`),
      });
      setPlacementKind(null);
    });
    map.on("dblclick", () => {
      if (drawLiveRef.current.kind) finishDraw();
    });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // -- Basemap switch -------------------------------------------------------
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (tileLayerRef.current) map.removeLayer(tileLayerRef.current);
    const config = BASEMAPS[basemap];
    const tiles = L.tileLayer(config.url, { attribution: config.attribution, maxZoom: 19 });
    tiles.addTo(map);
    tileLayerRef.current = tiles;
  }, [basemap]);

  // -- Record an extent (for Prev/Next) before moving the view -----------
  const pushExtent = () => {
    const map = mapRef.current;
    if (!map) return;
    const history = extentHistoryRef.current;
    history.stack = history.stack.slice(0, history.index + 1);
    history.stack.push(map.getBounds());
    history.index = history.stack.length - 1;
  };

  const goToPrevExtent = () => {
    const map = mapRef.current;
    const history = extentHistoryRef.current;
    if (!map || history.index <= 0) return;
    history.index -= 1;
    map.fitBounds(history.stack[history.index]);
  };

  const goToNextExtent = () => {
    const map = mapRef.current;
    const history = extentHistoryRef.current;
    if (!map || history.index >= history.stack.length - 1) return;
    history.index += 1;
    map.fitBounds(history.stack[history.index]);
  };

  // -- Render features on the map whenever they change --------------------
  useEffect(() => {
    const map = mapRef.current;
    const group = featureLayerGroupRef.current;
    if (!map || !group) return;
    group.clearLayers();
    layersByFeatureIdRef.current.clear();

    for (const feature of features) {
      const geometry = parseWkt(feature.geometry_wkt);
      if (!geometry) continue;
      let layer: L.Path | null = null;
      if (geometry.type === "Point") {
        layer = L.circleMarker(geometry.latlngs, {
          radius: 7,
          color: "#1d7d7d",
          weight: 2,
          fillColor: "#1d7d7d",
          fillOpacity: 0.85,
          className: "im-feature-point",
        });
      } else if (geometry.type === "LineString") {
        layer = L.polyline(geometry.latlngs, { color: "#1d7d7d", weight: 3 });
      } else if (geometry.type === "Polygon") {
        layer = L.polygon(geometry.latlngs, { color: "#1d7d7d", weight: 2, fillOpacity: 0.2 });
      }
      if (!layer) continue;
      layer.bindTooltip(feature.label || feature.feature_type);
      layer.on("click", () => {
        setSelectedFeatureId(feature.id);
        appendLog(`Selected: ${feature.label} (${feature.feature_type})`);
      });
      layer.addTo(group);
      layersByFeatureIdRef.current.set(feature.id, layer);
    }
  }, [features]);

  // -- Highlight the selected feature's own layer --------------------------
  useEffect(() => {
    for (const [featureId, layer] of layersByFeatureIdRef.current) {
      const isSelected = featureId === selectedFeatureId;
      if (layer instanceof L.CircleMarker) {
        layer.setStyle({ color: isSelected ? "#5b9bd5" : "#1d7d7d", weight: isSelected ? 3 : 2 });
      } else {
        layer.setStyle({ color: isSelected ? "#5b9bd5" : "#1d7d7d", weight: isSelected ? 4 : 3 });
      }
    }
  }, [selectedFeatureId]);

  // -- Feature-table / search-result navigation ---------------------------
  const flyToFeature = (feature: SpatialFeature) => {
    const map = mapRef.current;
    if (!map) return;
    pushExtent();
    if (feature.centroid_lat != null && feature.centroid_lon != null) {
      map.setView([feature.centroid_lat, feature.centroid_lon], Math.max(map.getZoom(), 15));
    }
    setSelectedFeatureId(feature.id);
  };

  const onRunSearch = () => {
    const query = searchText.trim().toLowerCase();
    if (!query) {
      setSearchResults([]);
      return;
    }
    const matches = features.filter((f) => f.label.toLowerCase().includes(query));
    setSearchResults(matches);
    setBottomCollapsed(false);
    setBottomTab("search-results");
    appendLog(`Searched "${searchText}" — ${matches.length} match(es).`);
  };

  // -- Operational View: zoom to the incident's loaded features -----------
  const onZoomToIncident = () => {
    const map = mapRef.current;
    if (!map) return;
    const points: [number, number][] = features
      .filter((f) => f.centroid_lat != null && f.centroid_lon != null)
      .map((f) => [f.centroid_lat as number, f.centroid_lon as number]);
    if (points.length === 0) {
      appendLog("No spatial features loaded to zoom to yet.");
      return;
    }
    pushExtent();
    map.fitBounds(L.latLngBounds(points), { padding: [40, 40] });
  };

  const onZoomToSelection = () => {
    const map = mapRef.current;
    if (!map || !selectedFeature) return;
    pushExtent();
    const { bbox_min_lat, bbox_min_lon, bbox_max_lat, bbox_max_lon, centroid_lat, centroid_lon } = selectedFeature;
    if (bbox_min_lat != null && bbox_min_lon != null && bbox_max_lat != null && bbox_max_lon != null) {
      map.fitBounds([[bbox_min_lat, bbox_min_lon], [bbox_max_lat, bbox_max_lon]], { padding: [40, 40] });
    } else if (centroid_lat != null && centroid_lon != null) {
      map.setView([centroid_lat, centroid_lon], Math.max(map.getZoom(), 15));
    }
  };

  const onGoToMyLocation = () => {
    if (!navigator.geolocation) {
      appendLog("Device location isn't available in this browser.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (position) => {
        const map = mapRef.current;
        if (!map) return;
        pushExtent();
        map.setView([position.coords.latitude, position.coords.longitude], 15);
        appendLog("Centered on device location.");
      },
      () => appendLog("Device location unavailable or permission denied; use Coordinate Entry."),
    );
  };

  const onGoToCoordinates = () => {
    const lat = Number(coordLat);
    const lon = Number(coordLon);
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) return;
    const map = mapRef.current;
    if (map) {
      pushExtent();
      map.setView([lat, lon], Math.max(map.getZoom(), 14));
    }
    setGoToReadout(`${formatDms(lat, true)}  ${formatDms(lon, false)}`);
    appendLog(`Went to ${lat.toFixed(6)}, ${lon.toFixed(6)}.`);
  };

  const onDeleteSelected = () => {
    if (!selectedFeature) return;
    if (!window.confirm(`Delete "${selectedFeature.label}"?`)) return;
    archiveFeature.mutate(selectedFeature.id, {
      onSuccess: () => {
        appendLog(`Deleted: ${selectedFeature.label}`);
        setSelectedFeatureId(null);
      },
    });
  };

  const goBack = () => {
    if (window.history.length > 1) navigate(-1);
    else navigate("/");
  };

  return (
    <div className="im-page">
      <header className="im-topbar">
        <button type="button" className="im-back-btn" onClick={goBack}>
          <ArrowLeft size={14} /> Close
        </button>
        <div>
          <h1>Incident Map</h1>
          <div className="sub">{isLoading ? "Loading features…" : `${features.length} spatial feature(s)`}</div>
        </div>
      </header>

      <div className="im-ribbon">
        <div className="im-ribbon-tabs">
          {(["home", "incident", "file", "layers", "view"] as RibbonTab[]).map((tab) => (
            <button
              key={tab}
              type="button"
              className={"im-ribbon-tab" + (ribbonTab === tab ? " active" : "")}
              onClick={() => setRibbonTab(tab)}
            >
              {tab[0].toUpperCase() + tab.slice(1)}
            </button>
          ))}
        </div>

        {ribbonTab === "home" && (
          <div className="im-ribbon-page active">
            <div className="im-rgroup">
              <div className="im-rgroup-buttons">
                <button className={"im-rbtn" + (navTool === "pan" ? " active" : "")} type="button" title="Dragging the map always pans" onClick={() => setNavTool("pan")}><Hand size={16} /><span>Pan</span></button>
                <button className={"im-rbtn" + (navTool === "select" ? " active" : "")} type="button" title="Clicking a feature always selects it" onClick={() => setNavTool("select")}><MousePointer2 size={16} /><span>Select</span></button>
                {/* Opposite-action pairs share one column of two small
                    buttons instead of each taking a full primary slot. */}
                <div className="im-rpair">
                  <button className="im-rbtn-sub" type="button" title="Zoom in" onClick={() => mapRef.current?.zoomIn()}><ZoomIn size={12} /><span>Zoom In</span></button>
                  <button className="im-rbtn-sub" type="button" title="Zoom out" onClick={() => mapRef.current?.zoomOut()}><ZoomOut size={12} /><span>Zoom Out</span></button>
                </div>
                <div className="im-rpair">
                  <button className="im-rbtn-sub" type="button" title="Previous extent" onClick={goToPrevExtent}><ChevronLeft size={12} /><span>Prev</span></button>
                  <button className="im-rbtn-sub" type="button" title="Next extent" onClick={goToNextExtent}><ChevronRight size={12} /><span>Next</span></button>
                </div>
              </div>
              <span className="im-rgroup-label">Navigation</span>
            </div>
            <div className="im-rgroup">
              <div className="im-rgroup-buttons">
                <input
                  className="im-rgroup-input"
                  placeholder="Search features…"
                  value={searchText}
                  onChange={(e) => setSearchText(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && onRunSearch()}
                />
                <button className="im-rbtn" type="button" onClick={onRunSearch}><Search size={16} /><span>Search</span></button>
                <button className="im-rbtn" type="button" title="Coordinate Entry" onClick={() => { setBottomCollapsed(false); setBottomTab("coordinates"); }}><Crosshair size={16} /><span>Coords</span></button>
                <button className="im-rbtn" type="button" title="My Location" onClick={onGoToMyLocation}><LocateFixed size={16} /><span>Location</span></button>
              </div>
              <span className="im-rgroup-label">Find / Go To</span>
            </div>
            <div className="im-rgroup">
              <div className="im-rgroup-buttons wrap">
                <button className="im-rbtn" type="button" title="Incident Extent" onClick={onZoomToIncident}><Maximize size={16} /><span>Incident</span></button>
                <button className="im-rbtn" type="button" disabled title="Team locations aren't exposed to the web client yet"><Maximize size={16} /><span>Teams</span></button>
                <button className="im-rbtn" type="button" disabled title="Task locations aren't exposed to the web client yet"><Maximize size={16} /><span>Tasks</span></button>
              </div>
              <span className="im-rgroup-label">Operational View</span>
            </div>
            <div className="im-rgroup">
              <div className="im-rgroup-buttons wrap">
                {QUICK_ADD_KINDS.map((kind) => {
                  const def = PLACEMENT_DEFS[kind];
                  const Icon = def.icon;
                  return (
                    <button
                      key={kind}
                      className={"im-rbtn" + (placementKind === kind ? " active" : "")}
                      type="button"
                      title={`Click the map to place a ${def.label}`}
                      onClick={() => {
                        const next = placementKind === kind ? null : kind;
                        armPlacement(next);
                        if (next) appendLog(`Click the map to place a ${def.label}.`);
                      }}
                    ><Icon size={16} /><span>{def.label}</span></button>
                  );
                })}
              </div>
              <span className="im-rgroup-label">Quick Add</span>
            </div>
            <div className="im-rgroup">
              <div className="im-rgroup-buttons">
                <div className="im-rpair">
                  <button className="im-rbtn-sub" type="button" title="Clear Selection" onClick={() => setSelectedFeatureId(null)}><X size={12} /><span>Clear</span></button>
                  <button className="im-rbtn-sub" type="button" title="Zoom to Selection" disabled={!selectedFeature} onClick={onZoomToSelection}><Target size={12} /><span>Zoom</span></button>
                </div>
              </div>
              <span className="im-rgroup-label">Selection</span>
            </div>
            <div className="im-rgroup">
              <div className="im-rgroup-buttons wrap">
                <button className="im-rbtn" type="button" disabled title="Coming soon"><Ruler size={16} /><span>Measure</span></button>
                <select
                  className="im-rgroup-input"
                  style={{ width: 130 }}
                  value={basemap}
                  onChange={(e) => setBasemap(e.target.value as Basemap)}
                >
                  {Object.entries(BASEMAPS).map(([key, config]) => (
                    <option key={key} value={key}>{config.label}</option>
                  ))}
                </select>
                <button className="im-rbtn" type="button" disabled title="Layer management isn't available in the web client yet"><Layers size={16} /><span>Layers</span></button>
              </div>
              <span className="im-rgroup-label">Map Utilities</span>
            </div>
          </div>
        )}

        {ribbonTab === "incident" && (
          <div className="im-ribbon-page active">
            <div className="im-rgroup">
              <div className="im-rgroup-buttons wrap">
                {OPERATIONAL_POINT_KINDS.map((kind) => {
                  const def = PLACEMENT_DEFS[kind];
                  const Icon = def.icon;
                  return (
                    <button
                      key={kind}
                      className={"im-rbtn" + (placementKind === kind ? " active" : "")}
                      type="button"
                      title={`Click the map to place a ${def.label}`}
                      onClick={() => {
                        const next = placementKind === kind ? null : kind;
                        armPlacement(next);
                        if (next) appendLog(`Click the map to place a ${def.label}.`);
                      }}
                    ><Icon size={16} /><span>{def.label}</span></button>
                  );
                })}
              </div>
              <span className="im-rgroup-label">Operational Points</span>
            </div>
            <div className="im-rgroup">
              <div className="im-rgroup-buttons wrap">
                {OPERATIONAL_LINE_KINDS.map((kind) => {
                  const def = DRAW_DEFS[kind];
                  const Icon = def.icon;
                  return (
                    <button
                      key={kind}
                      className={"im-rbtn" + (drawKind === kind ? " active" : "")}
                      type="button"
                      title={`Click the map to add points, double-click to finish the ${def.label.toLowerCase()} (min ${def.minVertices} points)`}
                      onClick={() => {
                        if (drawKind === kind) {
                          clearDraw();
                          return;
                        }
                        armDraw(kind);
                        appendLog(`Click the map to draw a ${def.label} — double-click to finish, Esc to cancel.`);
                      }}
                    ><Icon size={16} /><span>{def.label}</span></button>
                  );
                })}
              </div>
              <span className="im-rgroup-label">Operational Lines</span>
            </div>
            <div className="im-rgroup">
              <div className="im-rgroup-buttons wrap">
                {OPERATIONAL_AREA_KINDS.map((kind) => {
                  const def = DRAW_DEFS[kind];
                  const Icon = def.icon;
                  return (
                    <button
                      key={kind}
                      className={"im-rbtn" + (drawKind === kind ? " active" : "")}
                      type="button"
                      title={`Click the map to add points, double-click to finish the ${def.label.toLowerCase()} (min ${def.minVertices} points)`}
                      onClick={() => {
                        if (drawKind === kind) {
                          clearDraw();
                          return;
                        }
                        armDraw(kind);
                        appendLog(`Click the map to draw a ${def.label} — double-click to finish, Esc to cancel.`);
                      }}
                    ><Icon size={16} /><span>{def.label}</span></button>
                  );
                })}
              </div>
              <span className="im-rgroup-label">Operational Areas</span>
            </div>
            <div className="im-rgroup">
              <div className="im-rgroup-buttons wrap">
                {SKETCH_KINDS.map((kind) => {
                  const def = DRAW_DEFS[kind];
                  const Icon = def.icon;
                  const hint = def.autoFinishAt != null
                    ? `Click the map to place a ${def.label.toLowerCase()} sketch`
                    : `Click the map to add points, double-click to finish the ${def.label.toLowerCase()} sketch (min ${def.minVertices} points)`;
                  return (
                    <button
                      key={kind}
                      className={"im-rbtn" + (drawKind === kind ? " active" : "")}
                      type="button"
                      title={hint}
                      onClick={() => {
                        if (drawKind === kind) {
                          clearDraw();
                          return;
                        }
                        armDraw(kind);
                        appendLog(def.autoFinishAt != null ? `${hint}.` : `${hint} — Esc to cancel.`);
                      }}
                    ><Icon size={16} /><span>{def.label}</span></button>
                  );
                })}
              </div>
              <span className="im-rgroup-label">Draw</span>
            </div>
            <div className="im-rgroup">
              <div className="im-rgroup-buttons wrap">
                <button className="im-rbtn" type="button" disabled title="Coming soon"><CircleDot size={16} /><span>Vertices</span></button>
                <button className="im-rbtn" type="button" disabled title="Coming soon"><Move size={16} /><span>Move</span></button>
                <button className="im-rbtn" type="button" title="Delete selected feature" disabled={!selectedFeature} onClick={onDeleteSelected}><Trash2 size={16} /><span>Delete</span></button>
                <button className="im-rbtn" type="button" disabled title="Coming soon"><CircleDashed size={16} /><span>Buffer…</span></button>
              </div>
              <span className="im-rgroup-label">Edit</span>
            </div>
            <div className="im-rgroup">
              <div className="im-rgroup-buttons">
                <div className="im-rpair">
                  <button className="im-rbtn-sub" type="button" disabled title="Coming soon"><Grid3x3 size={12} /><span>Search Grid</span></button>
                  <button className="im-rbtn-sub" type="button" disabled title="Coming soon"><Compass size={12} /><span>Search Pattern</span></button>
                </div>
              </div>
              <span className="im-rgroup-label">Search Generators <span className="im-soon">Soon</span></span>
            </div>
            <div className="im-rgroup">
              <div className="im-rgroup-buttons">
                <button className="im-rbtn" type="button" disabled title="Coming soon"><RefreshCw size={16} /><span>Convert To…</span></button>
              </div>
              <span className="im-rgroup-label">Convert <span className="im-soon">Soon</span></span>
            </div>
          </div>
        )}

        {(["file", "layers", "view"] as RibbonTab[]).map((tab) => (
          ribbonTab === tab && (
            <div key={tab} className="im-ribbon-page active">
              <div className="im-rgroup">
                <div className="im-rgroup-buttons">
                  <button className="im-rbtn" type="button" disabled>Coming soon</button>
                </div>
                <span className="im-rgroup-label">{tab[0].toUpperCase() + tab.slice(1)}</span>
              </div>
            </div>
          )
        ))}
      </div>

      {selectedFeature && (
        <div className="im-contextual-strip">
          <span>Selected: {selectedFeature.label} ({selectedFeature.feature_type})</span>
          <span className="spacer" />
          <button className="im-rbtn im-rbtn-inline" type="button" onClick={() => { setBottomCollapsed(false); setBottomTab("feature-table"); }}>Open Details</button>
          <button className="im-rbtn im-rbtn-inline" type="button" disabled title="Coming soon">Edit Vertices</button>
          <button className="im-rbtn im-rbtn-inline" type="button" disabled title="Coming soon">Add Buffer</button>
          <button className="im-rbtn im-rbtn-inline" type="button" onClick={onDeleteSelected}>Delete</button>
        </div>
      )}

      {drawKind && (
        <div className="im-contextual-strip">
          <span>
            Drawing {DRAW_DEFS[drawKind].label} — {drawVertexCount} point{drawVertexCount === 1 ? "" : "s"}
            {drawVertexCount < DRAW_DEFS[drawKind].minVertices ? ` (need ${DRAW_DEFS[drawKind].minVertices})` : ""}
          </span>
          <span className="spacer" />
          <button
            className="im-rbtn im-rbtn-inline"
            type="button"
            disabled={drawVertexCount < DRAW_DEFS[drawKind].minVertices}
            onClick={finishDraw}
          >Finish</button>
          <button className="im-rbtn im-rbtn-inline" type="button" onClick={() => { appendLog(`Cancelled ${DRAW_DEFS[drawKind].label} draw.`); clearDraw(); }}>Cancel</button>
        </div>
      )}

      <div className={"im-canvas-area" + (placementKind || drawKind ? " placing" : "")}>
        <div ref={mapContainerRef} />
      </div>

      <div className="im-bottom-panel">
        <div className="im-bottom-tabs">
          {([
            ["feature-table", "Feature Table"],
            ["search-results", "Search Results"],
            ["coordinates", "Coordinates"],
            ["timeline", "Timeline"],
            ["downloads", "Downloads"],
            ["log", "Log"],
          ] as [BottomTab, string][]).map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={"im-bottom-tab" + (bottomTab === key ? " active" : "")}
              onClick={() => { setBottomCollapsed(false); setBottomTab(key); }}
            >
              {label}
            </button>
          ))}
          <button className="im-bottom-collapse" type="button" onClick={() => setBottomCollapsed((c) => !c)}>
            {bottomCollapsed ? "▲ Expand" : "▼ Collapse"}
          </button>
        </div>

        {!bottomCollapsed && (
          <div className="im-bottom-content">
            {bottomTab === "feature-table" && (
              features.length === 0 ? (
                <p className="im-empty">No spatial features for this incident yet.</p>
              ) : (
                <table className="im-table">
                  <thead><tr><th>ID</th><th>Type</th><th>Label</th><th>Layer</th></tr></thead>
                  <tbody>
                    {features.map((f) => (
                      <tr key={f.id} className={f.id === selectedFeatureId ? "selected" : ""} onClick={() => flyToFeature(f)}>
                        <td>{f.id}</td>
                        <td>{f.feature_type}</td>
                        <td>{f.label}</td>
                        <td>{f.layer_key}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )
            )}

            {bottomTab === "search-results" && (
              searchResults.length === 0 ? (
                <p className="im-empty">No search run yet — try Find / Go To on the Home tab.</p>
              ) : (
                <table className="im-table">
                  <tbody>
                    {searchResults.map((f) => (
                      <tr key={f.id} className={f.id === selectedFeatureId ? "selected" : ""} onClick={() => flyToFeature(f)}>
                        <td>{f.label}</td>
                        <td>{f.feature_type}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )
            )}

            {bottomTab === "coordinates" && (
              <div>
                <div className="im-coord-form">
                  <div className="field"><label>Latitude</label><input value={coordLat} onChange={(e) => setCoordLat(e.target.value)} placeholder="41.223000" /></div>
                  <div className="field"><label>Longitude</label><input value={coordLon} onChange={(e) => setCoordLon(e.target.value)} placeholder="-111.812000" /></div>
                  <button className="im-rbtn im-rbtn-inline" type="button" onClick={onGoToCoordinates}>Go To</button>
                </div>
                <p className="im-coord-readout">
                  {goToReadout ? `DMS: ${goToReadout}` : "DMS readout appears here after Go To."}
                  <br />
                  UTM / MGRS conversions aren't available in the web client yet.
                </p>
              </div>
            )}

            {bottomTab === "timeline" && <p className="im-empty">Timeline — coming soon.</p>}
            {bottomTab === "downloads" && <p className="im-empty">Downloads — coming soon.</p>}

            {bottomTab === "log" && (
              log.length === 0 ? (
                <p className="im-empty">No activity logged yet this session.</p>
              ) : (
                log.slice().reverse().map((line, i) => <p key={i} className="im-log-line">{line}</p>)
              )
            )}
          </div>
        )}
      </div>

      <div className="im-statusbar">
        <span>Cursor: {cursor ? `${cursor.lat.toFixed(5)}, ${cursor.lon.toFixed(5)}` : "-"}</span>
        <span>Zoom: {zoom}</span>
        <span className="sep" />
        <span>Online</span>
      </div>
    </div>
  );
}
