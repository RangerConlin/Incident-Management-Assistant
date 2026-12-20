"""MapCanvas: general-purpose Leaflet map widget for the Incident Map window.

Adapted from the GIS QWebEngineView +
vendored-Leaflet + QWebChannel embedding pattern, but generalized for
multiple feature types, pan/select/zoom-box tools, an extent (back/forward)
stack, and draw/quick-add click handling. North-up only — no rotation
control or rotation state anywhere in this widget, ever (hard spec
requirement).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QSettings, QUrl, Signal, Slot
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QVBoxLayout, QWidget

from modules.gis.map_window.marker_icons import CUSTOM_ICON_KEY, decode_marker_icon
from modules.gis.map_window.tools.marker_icon_uploads import marker_icon_download_url
from modules.gis.map_window.symbology import resolve_symbol_style
from modules.gis.map_window.tools.tool_controller import ToolController
from modules.gis.models.geometry_types import GeometryType
from modules.gis.models.spatial_feature import SpatialFeature
from modules.gis.services.team_symbols import TeamSymbolSpec
from utils import incident_context
from utils.incident_cache import incident_cache
from utils.styles import get_palette

logger = logging.getLogger(__name__)

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "panels" / "assets" / "leaflet"
_DEFAULT_CENTER = (39.8283, -98.5795)
_DEFAULT_ZOOM = 5
_DEFAULT_BASEMAP = "osm"
_VIEW_SETTINGS = QSettings("SARApp", "IncidentMap")

_BASEMAPS: dict[str, dict[str, Any]] = {
    "osm": {
        "label": "OpenStreetMap",
        "url": "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
        "options": {"maxZoom": 19, "attribution": "&copy; OpenStreetMap contributors"},
    },
    "topo": {
        "label": "Topographic",
        "url": "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
        "options": {
            "maxZoom": 17,
            "attribution": "Map data: &copy; OpenStreetMap contributors, SRTM | Map style: &copy; OpenTopoMap",
        },
    },
    "voyager": {
        "label": "Carto Voyager",
        "url": "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png",
        "options": {
            "maxZoom": 20,
            "subdomains": "abcd",
            "attribution": "&copy; OpenStreetMap contributors &copy; CARTO",
        },
    },
}

TOOL_PAN = "pan"
TOOL_SELECT = "select"
TOOL_ZOOM_IN_BOX = "zoom_in_box"
TOOL_ZOOM_OUT_BOX = "zoom_out_box"


def _map_html(center_lat: float, center_lon: float, zoom: int, basemap_key: str) -> str:
    basemap_config = json.dumps(_BASEMAPS)
    map_accent = get_palette()["btn_focus"].name()
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<link rel="stylesheet" href="leaflet.css" />
<style>
  html, body, #map {{ height: 100%; margin: 0; padding: 0; }}
  .imw-feature-label {{
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(31, 41, 55, 0.22);
    border-radius: 4px;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.22);
    color: #111827;
    font: 600 12px/1.2 Arial, sans-serif;
    padding: 3px 6px;
    white-space: nowrap;
  }}
  .imw-team-marker-label {{
    background: rgba(255, 255, 255, 0.95);
    border: 1px solid rgba(17, 24, 39, 0.28);
    border-radius: 4px;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.25);
    color: #111827;
    font: 700 12px/1.2 Arial, sans-serif;
    padding: 3px 6px;
    white-space: nowrap;
  }}
  .imw-team-marker-label::before {{
    display: none;
  }}
  .imw-team-symbol-wrapper {{
    background: transparent;
    border: 0;
  }}
  .imw-team-symbol {{
    align-items: center;
    background:
      linear-gradient(145deg, var(--team-fill-highlight) 0%, var(--team-fill) 54%, var(--team-fill-shadow) 100%);
    border: 5px solid var(--team-border);
    border-radius: 13px;
    box-sizing: border-box;
    box-shadow:
      inset 0 0 0 3px var(--team-inner-ring),
      inset 0 2px 4px var(--team-fill-highlight),
      inset 0 -3px 5px var(--team-fill-shadow),
      0 0 0 2px var(--team-border-shadow);
    color: var(--team-text);
    display: flex;
    font: 800 14px/1 Arial, sans-serif;
    height: 44px;
    justify-content: center;
    letter-spacing: 0;
    text-align: center;
    width: 44px;
  }}
  .imw-team-symbol img {{
    display: block;
    height: 70%;
    object-fit: contain;
    width: 72%;
  }}
  .imw-zoombox {{
    border: 2px dashed {map_accent};
    background: rgba(47, 128, 237, 0.12);
    position: absolute;
  }}
</style>
</head>
<body>
<div id="map"></div>
<script src="leaflet.js"></script>
<script src="qrc:///qtwebchannel/qwebchannel.js"></script>
<script>
  var basemapConfigs = {basemap_config};
  var currentBasemapKey = {json.dumps(basemap_key)};
  var map = L.map('map', {{ zoomControl: true, rotate: false }}).setView([{center_lat}, {center_lon}], {zoom});
  var basemapLayer = null;
  var featureLayers = {{}};
  var teamMarkers = {{}};
  var currentTool = 'pan';
  var drawVertices = [];
  var drawPreviewLayer = null;
  var mapBridge = null;
  var zoomBoxStart = null;
  var zoomBoxRect = null;

  new QWebChannel(qt.webChannelTransport, function(channel) {{
    mapBridge = channel.objects.mapBridge || null;
  }});

  function applyBasemap(key) {{
    var cfg = basemapConfigs[key] || basemapConfigs.osm;
    if (basemapLayer) {{ map.removeLayer(basemapLayer); }}
    basemapLayer = L.tileLayer(cfg.url, cfg.options);
    basemapLayer.addTo(map);
    currentBasemapKey = key in basemapConfigs ? key : 'osm';
  }}

  function setBasemap(key) {{ applyBasemap(key); return currentBasemapKey; }}

  function setTool(tool) {{
    currentTool = tool;
    drawVertices = [];
    if (drawPreviewLayer) {{ map.removeLayer(drawPreviewLayer); drawPreviewLayer = null; }}
    map.dragging.enable();
    if (tool === 'zoom_in_box' || tool === 'zoom_out_box') {{
      map.dragging.disable();
    }}
  }}

  map.on('mousedown', function(e) {{
    if (currentTool !== 'zoom_in_box' && currentTool !== 'zoom_out_box') {{ return; }}
    zoomBoxStart = e.latlng;
  }});
  map.on('mouseup', function(e) {{
    if (!zoomBoxStart) {{ return; }}
    var bounds = L.latLngBounds(zoomBoxStart, e.latlng);
    zoomBoxStart = null;
    if (currentTool === 'zoom_in_box') {{
      map.fitBounds(bounds);
    }} else if (currentTool === 'zoom_out_box') {{
      var c = map.getCenter();
      var z = Math.max(map.getMinZoom(), map.getZoom() - 2);
      map.setView(c, z);
    }}
  }});

  map.on('click', function(e) {{
    if (currentTool === 'select' || currentTool === 'pan') {{
      if (mapBridge && mapBridge.notifyMapClicked) {{
        mapBridge.notifyMapClicked(e.latlng.lat, e.latlng.lng);
      }}
      return;
    }}
    if (currentTool.indexOf('draw_') === 0) {{
      drawVertices.push([e.latlng.lat, e.latlng.lng]);
      if (drawPreviewLayer) {{ map.removeLayer(drawPreviewLayer); }}
      if (currentTool === 'draw_point') {{
        if (mapBridge && mapBridge.notifyDrawFinished) {{
          mapBridge.notifyDrawFinished(currentTool, JSON.stringify(drawVertices));
        }}
        drawVertices = [];
        return;
      }}
      drawPreviewLayer = L.polyline(
        drawVertices,
        {{ color: {json.dumps(map_accent)}, dashArray: '4 4' }}
      ).addTo(map);
    }}
  }});

  map.on('dblclick', function(e) {{
    if (currentTool === 'draw_line' || currentTool === 'draw_polygon' || currentTool === 'draw_arc') {{
      if (drawVertices.length >= 2 && mapBridge && mapBridge.notifyDrawFinished) {{
        mapBridge.notifyDrawFinished(currentTool, JSON.stringify(drawVertices));
      }}
      drawVertices = [];
      if (drawPreviewLayer) {{ map.removeLayer(drawPreviewLayer); drawPreviewLayer = null; }}
    }}
  }});

  map.on('mousemove', function(e) {{
    if (mapBridge && mapBridge.notifyCursorMoved) {{
      mapBridge.notifyCursorMoved(e.latlng.lat, e.latlng.lng);
    }}
  }});

  map.on('moveend zoomend', function() {{
    if (mapBridge && mapBridge.notifyExtentChanged) {{
      var b = map.getBounds();
      mapBridge.notifyExtentChanged(b.getSouth(), b.getWest(), b.getNorth(), b.getEast(), map.getZoom());
    }}
  }});

  function finishActiveDraw() {{
    if (drawVertices.length >= 2 && mapBridge && mapBridge.notifyDrawFinished) {{
      mapBridge.notifyDrawFinished(currentTool, JSON.stringify(drawVertices));
    }}
    drawVertices = [];
    if (drawPreviewLayer) {{ map.removeLayer(drawPreviewLayer); drawPreviewLayer = null; }}
  }}

  function cancelDraw() {{
    drawVertices = [];
    if (drawPreviewLayer) {{ map.removeLayer(drawPreviewLayer); drawPreviewLayer = null; }}
  }}

  var featureDecor = {{}};
  var DECOR_SPACING_PX = 44;

  function decorSvg(kind, color, angle) {{
    var rot = 'transform:rotate(' + angle + 'deg);';
    if (kind === 'arrow') {{
      return '<svg width="16" height="16" viewBox="0 0 16 16" style="' + rot + '"><path d="M3 2 L14 8 L3 14 Z" fill="' + color + '" stroke="#fff" stroke-width="1"/></svg>';
    }}
    if (kind === 'cross') {{
      return '<svg width="16" height="16" viewBox="0 0 16 16"><path d="M3 3 L13 13 M13 3 L3 13" stroke="' + color + '" stroke-width="2.5" fill="none"/></svg>';
    }}
    if (kind === 'tick') {{
      return '<svg width="16" height="16" viewBox="0 0 16 16" style="' + rot + '"><path d="M8 1 L8 15" stroke="' + color + '" stroke-width="3" fill="none"/></svg>';
    }}
    if (kind === 'square') {{
      return '<svg width="16" height="16" viewBox="0 0 16 16"><rect x="3" y="3" width="10" height="10" fill="#fff" stroke="' + color + '" stroke-width="2.5"/></svg>';
    }}
    return '';
  }}

  function placeDecorations(featureId) {{
    var d = featureDecor[featureId];
    if (!d) {{ return; }}
    d.group.clearLayers();
    var pts = d.coords.map(function(c) {{ return map.latLngToLayerPoint(c); }});
    var carry = DECOR_SPACING_PX / 2;
    for (var i = 0; i < pts.length - 1; i++) {{
      var a = pts[i], b = pts[i + 1];
      var dx = b.x - a.x, dy = b.y - a.y;
      var len = Math.sqrt(dx * dx + dy * dy);
      if (len === 0) {{ continue; }}
      var angle = Math.atan2(dy, dx) * 180 / Math.PI;
      var pos = carry;
      while (pos <= len) {{
        var p = L.point(a.x + dx * pos / len, a.y + dy * pos / len);
        L.marker(map.layerPointToLatLng(p), {{
          interactive: false,
          keyboard: false,
          icon: L.divIcon({{ className: 'imw-deco', html: decorSvg(d.kind, d.color, angle), iconSize: [16, 16], iconAnchor: [8, 8] }})
        }}).addTo(d.group);
        pos += DECOR_SPACING_PX;
      }}
      carry = pos - len;
    }}
  }}

  map.on('zoomend', function() {{
    Object.keys(featureDecor).forEach(placeDecorations);
  }});

  function ensureFillPattern(layer, pattern, color) {{
    var renderer = layer._renderer || (map.getRenderer && map.getRenderer(layer));
    var svg = renderer && renderer._container;
    if (!svg || svg.tagName.toLowerCase() !== 'svg') {{ return null; }}
    var id = 'imw-pat-' + pattern + '-' + color.replace('#', '');
    if (!svg.querySelector('#' + id)) {{
      var ns = 'http://www.w3.org/2000/svg';
      var defs = svg.querySelector('defs') || svg.insertBefore(document.createElementNS(ns, 'defs'), svg.firstChild);
      var pat = document.createElementNS(ns, 'pattern');
      pat.setAttribute('id', id);
      pat.setAttribute('patternUnits', 'userSpaceOnUse');
      pat.setAttribute('width', '8');
      pat.setAttribute('height', '8');
      var inner = '<rect width="8" height="8" fill="' + color + '" fill-opacity="0.16"/>';
      if (pattern === 'hatch') {{
        pat.setAttribute('patternTransform', 'rotate(45)');
        inner += '<line x1="0" y1="0" x2="0" y2="8" stroke="' + color + '" stroke-width="2.5"/>';
      }} else if (pattern === 'crosshatch') {{
        pat.setAttribute('patternTransform', 'rotate(45)');
        inner += '<line x1="0" y1="0" x2="0" y2="8" stroke="' + color + '" stroke-width="2"/>' +
                 '<line x1="0" y1="0" x2="8" y2="0" stroke="' + color + '" stroke-width="2"/>';
      }} else {{
        inner += '<circle cx="4" cy="4" r="1.6" fill="' + color + '"/>';
      }}
      pat.innerHTML = inner;
      defs.appendChild(pat);
    }}
    return 'url(#' + id + ')';
  }}

  function markerShapeSvg(shape, color) {{
    switch (shape) {{
      case 'dot':
        return {{ size: [22, 22], anchor: [11, 11],
          html: '<svg width="22" height="22" viewBox="0 0 22 22"><circle cx="11" cy="11" r="9" fill="' + color + '" stroke="#ffffff" stroke-width="2"/></svg>' }};
      case 'square':
        return {{ size: [22, 22], anchor: [11, 11],
          html: '<svg width="22" height="22" viewBox="0 0 22 22"><rect x="2" y="2" width="18" height="18" fill="' + color + '" stroke="#ffffff" stroke-width="2"/></svg>' }};
      case 'triangle':
        return {{ size: [24, 22], anchor: [12, 20],
          html: '<svg width="24" height="22" viewBox="0 0 24 22"><path d="M12 1 L23 20 L1 20 Z" fill="' + color + '" stroke="#ffffff" stroke-width="2" stroke-linejoin="round"/></svg>' }};
      case 'diamond':
        return {{ size: [24, 24], anchor: [12, 12],
          html: '<svg width="24" height="24" viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" fill="' + color + '" stroke="#ffffff" stroke-width="2" transform="rotate(45 12 12)"/></svg>' }};
      case 'star':
        return {{ size: [26, 26], anchor: [13, 13],
          html: '<svg width="26" height="26" viewBox="0 0 26 26"><path d="M13 1 L16 9.5 L25 9.5 L18 15 L20.5 24 L13 18.5 L5.5 24 L8 15 L1 9.5 L10 9.5 Z" fill="' + color + '" stroke="#ffffff" stroke-width="1.5" stroke-linejoin="round"/></svg>' }};
      case 'cross':
        return {{ size: [24, 24], anchor: [12, 12],
          html: '<svg width="24" height="24" viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill="' + color + '" stroke="#ffffff" stroke-width="2"/><path d="M12 6 L12 18 M6 12 L18 12" stroke="#ffffff" stroke-width="3" stroke-linecap="round"/></svg>' }};
      case 'flag':
        return {{ size: [24, 32], anchor: [2, 30],
          html: '<svg width="24" height="32" viewBox="0 0 24 32"><line x1="2" y1="2" x2="2" y2="30" stroke="#444444" stroke-width="2"/><path d="M3 3 L22 8 L3 14 Z" fill="' + color + '" stroke="#ffffff" stroke-width="1"/></svg>' }};
      case 'pin':
      default:
        return {{ size: [30, 42], anchor: [15, 41],
          html: '<svg width="30" height="42" viewBox="0 0 30 42"><path d="M15 0C6.7 0 0 6.7 0 15c0 11 15 27 15 27s15-16 15-27C30 6.7 23.3 0 15 0z" fill="' + color + '" stroke="#ffffff" stroke-width="1.5"/><circle cx="15" cy="15" r="5.5" fill="#ffffff"/></svg>' }};
    }}
  }}

  function markerDivIcon(shape, color) {{
    var def = markerShapeSvg(shape, color);
    return L.divIcon({{
      className: 'imw-marker-icon',
      html: def.html,
      iconSize: def.size,
      iconAnchor: def.anchor,
      popupAnchor: [0, -def.anchor[1]]
    }});
  }}

  function upsertFeature(featureId, label, featureType, geometryType, coordsJson, styleColor, styleJson, markerIconJson) {{
    var coords = JSON.parse(coordsJson);
    var sym = styleJson ? JSON.parse(styleJson) : null;
    if (featureLayers[featureId]) {{
      map.removeLayer(featureLayers[featureId]);
    }}
    if (featureDecor[featureId]) {{
      map.removeLayer(featureDecor[featureId].group);
      delete featureDecor[featureId];
    }}
    var layer = null;
    var color = (sym && sym.color) || styleColor || {json.dumps(map_accent)};
    if (geometryType === 'POINT') {{
      var markerIcon = markerIconJson ? JSON.parse(markerIconJson) : null;
      if (markerIcon && markerIcon.icon === 'custom' && markerIcon.imageUrl) {{
        layer = L.marker(coords[0], {{
          icon: L.icon({{ iconUrl: markerIcon.imageUrl, iconSize: [32, 32], iconAnchor: [16, 32], popupAnchor: [0, -32] }})
        }});
      }} else if (markerIcon && markerIcon.icon) {{
        layer = L.marker(coords[0], {{ icon: markerDivIcon(markerIcon.icon, markerIcon.color || color) }});
      }} else {{
        layer = L.marker(coords[0]);
      }}
    }} else if (geometryType === 'LINE') {{
      layer = L.polyline(coords, {{
        color: color,
        weight: sym ? sym.weight : 3,
        dashArray: sym && sym.dashArray ? sym.dashArray : null,
        lineCap: sym && sym.roundCaps ? 'round' : 'butt'
      }});
      layer._imwBaseWeight = sym ? sym.weight : 3;
    }} else if (geometryType === 'POLYGON') {{
      layer = L.polygon(coords, {{
        color: color,
        weight: sym ? sym.weight : 2,
        dashArray: sym && sym.dashArray ? sym.dashArray : null,
        fillColor: color,
        fillOpacity: sym ? sym.fillOpacity : 0.18
      }});
      layer._imwBaseWeight = sym ? sym.weight : 2;
    }}
    if (!layer) {{ return; }}
    layer.bindTooltip(label || '', {{ permanent: false, className: 'imw-feature-label' }});
    if (geometryType === 'POINT') {{
      layer.bindPopup('<strong>' + escapeHtml(label) + '</strong><br />Type: ' + escapeHtml(featureType));
    }}
    layer.on('click', function(evt) {{
      L.DomEvent.stopPropagation(evt);
      if (mapBridge && mapBridge.notifyFeatureClicked) {{ mapBridge.notifyFeatureClicked(String(featureId)); }}
    }});
    layer.on('contextmenu', function(evt) {{
      L.DomEvent.stopPropagation(evt);
      if (mapBridge && mapBridge.notifyFeatureRightClicked) {{
        mapBridge.notifyFeatureRightClicked(String(featureId), evt.latlng.lat, evt.latlng.lng);
      }}
    }});
    layer.addTo(map);
    if (geometryType === 'POLYGON' && sym && sym.fillPattern && layer._path) {{
      var patternUrl = ensureFillPattern(layer, sym.fillPattern, color);
      if (patternUrl) {{
        layer._imwPatternUrl = patternUrl;
        layer._path.setAttribute('fill', patternUrl);
        layer._path.setAttribute('fill-opacity', '1');
      }}
    }}
    featureLayers[featureId] = layer;
    if (geometryType === 'LINE' && sym && sym.decoration) {{
      featureDecor[featureId] = {{
        kind: sym.decoration,
        color: color,
        coords: coords,
        group: L.layerGroup().addTo(map)
      }};
      placeDecorations(featureId);
    }}
  }}

  function removeFeature(featureId) {{
    if (featureLayers[featureId]) {{
      map.removeLayer(featureLayers[featureId]);
      delete featureLayers[featureId];
    }}
    if (featureDecor[featureId]) {{
      map.removeLayer(featureDecor[featureId].group);
      delete featureDecor[featureId];
    }}
  }}

  function escapeHtml(value) {{
    return String(value || '').replace(/[&<>"']/g, function(ch) {{
      return {{ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }}[ch];
    }});
  }}

  function teamIcon(symbolSpec) {{
    var spec = symbolSpec || {{}};
    var fill = spec.fill_color || {json.dumps(get_palette()["accent"].name())};
    var fillHighlight = spec.fill_highlight_color || fill;
    var fillShadow = spec.fill_shadow_color || fill;
    var border = spec.border_color || {json.dumps(get_palette()["accent"].name())};
    var borderShadow = spec.border_shadow_color || border;
    var innerRing = spec.inner_ring_color || fill;
    var text = spec.text_color || {json.dumps(get_palette()["fg"].name())};
    var centerText = escapeHtml(spec.center_text || 'T');
    var label = escapeHtml(spec.label || 'Team');
    var body = centerText;
    if (spec.icon_url) {{
      body = '<img alt="" src="' + escapeHtml(spec.icon_url) + '" />';
    }}
    var html = '<div class="imw-team-symbol" title="' + label + '" ' +
      'style="--team-fill:' + fill +
      ';--team-fill-highlight:' + fillHighlight +
      ';--team-fill-shadow:' + fillShadow +
      ';--team-border:' + border +
      ';--team-border-shadow:' + borderShadow +
      ';--team-inner-ring:' + innerRing +
      ';--team-text:' + text + ';">' +
      body + '</div>';
    return L.divIcon({{
      className: 'imw-team-symbol-wrapper',
      html: html,
      iconSize: [44, 44],
      iconAnchor: [22, 22],
      popupAnchor: [0, -24]
    }});
  }}

  function upsertTeamMarker(teamId, name, lat, lon, updatedAt, symbolSpecJson) {{
    var key = String(teamId);
    var label = name || ('Team ' + key);
    var symbolSpec = {{}};
    try {{ symbolSpec = JSON.parse(symbolSpecJson || '{{}}'); }} catch (err) {{ symbolSpec = {{}}; }}
    var icon = teamIcon(symbolSpec);
    if (teamMarkers[key]) {{
      teamMarkers[key].setLatLng([lat, lon]);
      teamMarkers[key].setIcon(icon);
    }} else {{
      teamMarkers[key] = L.marker([lat, lon], {{ icon: icon }}).addTo(map);
    }}
    var popup = '<strong>' + escapeHtml(label) + '</strong><br />' + lat.toFixed(5) + ', ' + lon.toFixed(5);
    if (symbolSpec.label) {{
      popup += '<br />Type: ' + escapeHtml(symbolSpec.label);
    }}
    if (symbolSpec.status_key) {{
      popup += '<br />Status: ' + escapeHtml(symbolSpec.status_key);
    }}
    if (updatedAt) {{
      popup += '<br />Updated: ' + escapeHtml(updatedAt);
    }}
    teamMarkers[key].bindPopup(popup);
    teamMarkers[key].bindTooltip(escapeHtml(label), {{
      permanent: true,
      direction: 'top',
      offset: [0, -10],
      opacity: 1,
      className: 'imw-team-marker-label'
    }});
  }}

  function removeTeamMarker(teamId) {{
    var key = String(teamId);
    if (teamMarkers[key]) {{
      map.removeLayer(teamMarkers[key]);
      delete teamMarkers[key];
    }}
  }}

  function highlightFeature(featureId) {{
    Object.keys(featureLayers).forEach(function(key) {{
      var layer = featureLayers[key];
      if (layer.setStyle) {{
        layer.setStyle({{ weight: (String(key) === String(featureId)) ? 5 : (layer._imwBaseWeight || 2) }});
        if (layer._imwPatternUrl && layer._path) {{
          layer._path.setAttribute('fill', layer._imwPatternUrl);
          layer._path.setAttribute('fill-opacity', '1');
        }}
      }}
    }});
  }}

  function zoomInMap() {{ map.zoomIn(); }}
  function zoomOutMap() {{ map.zoomOut(); }}
  function centerMap(lat, lon, zoom) {{
    if (typeof zoom === 'number') {{ map.setView([lat, lon], zoom); return; }}
    map.setView([lat, lon], map.getZoom());
  }}
  function fitBoundsMap(south, west, north, east) {{
    map.fitBounds(L.latLngBounds([south, west], [north, east]), {{ padding: [24, 24] }});
  }}
  function getMapState() {{
    var center = map.getCenter();
    return {{ center_lat: center.lat, center_lon: center.lng, zoom: map.getZoom(), basemap_key: currentBasemapKey }};
  }}

  applyBasemap(currentBasemapKey);
</script>
</body>
</html>"""


# QWebChannel only exposes @Slot-decorated methods as callable functions to
# JS — a raw Signal shows up as an object with a .connect() method, not
# something JS can invoke directly. So JS calls the notifyX() slots below,
# each of which just re-emits the matching Python-side Signal that the rest
# of this module already connects to.
class MapBridge(QObject):
    mapClicked = Signal(float, float)
    cursorMoved = Signal(float, float)
    featureClicked = Signal(str)
    featureRightClicked = Signal(str, float, float)
    drawFinished = Signal(str, str)
    extentChanged = Signal(float, float, float, float, int)

    @Slot(float, float)
    def notifyMapClicked(self, lat: float, lon: float) -> None:
        self.mapClicked.emit(lat, lon)

    @Slot(float, float)
    def notifyCursorMoved(self, lat: float, lon: float) -> None:
        self.cursorMoved.emit(lat, lon)

    @Slot(str)
    def notifyFeatureClicked(self, feature_id: str) -> None:
        self.featureClicked.emit(feature_id)

    @Slot(str, float, float)
    def notifyFeatureRightClicked(self, feature_id: str, lat: float, lon: float) -> None:
        self.featureRightClicked.emit(feature_id, lat, lon)

    @Slot(str, str)
    def notifyDrawFinished(self, tool_key: str, vertices_json: str) -> None:
        self.drawFinished.emit(tool_key, vertices_json)

    @Slot(float, float, float, float, int)
    def notifyExtentChanged(self, south: float, west: float, north: float, east: float, zoom: int) -> None:
        self.extentChanged.emit(south, west, north, east, zoom)


class MapCanvas(QWidget):
    """Central map widget: Leaflet view + tool state + extent history."""

    mapReady = Signal()
    toolChanged = Signal(str)
    cursorPositionChanged = Signal(float, float)
    featureSelected = Signal(str)
    featureContextMenuRequested = Signal(str, float, float)
    drawCompleted = Signal(str, list)  # tool_key, [(lat, lon), ...]
    mapClickedForPlacement = Signal(float, float)
    extentChanged = Signal(float, float, float, float)  # south, west, north, east

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._ready = False
        self._pending_js: list[tuple[str, Any | None]] = []
        self._incident_id = str(incident_context.get_active_incident_id() or "default")
        self.tools = ToolController(default_tool=TOOL_PAN)
        self.tools.subscribe(self._on_tool_activated)

        self._extent_stack: list[tuple[float, float, float, float]] = []
        self._extent_index = -1
        self._suppress_extent_capture = False

        self._bridge = MapBridge(self)
        self._bridge.mapClicked.connect(self._on_map_clicked)
        self._bridge.cursorMoved.connect(self._on_cursor_moved)
        self._bridge.featureClicked.connect(self.featureSelected)
        self._bridge.featureRightClicked.connect(self.featureContextMenuRequested)
        self._bridge.drawFinished.connect(self._on_draw_finished)
        self._bridge.extentChanged.connect(self._on_extent_changed)

        self._web_channel = QWebChannel(self)
        self._web_channel.registerObject("mapBridge", self._bridge)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._view = QWebEngineView(self)
        self._view.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True
        )
        self._view.page().setWebChannel(self._web_channel)
        self._view.loadFinished.connect(self._on_load_finished)
        layout.addWidget(self._view)

        incident = incident_cache.active_incident() or {}
        self._incident_center = (
            float(incident.get("latitude") or _DEFAULT_CENTER[0]),
            float(incident.get("longitude") or _DEFAULT_CENTER[1]),
        )
        saved = self._load_saved_view()
        html = _map_html(saved["center_lat"], saved["center_lon"], saved["zoom"], saved["basemap_key"])
        base_url = QUrl(_ASSETS_DIR.as_uri() + "/")
        self._view.setHtml(html, base_url)

    # ------------------------------------------------------------------
    def _on_load_finished(self, ok: bool) -> None:
        if not ok:
            logger.warning("MapCanvas: map HTML failed to load")
            return
        self._ready = True
        pending = self._pending_js
        self._pending_js = []
        for script, callback in pending:
            self._run_js(script, callback=callback)
        self.mapReady.emit()

    def is_ready(self) -> bool:
        return self._ready

    # -- Tools ----------------------------------------------------------
    def activate_tool(self, tool: str) -> None:
        self.tools.activate(tool)

    def reset_tool(self) -> None:
        self.tools.reset()

    def _on_tool_activated(self, new_tool: str, _previous: str) -> None:
        self._run_js(f"setTool({json.dumps(new_tool)});")
        self.toolChanged.emit(new_tool)

    def _on_map_clicked(self, lat: float, lon: float) -> None:
        self.mapClickedForPlacement.emit(lat, lon)

    def _on_cursor_moved(self, lat: float, lon: float) -> None:
        self.cursorPositionChanged.emit(lat, lon)

    def _on_draw_finished(self, tool_key: str, vertices_json: str) -> None:
        try:
            raw = json.loads(vertices_json)
            vertices = [(float(pair[0]), float(pair[1])) for pair in raw]
        except (TypeError, ValueError, json.JSONDecodeError):
            return
        self.drawCompleted.emit(tool_key, vertices)
        self.reset_tool()

    def cancel_active_draw(self) -> None:
        self._run_js("cancelDraw();")

    # -- Basemap / zoom ---------------------------------------------------
    def set_basemap(self, key: str) -> None:
        if key not in _BASEMAPS:
            key = _DEFAULT_BASEMAP
        self._run_js(f"setBasemap({json.dumps(key)});", callback=lambda _=None: self._persist_view())

    def zoom_in(self) -> None:
        self._run_js("zoomInMap();")

    def zoom_out(self) -> None:
        self._run_js("zoomOutMap();")

    def center_on(self, lat: float, lon: float, zoom: int | None = None) -> None:
        zoom_arg = "null" if zoom is None else str(int(zoom))
        self._run_js(f"centerMap({lat}, {lon}, {zoom_arg});", callback=lambda _=None: self._persist_view())

    def fit_bounds(self, south: float, west: float, north: float, east: float) -> None:
        self._run_js(f"fitBoundsMap({south}, {west}, {north}, {east});")

    def center_on_incident(self) -> None:
        lat, lon = self._incident_center
        self.center_on(lat, lon, _DEFAULT_ZOOM)

    # -- Extent history ---------------------------------------------------
    def _on_extent_changed(self, south: float, west: float, north: float, east: float, _zoom: int) -> None:
        self.extentChanged.emit(south, west, north, east)
        if self._suppress_extent_capture:
            self._suppress_extent_capture = False
            return
        bounds = (south, west, north, east)
        # Truncate any "forward" history when a new manual navigation occurs.
        self._extent_stack = self._extent_stack[: self._extent_index + 1]
        self._extent_stack.append(bounds)
        self._extent_index = len(self._extent_stack) - 1
        self._persist_view()

    def go_to_previous_extent(self) -> None:
        if self._extent_index <= 0:
            return
        self._extent_index -= 1
        self._suppress_extent_capture = True
        south, west, north, east = self._extent_stack[self._extent_index]
        self.fit_bounds(south, west, north, east)

    def go_to_next_extent(self) -> None:
        if self._extent_index >= len(self._extent_stack) - 1:
            return
        self._extent_index += 1
        self._suppress_extent_capture = True
        south, west, north, east = self._extent_stack[self._extent_index]
        self.fit_bounds(south, west, north, east)

    # -- Features -----------------------------------------------------------
    def upsert_feature(
        self,
        feature: SpatialFeature,
        coords: list[tuple[float, float]],
        color: str | None = None,
    ) -> None:
        """coords are (lat, lon) pairs already parsed from geometry_wkt by the caller."""
        geometry_type = (
            feature.geometry_type.value
            if isinstance(feature.geometry_type, GeometryType)
            else str(feature.geometry_type)
        )
        resolved_color = color or get_palette()["btn_focus"].name()
        symbol = resolve_symbol_style(feature.style_key)
        symbol_json = json.dumps(symbol) if symbol else None
        marker_icon = decode_marker_icon(feature.feature_subtype)
        if marker_icon is not None and marker_icon.get("icon") == CUSTOM_ICON_KEY:
            image_url = marker_icon_download_url(marker_icon["attachment_id"])
            marker_icon = {**marker_icon, "imageUrl": image_url} if image_url else None
        marker_icon_json = json.dumps(marker_icon) if marker_icon else None
        self._run_js(
            "upsertFeature("
            f"{json.dumps(feature.id)}, {json.dumps(feature.label)}, {json.dumps(feature.feature_type.value)}, "
            f"{json.dumps(geometry_type)}, "
            f"{json.dumps(json.dumps(coords))}, {json.dumps(resolved_color)}, {json.dumps(symbol_json)}, "
            f"{json.dumps(marker_icon_json)});"
        )

    def remove_feature(self, feature_id: int | str) -> None:
        self._run_js(f"removeFeature({json.dumps(str(feature_id))});")

    def highlight_feature(self, feature_id: int | str) -> None:
        self._run_js(f"highlightFeature({json.dumps(str(feature_id))});")

    def upsert_team_marker(
        self,
        team_id: int | str,
        name: str,
        lat: float,
        lon: float,
        updated_at: str | None = None,
        symbol: TeamSymbolSpec | dict[str, Any] | None = None,
    ) -> None:
        if isinstance(symbol, TeamSymbolSpec):
            symbol_payload: dict[str, Any] = {
                "team_type": symbol.team_type,
                "label": symbol.label,
                "center_text": symbol.center_text,
                "fill_color": symbol.fill_color,
                "fill_highlight_color": symbol.fill_highlight_color,
                "fill_shadow_color": symbol.fill_shadow_color,
                "border_color": symbol.border_color,
                "border_shadow_color": symbol.border_shadow_color,
                "inner_ring_color": symbol.inner_ring_color,
                "text_color": symbol.text_color,
                "status_key": symbol.status_key,
                "icon_url": symbol.icon_url,
            }
        else:
            symbol_payload = dict(symbol or {})
        self._run_js(
            "upsertTeamMarker("
            f"{json.dumps(str(team_id))}, {json.dumps(name)}, {float(lat)}, {float(lon)}, "
            f"{json.dumps(updated_at or '')}, {json.dumps(json.dumps(symbol_payload))});"
        )

    def remove_team_marker(self, team_id: int | str) -> None:
        self._run_js(f"removeTeamMarker({json.dumps(str(team_id))});")

    # -- Persistence --------------------------------------------------------
    def _settings_prefix(self) -> str:
        return f"map_view/{self._incident_id}"

    def _load_saved_view(self) -> dict[str, Any]:
        prefix = self._settings_prefix()
        try:
            zoom = int(_VIEW_SETTINGS.value(f"{prefix}/zoom", _DEFAULT_ZOOM))
        except (TypeError, ValueError):
            zoom = _DEFAULT_ZOOM
        try:
            center_lat = float(_VIEW_SETTINGS.value(f"{prefix}/center_lat", self._incident_center[0]))
            center_lon = float(_VIEW_SETTINGS.value(f"{prefix}/center_lon", self._incident_center[1]))
        except (TypeError, ValueError):
            center_lat, center_lon = self._incident_center
        basemap_key = str(_VIEW_SETTINGS.value(f"{prefix}/basemap_key", _DEFAULT_BASEMAP) or _DEFAULT_BASEMAP)
        if basemap_key not in _BASEMAPS:
            basemap_key = _DEFAULT_BASEMAP
        return {"center_lat": center_lat, "center_lon": center_lon, "zoom": zoom, "basemap_key": basemap_key}

    def _persist_view(self) -> None:
        if not self._ready:
            return
        self._run_js("getMapState();", callback=self._save_view_state)

    def _save_view_state(self, state: Any) -> None:
        if not isinstance(state, dict):
            return
        try:
            center_lat = float(state.get("center_lat"))
            center_lon = float(state.get("center_lon"))
            zoom = int(state.get("zoom"))
        except (TypeError, ValueError):
            return
        basemap_key = str(state.get("basemap_key") or _DEFAULT_BASEMAP)
        prefix = self._settings_prefix()
        _VIEW_SETTINGS.setValue(f"{prefix}/center_lat", center_lat)
        _VIEW_SETTINGS.setValue(f"{prefix}/center_lon", center_lon)
        _VIEW_SETTINGS.setValue(f"{prefix}/zoom", zoom)
        _VIEW_SETTINGS.setValue(f"{prefix}/basemap_key", basemap_key)

    # -- JS bridge ------------------------------------------------------
    def _run_js(self, script: str, callback: Any | None = None) -> None:
        if not self._ready:
            self._pending_js.append((script, callback))
            return
        page = self._view.page()
        if page is None:
            return
        if callback is None:
            page.runJavaScript(script)
        else:
            page.runJavaScript(script, 0, callback)


BASEMAPS = _BASEMAPS
