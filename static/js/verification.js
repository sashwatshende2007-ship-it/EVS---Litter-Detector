/**
 * EcoVision AI - Smart Cleanup Recommendations & Before/After Verification Module
 */

let selectedVerifyReport = null;
let postCleanupFile = null;
let useCleanedSample = false;

// Initialize dropzone for post-cleanup verification
document.addEventListener('DOMContentLoaded', () => {
  const dropZone = document.getElementById('verify-drop-zone');
  const input = document.getElementById('verify-image-input');

  if (dropZone && input) {
    dropZone.addEventListener('click', () => input.click());

    input.addEventListener('change', (e) => {
      if (e.target.files && e.target.files[0]) {
        handlePostCleanupFile(e.target.files[0]);
      }
    });
  }
});

function handlePostCleanupFile(file) {
  postCleanupFile = file;
  useCleanedSample = false;

  const btn = document.getElementById('btn-run-verification');
  if (btn) btn.disabled = false;

  showToast('After Photo Loaded', `Ready to verify cleanup for file "${file.name}".`, 'info');
}

function usePreCleanedSampleForVerification() {
  postCleanupFile = null;
  useCleanedSample = true;

  const btn = document.getElementById('btn-run-verification');
  if (btn) btn.disabled = false;

  showToast('Benchmark Selected', 'Using clean benchmark photograph (0 items) to verify cleanup.', 'success');
}

// Load Dispatch Work Orders
async function loadDispatchTickets() {
  const container = document.getElementById('work-orders-list');
  if (!container) return;

  try {
    const res = await fetch('/api/hotspots');
    const data = await res.json();
    const hotspots = data.top_hotspots || [];

    if (hotspots.length === 0) {
      container.innerHTML = '<div class="glass-card p-6 text-center text-slate-400">No active priority hotspots requiring intervention.</div>';
      return;
    }

    container.innerHTML = '';

    for (const h of hotspots) {
      const recRes = await fetch(`/api/hotspots/${h.cluster_id}/recommendations`);
      if (!recRes.ok) continue;
      const recData = await recRes.json();
      const ticket = recData.dispatch_ticket;

      const card = document.createElement('div');
      card.id = `ticket-${h.cluster_id}`;
      card.className = 'clean-card p-5 border border-slate-200 bg-white space-y-4';

      const equipList = ticket.required_equipment.map(e => `<li class="flex items-center text-xs text-slate-700"><i data-lucide="check" class="w-3.5 h-3.5 mr-2 text-emerald-600"></i>${e}</li>`).join('');
      const infraList = ticket.infrastructure_actions.map(a => `<li class="flex items-start text-xs text-slate-700"><i data-lucide="arrow-right" class="w-3.5 h-3.5 mr-2 text-blue-600 flex-shrink-0 mt-0.5"></i>${a}</li>`).join('');
      const schedList = ticket.operational_schedules.map(s => `<li class="flex items-start text-xs text-slate-700"><i data-lucide="clock" class="w-3.5 h-3.5 mr-2 text-amber-600 flex-shrink-0 mt-0.5"></i>${s}</li>`).join('');

      card.innerHTML = `
        <div class="flex items-start justify-between flex-wrap gap-2 border-b border-slate-200 pb-3">
          <div>
            <div class="flex items-center space-x-2">
              <span class="font-mono text-xs font-bold text-emerald-800">${ticket.ticket_id}</span>
              <span class="px-2 py-0.5 rounded text-[10px] font-bold ${ticket.urgency_badge}">${ticket.urgency_level}</span>
            </div>
            <h4 class="text-base font-bold text-slate-900 mt-1">${ticket.target_location}</h4>
            <p class="text-xs text-slate-500">Centroid Coordinates: <span class="font-mono text-slate-700">${ticket.gps_coordinates}</span></p>
          </div>
          <button onclick="printSingleWorkOrder('${ticket.ticket_id}')" class="px-3 py-1.5 rounded-lg bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 text-xs font-medium flex items-center space-x-1.5 transition">
            <i data-lucide="printer" class="w-3.5 h-3.5 text-slate-600"></i>
            <span>Print Task Card</span>
          </button>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <!-- Crew & Equipment -->
          <div class="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80 space-y-2">
            <span class="font-bold text-slate-900 block">Personnel & Equipment Checklist</span>
            <p class="text-slate-600">Assigned Crew: <strong class="text-slate-800">${ticket.recommended_crew}</strong></p>
            <ul class="space-y-1 pt-1">${equipList}</ul>
          </div>

          <!-- Operational Schedule -->
          <div class="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80 space-y-2">
            <span class="font-bold text-slate-900 block">Janitorial Schedule Adjustments</span>
            <ul class="space-y-1.5">${schedList}</ul>
          </div>
        </div>

        <!-- Infrastructure & Preventative Interventions -->
        <div class="p-3.5 rounded-xl bg-emerald-50/50 border border-emerald-200/80 space-y-2">
          <span class="font-bold text-emerald-800 text-xs block">Preventative Infrastructure Recommendations</span>
          <ul class="space-y-1.5">${infraList}</ul>
        </div>
      `;

      container.appendChild(card);
    }

    if (window.lucide) lucide.createIcons();

  } catch (err) {
    console.error('Failed to load dispatch tickets:', err);
  }
}

// Populate Dropdown for Cleanup Verification
async function populateVerificationDropdown() {
  const select = document.getElementById('verify-incident-select');
  if (!select) return;

  try {
    const res = await fetch('/api/reports?status=unresolved');
    const reports = await res.json();

    select.innerHTML = '<option value="">-- Choose Incident to Verify --</option>';

    reports.forEach(r => {
      const opt = document.createElement('option');
      opt.value = r.id;
      opt.textContent = `${r.report_uid} - ${r.location_name} (Severity: ${r.severity_score})`;
      select.appendChild(opt);
    });

  } catch (err) {
    console.error('Failed to load unresolved reports:', err);
  }
}

// Select an Incident to Verify
async function onSelectVerifyIncident(reportId) {
  if (!reportId) {
    document.getElementById('verify-before-preview')?.classList.add('hidden');
    selectedVerifyReport = null;
    return;
  }

  try {
    const res = await fetch(`/api/reports/${reportId}`);
    const report = await res.json();
    selectedVerifyReport = report;

    const preview = document.getElementById('verify-before-preview');
    const imgEl = document.getElementById('verify-before-img');
    const sevEl = document.getElementById('verify-before-sev');

    if (preview && imgEl && sevEl) {
      preview.classList.remove('hidden');
      imgEl.src = report.annotated_image ? `/static/uploads/${report.annotated_image}` : `/static/uploads/${report.original_image}`;
      sevEl.textContent = `Before Severity: ${report.severity_score}/100`;
    }

  } catch (err) {
    console.error(err);
  }
}

// Run Cleanup Verification Inference & Update Status
async function executeCleanupVerification() {
  if (!selectedVerifyReport) {
    showToast('Select Incident', 'Please choose an unresolved incident from the dropdown first.', 'warning');
    return;
  }

  const btn = document.getElementById('btn-run-verification');
  if (btn) btn.disabled = true;

  showToast('Auditing Cleanup...', 'Executing AI computer vision detection on post-cleanup photograph...', 'info');

  const formData = new FormData();
  if (useCleanedSample) {
    formData.append('sample_name', 'sample_after_cleanup.jpg');
  } else if (postCleanupFile) {
    formData.append('image', postCleanupFile);
  } else {
    showToast('Missing Photo', 'Please upload a post-cleanup photo or use the benchmark clean sample.', 'warning');
    if (btn) btn.disabled = false;
    return;
  }

  try {
    // 1. Run inference on After photo
    const detectRes = await fetch('/api/detect', {
      method: 'POST',
      body: formData
    });
    const detectData = await detectRes.json();

    if (!detectRes.ok || !detectData.success) {
      throw new Error(detectData.error || 'Failed to analyze post-cleanup image');
    }

    const beforeSev = selectedVerifyReport.severity_score;
    const afterSev = detectData.severity.severity_score;

    // Calculate Efficiency Percentage
    let efficiencyPct = 100.0;
    if (beforeSev > 0) {
      efficiencyPct = Math.max(0.0, Math.min(100.0, ((beforeSev - afterSev) / beforeSev) * 100.0));
    }
    efficiencyPct = Math.round(efficiencyPct);

    // 2. Update report status to 'resolved' with audit metrics
    const patchRes = await fetch(`/api/reports/${selectedVerifyReport.id}/status`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        status: 'resolved',
        notes: `Cleanup verified via AI audit. Before Severity: ${beforeSev} -> After Severity: ${afterSev}. Efficiency: ${efficiencyPct}%.`,
        after_image: detectData.annotated_filename,
        after_severity_score: afterSev,
        efficiency_pct: efficiencyPct
      })
    });

    const updatedReport = await patchRes.json();

    // Show Results Box
    const resBox = document.getElementById('verify-result-box');
    const effBadge = document.getElementById('verify-efficiency-badge');
    const summaryText = document.getElementById('verify-summary-text');

    if (resBox && effBadge && summaryText) {
      resBox.classList.remove('hidden');
      effBadge.textContent = `${efficiencyPct}% Waste Reduction`;
      effBadge.className = efficiencyPct >= 80 ? 'px-2 py-0.5 rounded text-xs font-bold bg-emerald-500 text-slate-950' : 'px-2 py-0.5 rounded text-xs font-bold bg-amber-500 text-slate-950';

      summaryText.innerHTML = `
        <strong>Verified Remediated!</strong> Initial litter severity was ${beforeSev}/100. Post-cleanup AI detection confirmed ${detectData.detected_count} visible items (Severity: ${afterSev}/100). 
        <br>Report <strong class="text-white">${updatedReport.report_uid}</strong> is now marked as <strong>Resolved</strong>.
      `;
    }

    showToast('Cleanup Verified!', `Cleanup Efficiency: ${efficiencyPct}%. Report marked as Resolved.`, 'success');

    // Refresh dropdown
    populateVerificationDropdown();

  } catch (err) {
    console.error('Verification Error:', err);
    showToast('Verification Failed', err.message, 'error');
  } finally {
    if (btn) btn.disabled = false;
  }
}

// Highlight Work Order card if opened from Hotspots tab
function highlightWorkOrder(clusterId) {
  const card = document.getElementById(`ticket-${clusterId}`);
  if (card) {
    card.scrollIntoView({ behavior: 'smooth', block: 'center' });
    card.classList.add('border-emerald-500', 'glow-emerald');
    setTimeout(() => {
      card.classList.remove('border-emerald-500', 'glow-emerald');
    }, 3000);
  }
}

// Print Work Order Task Card
function printSingleWorkOrder(ticketId) {
  window.print();
}
