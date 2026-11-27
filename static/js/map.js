/**
 * EcoVision AI - Interactive Hotspot Map Module
 * Powered by Leaflet, OpenStreetMap, and Leaflet.heat
 */

let map = null;
let markersLayerGroup = null;
let heatmapLayer = null;
let clusterHalosLayerGroup = null;
let tempPinDropMarker = null;

let isHeatmapVisible = true;
let areHalosVisible = true;
let isPinDropActive = false;

// Initialize Leaflet Map
function initLeafletMap() {
  if (map) return;

  const mapContainer = document.getElementById('main-leaflet-map');
  if (!mapContainer) return;

  // Initialize Map View centered on MIT Academy of Engineering, Alandi, Pune
  map = L.map('main-leaflet-map', {
    center: [18.674744, 73.892006],
    zoom: 17,
    zoomControl: true
  });

  // Professional Clean Light Basemap (CartoDB Positron)
  L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/">CARTO</a>',
    subdomains: 'abcd',
    maxZoom: 19
  }).addTo(map);

  markersLayerGroup = L.layerGroup().addTo(map);
  clusterHalosLayerGroup = L.layerGroup().addTo(map);

  window.EcoVisionState.mapInstance = map;

  // Map Click Listener for Pin-Drop Mode
  map.on('click', (e) => {
    if (isPinDropActive) {
      handleMapPinDrop(e.latlng);
    }
  });

  // Initial Fetch of Reports & Hotspots
  refreshMapReports();
  loadMapHotspotHalos();
}

// Fetch and Render Filtered Reports on Map
async function refreshMapReports() {
  if (!map) return;

  const severity = document.getElementById('filter-severity')?.value || 'ALL';
  const category = document.getElementById('filter-category')?.value || 'all';
  const status = document.getElementById('filter-status')?.value || 'all';
  const time = document.getElementById('filter-time')?.value || 'all';

  const params = new URLSearchParams({
    severity: severity,
    category: category,
    status: status,
    time_range: time
  });

  try {
    const res = await fetch(`/api/reports?${params.toString()}`);
    const reports = await res.json();
    window.EcoVisionState.reports = reports;

    renderMapMarkers(reports);
    updateHeatmapData(reports);

    // Update Counter
    const countEl = document.getElementById('map-reports-count');
    if (countEl) {
      countEl.textContent = `Displaying ${reports.length} observations`;
    }

  } catch (err) {
    console.error('Failed to load map reports:', err);
  }
}

// Render Custom Color-Coded Markers
function renderMapMarkers(reports) {
  if (!markersLayerGroup) return;
  markersLayerGroup.clearLayers();

  reports.forEach(r => {
    let color = '#3B82F6'; // Low
    if (r.status === 'resolved') {
      color = '#10B981'; // Resolved / Clean
    } else if (r.severity_level === 'HIGH') {
      color = '#EF4444'; // High
    } else if (r.severity_level === 'MEDIUM') {
      color = '#F59E0B'; // Medium
    }

    // Custom SVG Marker Icon
    const customIcon = L.divIcon({
      className: 'custom-leaflet-marker',
      html: `
        <div style="position: relative; display: flex; align-items: center; justify-content: center;">
          <div style="width: 28px; height: 28px; border-radius: 50%; background: ${color}; border: 3px solid #FFFFFF; box-shadow: 0 4px 10px rgba(0,0,0,0.5); display: flex; align-items: center; justify-content: center; color: #FFFFFF; font-size: 11px; font-weight: bold;">
            ${r.status === 'resolved' ? '✓' : r.detected_items_count}
          </div>
          <div style="position: absolute; bottom: -6px; width: 0; height: 0; border-left: 5px solid transparent; border-right: 5px solid transparent; border-top: 6px solid ${color};"></div>
        </div>
      `,
      iconSize: [28, 34],
      iconAnchor: [14, 34],
      popupAnchor: [0, -32]
    });

    const marker = L.marker([r.latitude, r.longitude], { icon: customIcon });

    // Popup Content with Clean Light Styling
    const catsSummary = Object.entries(r.detected_categories || {})
      .map(([k, count]) => `<span style="background: #F1F5F9; color: #334155; padding: 2px 6px; border-radius: 4px; font-size: 10px; font-weight: 500;">${k.replace('_', ' ')}: ${count}</span>`)
      .join(' ');

    const imgThumb = r.annotated_image ? `/static/uploads/${r.annotated_image}` : (r.original_image ? `/static/uploads/${r.original_image}` : '');

    const popupHtml = `
      <div style="width: 260px; font-family: inherit; background: #FFFFFF;">
        ${imgThumb ? `<div style="height: 120px; width: 100%; overflow: hidden; background: #F1F5F9;"><img src="${imgThumb}" style="width: 100%; height: 100%; object-fit: cover;"></div>` : ''}
        <div style="padding: 12px;">
          <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px;">
            <span style="font-size: 10px; font-weight: bold; color: #15803D; letter-spacing: 0.5px;">${r.report_uid}</span>
            <span style="font-size: 10px; padding: 2px 6px; border-radius: 4px; font-weight: bold; background: ${color}15; color: ${color}; border: 1px solid ${color}33;">
              ${r.status.toUpperCase()}
            </span>
          </div>
          <h4 style="font-size: 13px; font-weight: bold; color: #0F172A; margin: 0 0 4px 0;">${r.location_name || 'Observation Point'}</h4>
          <div style="display: flex; align-items: center; justify-content: space-between; font-size: 11px; color: #64748B; margin-bottom: 8px;">
            <span>Severity: <strong style="color: ${color};">${r.severity_score}/100</strong></span>
            <span>Items: <strong style="color: #0F172A;">${r.detected_items_count}</strong></span>
          </div>
          <div style="display: flex; flex-wrap: wrap; gap: 4px; margin-bottom: 10px;">
            ${catsSummary || '<span style="font-size: 10px; color: #94A3B8;">No items</span>'}
          </div>
          <div style="display: flex; gap: 6px; padding-top: 8px; border-top: 1px solid #E2E8F0;">
            ${r.status !== 'resolved' ? `
              <button onclick="quickUpdateStatus(${r.id}, 'resolved')" style="flex: 1; padding: 6px; background: #15803D; border: none; border-radius: 6px; color: #FFFFFF; font-weight: bold; font-size: 11px; cursor: pointer;">
                Mark Cleaned
              </button>
            ` : `
              <span style="flex: 1; text-align: center; font-size: 11px; color: #15803D; font-weight: bold;">Remediated ✓</span>
            `}
            <button onclick="inspectReportOnMap(${r.id})" style="padding: 6px 10px; background: #F1F5F9; border: 1px solid #CBD5E1; border-radius: 6px; color: #334155; font-size: 11px; font-weight: 500; cursor: pointer;">
              Details
            </button>
          </div>
        </div>
      </div>
    `;

    marker.bindPopup(popupHtml);
    markersLayerGroup.addLayer(marker);
  });
}

// Update Heatmap Layer Data
function updateHeatmapData(reports) {
  if (!map) return;

  const heatPoints = reports.map(r => {
    // Intensity factor between 0.2 and 1.0 based on severity score
    const intensity = Math.max(0.2, r.severity_score / 100.0);
    return [r.latitude, r.longitude, intensity];
  });

  if (heatmapLayer) {
    map.removeLayer(heatmapLayer);
    heatmapLayer = null;
  }

  if (isHeatmapVisible && window.L && L.heatLayer) {
    heatmapLayer = L.heatLayer(heatPoints, {
      radius: 35,
      blur: 25,
      maxZoom: 17,
      gradient: {
        0.2: '#3B82F6',
        0.4: '#10B981',
        0.6: '#F59E0B',
        0.8: '#EF4444',
        1.0: '#991B1B'
      }
    });
    heatmapLayer.addTo(map);
  }
}

// Load Hotspot Halos (DBSCAN Clusters)
async function loadMapHotspotHalos() {
  if (!clusterHalosLayerGroup) return;
  clusterHalosLayerGroup.clearLayers();

  try {
    const res = await fetch('/api/hotspots');
    const data = await res.json();
    window.EcoVisionState.hotspots = data.all_hotspots || [];

    if (!areHalosVisible) return;

    data.all_hotspots.forEach(h => {
      const color = h.priority_color || '#EF4444';
      const circle = L.circle([h.centroid_lat, h.centroid_lng], {
        radius: h.radius_meters || 60,
        color: color,
        fillColor: color,
        fillOpacity: 0.15,
        weight: 2,
        dashArray: h.status_type === 'confirmed' ? null : '4, 4'
      });

      circle.bindTooltip(`
        <strong>${h.location_name}</strong><br>
        Priority: ${h.action_priority} (HPI: ${h.hpi_score})<br>
        Reports: ${h.total_reports} | Avg Severity: ${h.average_severity}
      `, { sticky: true });

      clusterHalosLayerGroup.addLayer(circle);
    });

  } catch (err) {
    console.error('Failed to load hotspot halos:', err);
  }
}

// Toggle Heatmap Layer
function toggleHeatmapLayer() {
  isHeatmapVisible = !isHeatmapVisible;
  const label = document.getElementById('heatmap-btn-label');
  if (label) label.textContent = `Heatmap: ${isHeatmapVisible ? 'ON' : 'OFF'}`;

  if (window.EcoVisionState.reports) {
    updateHeatmapData(window.EcoVisionState.reports);
  }
}

// Toggle Hotspot Cluster Halos
function toggleHotspotHalos() {
  areHalosVisible = !areHalosVisible;
  const label = document.getElementById('halos-btn-label');
  if (label) label.textContent = `Clusters: ${areHalosVisible ? 'ON' : 'OFF'}`;

  loadMapHotspotHalos();
}

// Toggle Pin-Drop Mode
function togglePinDropMode(forceActive = null) {
  isPinDropActive = forceActive !== null ? forceActive : !isPinDropActive;
  window.EcoVisionState.isPinDropActive = isPinDropActive;

  const btn = document.getElementById('btn-pin-drop-mode');
  const label = document.getElementById('pin-drop-label');

  if (isPinDropActive) {
    if (btn) btn.className = 'px-3 py-1.5 rounded-lg bg-emerald-700 text-white border border-emerald-800 text-xs font-semibold flex items-center space-x-1.5 transition shadow-xs';
    if (label) label.textContent = 'Click Map to Drop Pin';
    showToast('Pin Drop Mode Active', 'Click anywhere on the map to set report coordinates.', 'info');
  } else {
    if (btn) btn.className = 'px-3 py-1.5 rounded-lg bg-emerald-50 hover:bg-emerald-100 border border-emerald-300 text-xs font-semibold text-emerald-800 flex items-center space-x-1.5 transition';
    if (label) label.textContent = 'Drop Pin';
  }
}

// Handle Map Click in Pin-Drop Mode
function handleMapPinDrop(latlng) {
  const lat = latlng.lat.toFixed(6);
  const lng = latlng.lng.toFixed(6);

  if (tempPinDropMarker) {
    map.removeLayer(tempPinDropMarker);
  }

  tempPinDropMarker = L.marker([latlng.lat, latlng.lng], {
    icon: L.divIcon({
      className: 'pin-drop-marker',
      html: '<div style="width: 20px; height: 20px; background: #15803D; border: 3px solid #FFFFFF; border-radius: 50%; box-shadow: 0 2px 6px rgba(0,0,0,0.3);"></div>',
      iconSize: [20, 20],
      iconAnchor: [10, 10]
    })
  }).addTo(map);

  // Update inputs in scanner tab
  document.getElementById('input-lat').value = lat;
  document.getElementById('input-lng').value = lng;
  document.getElementById('gps-status-badge').textContent = 'Map Pin Dropped';
  document.getElementById('gps-status-badge').className = 'px-2 py-0.5 rounded text-[11px] font-bold bg-emerald-50 text-emerald-800 border border-emerald-200';

  showToast('Coordinates Selected', `Lat: ${lat}, Lng: ${lng}. Coordinates transferred to Scanner form.`, 'success');
  togglePinDropMode(false);
}

// Apply Filter Dropdowns
function applyMapFilters() {
  refreshMapReports();
}

// Reset Map View to Campus Center
function resetMapView() {
  if (map) {
    map.flyTo([18.674744, 73.892006], 17, { duration: 1.2 });
  }
}

// Quick Update Status from Marker Popup
async function quickUpdateStatus(reportId, status) {
  try {
    const res = await fetch(`/api/reports/${reportId}/status`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: status })
    });

    if (!res.ok) throw new Error('Status update failed');
    showToast('Status Updated', `Report #${reportId} marked as ${status}.`, 'success');
    refreshMapReports();
    loadMapHotspotHalos();

  } catch (err) {
    console.error(err);
    showToast('Update Failed', err.message, 'error');
  }
}

function inspectReportOnMap(reportId) {
  const r = window.EcoVisionState.reports.find(item => item.id === reportId);
  if (r) {
    showToast(`Inspecting ${r.report_uid}`, `${r.location_name} (Severity: ${r.severity_score})`, 'info');
  }
}
