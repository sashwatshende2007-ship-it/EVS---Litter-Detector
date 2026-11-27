/**
 * EcoVision AI - Application Controller & State Manager
 * Professional Clean Palette: Green, White, and Light-Grey
 */

// Global State
window.EcoVisionState = {
  activeTab: 'scanner',
  currentDetection: null,
  reports: [],
  hotspots: [],
  selectedSample: null,
  mapInstance: null,
  isPinDropActive: false
};

// Tab Switching
function switchTab(tabId) {
  window.EcoVisionState.activeTab = tabId;

  // Update tab buttons
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.classList.remove('active', 'bg-white', 'text-emerald-800', 'font-semibold', 'shadow-xs');
    btn.classList.add('text-slate-600', 'hover:text-slate-900');
  });

  const activeBtn = document.getElementById(`tab-btn-${tabId}`);
  if (activeBtn) {
    activeBtn.classList.add('active', 'bg-white', 'text-emerald-800', 'font-semibold', 'shadow-xs');
    activeBtn.classList.remove('text-slate-600', 'hover:text-slate-900');
  }

  // Update mobile tab buttons
  document.querySelectorAll('.mobile-tab-btn').forEach(btn => {
    btn.classList.remove('bg-emerald-700', 'text-white', 'font-semibold');
    btn.classList.add('text-slate-600', 'bg-slate-100');
  });
  const activeMobileBtn = document.getElementById(`mobile-tab-btn-${tabId}`);
  if (activeMobileBtn) {
    activeMobileBtn.classList.add('bg-emerald-700', 'text-white', 'font-semibold');
    activeMobileBtn.classList.remove('text-slate-600', 'bg-slate-100');
  }

  // Update tab content visibility
  document.querySelectorAll('.tab-content').forEach(content => {
    content.classList.add('hidden');
    content.classList.remove('block');
  });

  const activeContent = document.getElementById(`tab-${tabId}`);
  if (activeContent) {
    activeContent.classList.remove('hidden');
    activeContent.classList.add('block');
  }

  // Handle tab-specific lifecycle callbacks
  if (tabId === 'map') {
    setTimeout(() => {
      if (window.initLeafletMap) window.initLeafletMap();
      if (window.refreshMapReports) window.refreshMapReports();
      if (window.EcoVisionState.mapInstance) {
        window.EcoVisionState.mapInstance.invalidateSize();
      }
    }, 100);
  } else if (tabId === 'hotspots') {
    if (window.loadHotspotsData) window.loadHotspotsData();
  } else if (tabId === 'dispatch') {
    if (window.loadDispatchTickets) window.loadDispatchTickets();
    if (window.populateVerificationDropdown) window.populateVerificationDropdown();
  } else if (tabId === 'analytics') {
    if (window.loadAnalyticsData) window.loadAnalyticsData();
  } else if (tabId === 'supervisor') {
    if (window.loadSupervisorDashboard) window.loadSupervisorDashboard();
  }

  if (window.lucide) lucide.createIcons();
}

// Toast Notification System (Light Professional Design)
function showToast(title, message, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = 'toast';

  let iconName = 'info';
  let iconColor = 'text-blue-600';
  let borderHighlight = 'border-slate-200';

  if (type === 'success') {
    iconName = 'check-circle';
    iconColor = 'text-emerald-600';
  } else if (type === 'error') {
    iconName = 'alert-triangle';
    iconColor = 'text-rose-600';
    borderHighlight = 'border-rose-200';
  } else if (type === 'warning') {
    iconName = 'alert-circle';
    iconColor = 'text-amber-600';
    borderHighlight = 'border-amber-200';
  }

  toast.innerHTML = `
    <i data-lucide="${iconName}" class="w-5 h-5 ${iconColor} flex-shrink-0"></i>
    <div class="flex-1 text-xs">
      <div class="font-bold text-slate-900">${title}</div>
      <div class="text-slate-600 mt-0.5">${message}</div>
    </div>
  `;

  container.appendChild(toast);
  if (window.lucide) lucide.createIcons();

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(100%)';
    toast.style.transition = 'all 0.25s ease-out';
    setTimeout(() => toast.remove(), 250);
  }, 4000);
}

// Formula Guide Modal Controls
function openFormulaModal() {
  const modal = document.getElementById('formula-modal');
  if (modal) modal.classList.remove('hidden');
}

function closeFormulaModal() {
  const modal = document.getElementById('formula-modal');
  if (modal) modal.classList.add('hidden');
}

// Print Executive Summary
function printExecutiveReport() {
  window.print();
}

// Application Startup
document.addEventListener('DOMContentLoaded', () => {
  // Initialize sample presets
  if (window.loadSamplePresets) window.loadSamplePresets();
  if (window.fetchAlertsCount) window.fetchAlertsCount();
});
