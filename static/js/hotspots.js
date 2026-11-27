/**
 * EcoVision AI - Hotspot Intelligence & Geospatial Analytics Module
 */

async function loadHotspotsData() {
  const container = document.getElementById('top-hotspots-container');
  const tableBody = document.getElementById('clusters-table-body');

  try {
    const res = await fetch('/api/hotspots');
    const data = await res.json();
    window.EcoVisionState.hotspots = data.all_hotspots || [];

    // Render Top 5 Hotspots
    renderTopHotspotsCards(data.top_hotspots, container);

    // Render Full DBSCAN Table
    renderClustersTable(data.all_hotspots, tableBody);

  } catch (err) {
    console.error('Failed to load hotspots:', err);
    if (container) {
      container.innerHTML = `<div class="p-6 text-center text-rose-400">Error computing spatial clusters: ${err.message}</div>`;
    }
  }
}

// Render Top 5 Hotspot Priority Cards
function renderTopHotspotsCards(hotspots, container) {
  if (!container) return;

  if (!hotspots || hotspots.length === 0) {
    container.innerHTML = '<div class="clean-card p-6 text-center text-slate-500 bg-white">No dense litter clusters identified yet. Add more observations!</div>';
    return;
  }

  container.innerHTML = '';
  hotspots.forEach((h, idx) => {
    const rank = idx + 1;
    const card = document.createElement('div');
    card.className = 'clean-card p-5 border border-slate-200 bg-white flex flex-col md:flex-row md:items-center justify-between gap-4 transition hover:border-slate-300';

    const isConfirmed = h.status_type === 'confirmed';
    const statusBadge = isConfirmed ?
      '<span class="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-50 text-rose-700 border border-rose-200 flex items-center"><span class="w-1.5 h-1.5 rounded-full bg-rose-600 mr-1.5"></span>Confirmed Chronic Hotspot</span>' :
      '<span class="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200 flex items-center"><span class="w-1.5 h-1.5 rounded-full bg-amber-600 mr-1.5"></span>Potential Emerging Hotspot</span>';

    card.innerHTML = `
      <div class="flex items-start space-x-4">
        <div class="w-11 h-11 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center justify-center flex-shrink-0 font-bold text-base text-emerald-800">
          #${rank}
        </div>
        <div class="space-y-1.5">
          <div class="flex items-center space-x-2.5 flex-wrap gap-y-1">
            <h4 class="text-base font-bold text-slate-900">${h.location_name}</h4>
            ${statusBadge}
          </div>
          <p class="text-xs text-slate-500 flex items-center space-x-3">
            <span>Centroid: <strong class="font-mono text-slate-700">(${h.centroid_lat.toFixed(4)}, ${h.centroid_lng.toFixed(4)})</strong></span>
            <span>•</span>
            <span>Radius: <strong class="text-slate-700">${h.radius_meters}m</strong></span>
          </p>
          <div class="flex flex-wrap gap-2 pt-1 text-xs">
            <span class="px-2 py-0.5 rounded bg-slate-100 border border-slate-200 text-slate-700">
              Reports: <strong>${h.total_reports}</strong>
            </span>
            <span class="px-2 py-0.5 rounded bg-slate-100 border border-slate-200 text-slate-700">
              Avg Severity: <strong>${h.average_severity}/100</strong>
            </span>
            <span class="px-2 py-0.5 rounded bg-emerald-50 border border-emerald-200 text-emerald-800">
              Dominant: <strong>${h.dominant_category.label} (${h.dominant_category.percentage}%)</strong>
            </span>
            <span class="px-2 py-0.5 rounded bg-rose-50 border border-rose-200 text-rose-700">
              Unresolved: <strong>${h.unresolved_count}</strong>
            </span>
          </div>
        </div>
      </div>

      <div class="flex items-center space-x-3 self-end md:self-center">
        <!-- HPI Gauge -->
        <div class="text-right pr-2">
          <span class="text-[10px] text-slate-500 uppercase tracking-wider block font-semibold">Priority Index</span>
          <span class="text-2xl font-black" style="color: ${h.priority_color};">${h.hpi_score}</span>
          <span class="text-[10px] text-slate-500 block font-semibold">${h.priority_level}</span>
        </div>

        <div class="flex flex-col space-y-1.5">
          <button onclick="zoomToClusterOnMap(${h.centroid_lat}, ${h.centroid_lng})" class="px-3 py-1.5 rounded-lg bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 text-xs font-medium flex items-center space-x-1.5 transition">
            <i data-lucide="map-pin" class="w-3.5 h-3.5 text-blue-600"></i>
            <span>View on Map</span>
          </button>
          <button onclick="openClusterWorkOrder('${h.cluster_id}')" class="px-3 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-medium text-xs flex items-center space-x-1.5 shadow-xs transition">
            <i data-lucide="file-text" class="w-3.5 h-3.5"></i>
            <span>Action Ticket</span>
          </button>
        </div>
      </div>
    `;

    container.appendChild(card);
  });

  if (window.lucide) lucide.createIcons();
}

// Render DBSCAN Clusters Table
function renderClustersTable(clusters, tableBody) {
  if (!tableBody) return;
  tableBody.innerHTML = '';

  if (!clusters || clusters.length === 0) {
    tableBody.innerHTML = '<tr><td colspan="8" class="text-center py-6 text-slate-400">No clusters found.</td></tr>';
    return;
  }

  clusters.forEach(c => {
    const tr = document.createElement('tr');
    tr.className = 'hover:bg-slate-50 transition border-b border-slate-100';
    tr.innerHTML = `
      <td class="py-3 px-4 font-semibold text-slate-800">${c.cluster_id}</td>
      <td class="py-3 px-4 text-slate-600">${c.centroid_lat.toFixed(4)}, ${c.centroid_lng.toFixed(4)}</td>
      <td class="py-3 px-4">
        <span class="px-2 py-0.5 rounded text-[10px] font-semibold ${c.status_type === 'confirmed' ? 'bg-rose-50 text-rose-700 border border-rose-200' : 'bg-amber-50 text-amber-700 border border-amber-200'}">
          ${c.hotspot_status}
        </span>
      </td>
      <td class="py-3 px-4 text-slate-900 font-bold">${c.total_reports}</td>
      <td class="py-3 px-4 text-slate-700">${c.average_severity}</td>
      <td class="py-3 px-4 text-emerald-800 font-medium">${c.dominant_category.label}</td>
      <td class="py-3 px-4 font-bold" style="color: ${c.priority_color};">${c.hpi_score}</td>
      <td class="py-3 px-4 text-right">
        <button onclick="zoomToClusterOnMap(${c.centroid_lat}, ${c.centroid_lng})" class="px-2.5 py-1 rounded bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 text-[11px] font-medium transition">
          Locate
        </button>
      </td>
    `;
    tableBody.appendChild(tr);
  });
}

// Zoom into Cluster Coordinates on Map
function zoomToClusterOnMap(lat, lng) {
  switchTab('map');
  setTimeout(() => {
    if (window.EcoVisionState.mapInstance) {
      window.EcoVisionState.mapInstance.flyTo([lat, lng], 17, { duration: 1.2 });
    }
  }, 200);
}

// Open Action Work Order Ticket in Dispatch Tab
function openClusterWorkOrder(clusterId) {
  switchTab('dispatch');
  setTimeout(() => {
    if (window.highlightWorkOrder) {
      window.highlightWorkOrder(clusterId);
    }
  }, 200);
}

function refreshHotspotAnalytics() {
  showToast('Recomputing...', 'Executing DBSCAN spatial clustering and HPI calculations...', 'info');
  loadHotspotsData();
}
