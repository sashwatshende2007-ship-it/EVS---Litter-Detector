/**
 * EcoVision AI - College Supervisor Emergency Notification System
 * Manages high litter alerts, supervisor dashboard, and alert acknowledgements.
 */

let activeSupervisorFilter = 'ALL';
let currentAcknowledgeId = null;

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
  fetchAlertsCount();
});

// Fetch pending alerts count for navigation badge
async function fetchAlertsCount() {
  try {
    const res = await fetch('/api/notifications');
    if (!res.ok) return;
    const data = await res.json();
    updateNavAlertBadge(data.pending_count);
  } catch (err) {
    console.error('Failed to fetch alerts count:', err);
  }
}

// Update the badge in the navigation bar
function updateNavAlertBadge(count) {
  const badge = document.getElementById('nav-alert-count-badge');
  const headerPill = document.getElementById('header-alert-pill');
  if (badge) {
    badge.textContent = count;
    if (count > 0) {
      badge.classList.remove('hidden');
    } else {
      badge.classList.add('hidden');
    }
  }
  if (headerPill) {
    if (count > 0) {
      headerPill.classList.remove('hidden');
      headerPill.innerHTML = `<span class="w-2 h-2 rounded-full bg-rose-500 mr-1.5"></span>${count} Active Alert${count > 1 ? 's' : ''}`;
    } else {
      headerPill.classList.add('hidden');
    }
  }
}

// Load Supervisor Dashboard Tab Data
async function loadSupervisorDashboard() {
  try {
    // 1. Fetch Supervisor Profile & Thresholds
    const profRes = await fetch('/api/supervisor/profile');
    if (profRes.ok) {
      const profData = await profRes.json();
      renderSupervisorProfile(profData);
    }

    // 2. Fetch Notifications
    const notifRes = await fetch('/api/notifications');
    if (notifRes.ok) {
      const notifData = await notifRes.json();
      renderSupervisorMetrics(notifData);
      renderNotificationsList(notifData.notifications || []);
      updateNavAlertBadge(notifData.pending_count);
    }

  } catch (err) {
    console.error('Failed to load supervisor dashboard:', err);
  }
}

// Render Supervisor Profile Card
function renderSupervisorProfile(data) {
  const sup = data.supervisor || {};
  const th = data.thresholds || {};

  const nameEl = document.getElementById('supervisor-name');
  const titleEl = document.getElementById('supervisor-title');
  const deptEl = document.getElementById('supervisor-dept');
  const emailEl = document.getElementById('supervisor-email');
  const phoneEl = document.getElementById('supervisor-phone');
  const statusEl = document.getElementById('supervisor-duty-status');
  const threshEl = document.getElementById('supervisor-threshold-badge');

  if (nameEl) nameEl.textContent = sup.name || 'Dr. Sarah Mitchell';
  if (titleEl) titleEl.textContent = sup.title || 'Campus Environmental & Facilities Supervisor';
  if (deptEl) deptEl.textContent = sup.department || 'Department of Environmental Safety & Facilities Management';
  if (emailEl) emailEl.textContent = sup.email || 'supervisor.mitchell@greencampus.edu';
  if (phoneEl) phoneEl.textContent = sup.phone || '+1 (555) 019-4821';
  if (statusEl) statusEl.textContent = sup.duty_status || 'Active On Duty';
  if (threshEl) threshEl.textContent = `Alert Threshold: ≥ ${th.litter_quantity || 4} Items or High Severity (≥ 70)`;
}

// Render Supervisor Metric Cards
function renderSupervisorMetrics(data) {
  const totalEl = document.getElementById('metric-total-alerts');
  const pendingEl = document.getElementById('metric-pending-alerts');
  const ackEl = document.getElementById('metric-ack-alerts');

  if (totalEl) totalEl.textContent = data.total_count || 0;
  if (pendingEl) pendingEl.textContent = data.pending_count || 0;
  if (ackEl) ackEl.textContent = data.acknowledged_count || 0;
}

// Filter Supervisor Alerts
function filterSupervisorAlerts(status) {
  activeSupervisorFilter = status;

  // Update filter buttons styling
  ['ALL', 'PENDING_ACTION', 'ACKNOWLEDGED'].forEach(s => {
    const btn = document.getElementById(`filter-alert-btn-${s.toLowerCase()}`);
    if (btn) {
      if (s === status) {
        btn.className = 'px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-700 text-white shadow-xs transition';
      } else {
        btn.className = 'px-3 py-1.5 rounded-lg text-xs font-medium text-slate-600 bg-white border border-slate-200 hover:bg-slate-50 transition';
      }
    }
  });

  // Re-fetch or filter list
  fetch(`/api/notifications?status=${status}`)
    .then(res => res.json())
    .then(data => {
      renderNotificationsList(data.notifications || []);
    })
    .catch(err => console.error(err));
}

// Render Notifications List Cards
function renderNotificationsList(notifications) {
  const container = document.getElementById('supervisor-alerts-list');
  if (!container) return;

  if (!notifications || notifications.length === 0) {
    container.innerHTML = `
      <div class="clean-card p-8 text-center text-slate-500 bg-white">
        <i data-lucide="check-circle" class="w-8 h-8 text-emerald-600 mx-auto mb-2"></i>
        <h4 class="text-sm font-semibold text-slate-700">No Emergency Alerts Matching Filter</h4>
        <p class="text-xs text-slate-500 mt-1">There are no pending high litter alerts under the current filter criteria.</p>
      </div>
    `;
    if (window.lucide) lucide.createIcons();
    return;
  }

  container.innerHTML = '';

  notifications.forEach(n => {
    const isPending = n.status === 'PENDING_ACTION';
    const card = document.createElement('div');
    card.className = `clean-card p-5 border transition ${isPending ? 'border-l-4 border-l-rose-600 bg-white' : 'border-slate-200 bg-slate-50/50'}`;

    const dt = new Date(n.created_at);
    const dateFormatted = isNaN(dt.getTime()) ? n.created_at : dt.toLocaleDateString('en-US', {
      month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit'
    });

    const statusBadge = isPending ?
      `<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold bg-rose-50 text-rose-700 border border-rose-200">
        <span class="w-1.5 h-1.5 rounded-full bg-rose-600 mr-1.5"></span>
        HIGH LITTER ALERT • PENDING SUPERVISOR ACTION
      </span>` :
      `<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
        <i data-lucide="check" class="w-3 h-3 mr-1 text-emerald-600"></i>
        ACKNOWLEDGED BY SUPERVISOR
      </span>`;

    const imgThumb = n.image_path ? `/static/uploads/${n.image_path}` : '';

    card.innerHTML = `
      <div class="flex flex-col md:flex-row md:items-start justify-between gap-4">
        
        <div class="flex-1 space-y-2.5">
          
          <div class="flex items-center justify-between flex-wrap gap-2">
            <div class="flex items-center space-x-2">
              <span class="font-mono text-xs font-bold text-slate-800">${n.alert_uid}</span>
              ${statusBadge}
            </div>
            <span class="text-xs text-slate-500 flex items-center">
              <i data-lucide="clock" class="w-3.5 h-3.5 mr-1 text-slate-400"></i>
              ${dateFormatted}
            </span>
          </div>

          <div>
            <h4 class="text-sm font-bold text-slate-900">${n.location_name || 'Campus Observation Point'}</h4>
            <p class="text-xs text-slate-600 mt-0.5">${n.supervisor_notes || n.notes || 'Automated AI threshold breach: High litter quantity detected in public space.'}</p>
          </div>

          <!-- Alert Details Grid -->
          <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs pt-1">
            <div class="p-2.5 rounded-lg bg-slate-50 border border-slate-200/80">
              <span class="text-slate-500 block text-[11px]">Detected Quantity</span>
              <strong class="text-rose-600 font-bold text-sm">${n.litter_quantity} Discarded Items</strong>
            </div>
            <div class="p-2.5 rounded-lg bg-slate-50 border border-slate-200/80">
              <span class="text-slate-500 block text-[11px]">Severity Assessment</span>
              <strong class="text-slate-800 font-bold text-sm">${n.severity_score}/100 (${n.severity_level})</strong>
            </div>
            <div class="p-2.5 rounded-lg bg-slate-50 border border-slate-200/80">
              <span class="text-slate-500 block text-[11px]">Safety Threshold</span>
              <strong class="text-slate-700 font-medium">Exceeded (≥ 4 items)</strong>
            </div>
            <div class="p-2.5 rounded-lg bg-slate-50 border border-slate-200/80">
              <span class="text-slate-500 block text-[11px]">Assigned Supervisor</span>
              <strong class="text-slate-800 font-medium">Dr. Sarah Mitchell</strong>
            </div>
          </div>

          ${!isPending && n.acknowledged_at ? `
            <div class="p-2.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-900 flex items-center space-x-2">
              <i data-lucide="check-circle" class="w-4 h-4 text-emerald-600 flex-shrink-0"></i>
              <span>Acknowledged by <strong>${n.acknowledged_by || 'Dr. Sarah Mitchell'}</strong> on ${new Date(n.acknowledged_at).toLocaleString()}. Action: Inspection dispatched.</span>
            </div>
          ` : ''}

        </div>

        <!-- Right Side: Thumbnail & Action Button -->
        <div class="flex flex-row md:flex-col items-center md:items-end justify-between md:justify-start gap-3 flex-shrink-0">
          ${imgThumb ? `
            <div class="w-24 h-20 rounded-lg overflow-hidden border border-slate-200 bg-slate-100 flex-shrink-0">
              <img src="${imgThumb}" alt="Alert Evidence" class="w-full h-full object-cover">
            </div>
          ` : ''}

          ${isPending ? `
            <button onclick="openAcknowledgeModal(${n.id}, '${n.alert_uid}', '${(n.location_name || '').replace(/'/g, "\\'")}', ${n.litter_quantity})" class="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-xs transition flex items-center space-x-1.5 cursor-pointer">
              <i data-lucide="check-square" class="w-3.5 h-3.5"></i>
              <span>Acknowledge Alert</span>
            </button>
          ` : `
            <span class="px-3 py-1.5 rounded-lg bg-slate-100 text-slate-600 text-xs font-medium border border-slate-200 flex items-center space-x-1">
              <i data-lucide="shield-check" class="w-3.5 h-3.5 text-emerald-600"></i>
              <span>Remediated</span>
            </span>
          `}
        </div>

      </div>
    `;

    container.appendChild(card);
  });

  if (window.lucide) lucide.createIcons();
}

// Open Acknowledge Modal
function openAcknowledgeModal(notifId, alertUid, locationName, quantity) {
  currentAcknowledgeId = notifId;
  const modal = document.getElementById('acknowledge-modal');
  const titleEl = document.getElementById('ack-modal-alert-uid');
  const detailsEl = document.getElementById('ack-modal-details');
  const noteInput = document.getElementById('ack-modal-note-input');

  if (titleEl) titleEl.textContent = `Acknowledge Emergency Alert: ${alertUid}`;
  if (detailsEl) detailsEl.textContent = `Location: ${locationName} • Quantity: ${quantity} items detected exceeding safety threshold.`;
  if (noteInput) noteInput.value = 'Grounds & sanitation team notified. Priority clearance scheduled immediately.';

  if (modal) modal.classList.remove('hidden');
}

function closeAcknowledgeModal() {
  const modal = document.getElementById('acknowledge-modal');
  if (modal) modal.classList.add('hidden');
  currentAcknowledgeId = null;
}

// Confirm Acknowledgement
async function confirmAlertAcknowledgement() {
  if (!currentAcknowledgeId) return;

  const btn = document.getElementById('btn-confirm-ack');
  const noteInput = document.getElementById('ack-modal-note-input');
  const notes = noteInput ? noteInput.value : 'Acknowledged by College Supervisor.';

  if (btn) btn.disabled = true;

  try {
    const res = await fetch(`/api/notifications/${currentAcknowledgeId}/acknowledge`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        supervisor_name: 'Dr. Sarah Mitchell',
        notes: notes
      })
    });

    if (!res.ok) throw new Error('Failed to acknowledge notification');

    closeAcknowledgeModal();
    showToast('Alert Acknowledged', 'Emergency notification marked as acknowledged. Campus records updated.', 'success');

    // Refresh list and counts
    loadSupervisorDashboard();

  } catch (err) {
    console.error('Ack error:', err);
    showToast('Action Failed', err.message, 'error');
  } finally {
    if (btn) btn.disabled = false;
  }
}

// Supervisor Demo Account Info Modal
function openSupervisorProfileModal() {
  const modal = document.getElementById('supervisor-profile-modal');
  if (modal) modal.classList.remove('hidden');
}

function closeSupervisorProfileModal() {
  const modal = document.getElementById('supervisor-profile-modal');
  if (modal) modal.classList.add('hidden');
}
