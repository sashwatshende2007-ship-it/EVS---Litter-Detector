/**
 * EcoVision AI - Image Upload, Webcam & Computer Vision Detection Module
 */

let selectedFile = null;
let activeSampleName = null;
let webcamStream = null;

// Initialize dropzone & events
document.addEventListener('DOMContentLoaded', () => {
  const dropZone = document.getElementById('drop-zone');
  const fileInput = document.getElementById('image-input');

  if (dropZone && fileInput) {
    dropZone.addEventListener('click', () => fileInput.click());

    fileInput.addEventListener('change', (e) => {
      if (e.target.files && e.target.files[0]) {
        handleFileSelection(e.target.files[0]);
      }
    });

    dropZone.addEventListener('dragover', (e) => {
      e.preventDefault();
      dropZone.classList.add('border-emerald-500', 'bg-slate-900');
    });

    dropZone.addEventListener('dragleave', () => {
      dropZone.classList.remove('border-emerald-500', 'bg-slate-900');
    });

    dropZone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropZone.classList.remove('border-emerald-500', 'bg-slate-900');
      if (e.dataTransfer.files && e.dataTransfer.files[0]) {
        handleFileSelection(e.dataTransfer.files[0]);
      }
    });
  }
});

// Load Benchmark Presets into Top Strip
async function loadSamplePresets() {
  try {
    const res = await fetch('/api/samples');
    const samples = await res.json();
    const container = document.getElementById('sample-presets-grid');
    if (!container) return;

    container.innerHTML = '';
    samples.forEach(sample => {
      const card = document.createElement('div');
      card.className = 'clean-card p-2.5 cursor-pointer hover:border-emerald-600 hover:shadow-xs transition-all duration-200 flex flex-col items-center text-center space-y-2 group bg-white border border-slate-200/90 rounded-xl';
      card.onclick = () => selectSamplePreset(sample);

      card.innerHTML = `
        <div class="w-full aspect-[4/3] rounded-lg overflow-hidden bg-slate-100 border border-slate-200/80">
          <img src="${sample.thumbnail_url}" alt="${sample.title}" class="w-full h-full object-cover group-hover:scale-105 transition duration-300">
        </div>
        <div class="w-full">
          <span class="text-xs font-semibold text-slate-800 block truncate group-hover:text-emerald-800 transition">${sample.title}</span>
          <span class="text-[10px] text-slate-500 block truncate leading-tight mt-0.5">${sample.subtitle}</span>
        </div>
      `;
      container.appendChild(card);
    });

    if (window.lucide) lucide.createIcons();
  } catch (err) {
    console.error('Failed to load sample presets:', err);
  }
}

// Select a Benchmark Sample Preset
function selectSamplePreset(sample) {
  selectedFile = null;
  activeSampleName = sample.filename;

  // Update File Info Pill
  const pill = document.getElementById('file-info-pill');
  const nameEl = document.getElementById('file-info-name');
  const sizeEl = document.getElementById('file-info-size');
  if (pill && nameEl && sizeEl) {
    pill.classList.remove('hidden');
    nameEl.textContent = `Preset: ${sample.title}`;
    sizeEl.textContent = 'Benchmark Sample';
  }

  // Pre-fill location coordinates
  if (sample.default_coords) {
    document.getElementById('input-lat').value = sample.default_coords.lat.toFixed(6);
    document.getElementById('input-lng').value = sample.default_coords.lng.toFixed(6);
    document.getElementById('input-location-name').value = sample.default_location || sample.title;
  }

  // Preview original image immediately
  showImagePreview(sample.thumbnail_url);
  showToast('Preset Loaded', `Selected "${sample.title}". Click "Execute Real AI Detection" to run inference.`, 'info');
}

// Handle User File Selection (Browse or Drop)
function handleFileSelection(file) {
  selectedFile = file;
  activeSampleName = null;

  const pill = document.getElementById('file-info-pill');
  const nameEl = document.getElementById('file-info-name');
  const sizeEl = document.getElementById('file-info-size');
  if (pill && nameEl && sizeEl) {
    pill.classList.remove('hidden');
    nameEl.textContent = file.name;
    sizeEl.textContent = `${(file.size / (1024 * 1024)).toFixed(2)} MB`;
  }

  const reader = new FileReader();
  reader.onload = (e) => {
    showImagePreview(e.target.result);
  };
  reader.readAsDataURL(file);

  showToast('Photo Loaded', `File "${file.name}" ready for computer vision inference.`, 'info');
}

// Show Image in Canvas Area
function showImagePreview(src) {
  const placeholder = document.getElementById('image-placeholder');
  const mainImg = document.getElementById('main-display-img');
  const splitBox = document.getElementById('split-compare-box');

  if (placeholder) placeholder.classList.add('hidden');
  if (splitBox) splitBox.classList.add('hidden');
  if (mainImg) {
    mainImg.src = src;
    mainImg.classList.remove('hidden');
  }

  // Reset metrics card
  document.getElementById('btn-save-report').disabled = true;
}

// Execute Computer Vision Image Detection
async function executeImageDetection() {
  if (!selectedFile && !activeSampleName) {
    showToast('No Image Selected', 'Please choose a preset benchmark or upload a photo first.', 'warning');
    return;
  }

  const loadingOverlay = document.getElementById('inference-loading-overlay');
  const runBtn = document.getElementById('btn-run-detect');

  if (loadingOverlay) loadingOverlay.classList.remove('hidden');
  if (runBtn) runBtn.disabled = true;

  const formData = new FormData();
  if (selectedFile) {
    formData.append('image', selectedFile);
  } else if (activeSampleName) {
    formData.append('sample_name', activeSampleName);
  }

  try {
    const response = await fetch('/api/detect', {
      method: 'POST',
      body: formData
    });

    const data = await response.json();
    if (!response.ok || !data.success) {
      throw new Error(data.error || 'Computer vision inference failed');
    }

    // Save detection in global state
    window.EcoVisionState.currentDetection = data;

    // Render Results
    renderDetectionResults(data);

    // If EXIF GPS found, auto-populate inputs
    if (data.exif_metadata && data.exif_metadata.has_gps) {
      document.getElementById('input-lat').value = data.exif_metadata.latitude.toFixed(6);
      document.getElementById('input-lng').value = data.exif_metadata.longitude.toFixed(6);
      const exifAlert = document.getElementById('exif-alert-box');
      if (exifAlert) exifAlert.classList.remove('hidden');
      document.getElementById('gps-status-badge').textContent = 'EXIF GPS Extracted';
      document.getElementById('gps-status-badge').className = 'px-2 py-0.5 rounded text-[11px] font-bold bg-emerald-50 text-emerald-800 border border-emerald-200';
    }

    // Enable Save Report button
    document.getElementById('btn-save-report').disabled = false;
    document.getElementById('btn-save-report').className = 'w-full py-3 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-sm shadow-xs flex items-center justify-center space-x-2 transition cursor-pointer';

    // Show Emergency Notification Toast if high quantity alert triggered
    if (data.emergency_alert_triggered) {
      showToast('HIGH LITTER ALERT', `Detected ${data.detected_count} items exceeding safety threshold! Emergency notification dispatched to College Supervisor.`, 'error');
      if (window.fetchAlertsCount) window.fetchAlertsCount();
    } else {
      showToast('Inference Complete', data.message, data.is_clean ? 'success' : 'info');
    }

  } catch (err) {
    console.error('Detection Error:', err);
    showToast('Inference Error', err.message, 'error');
  } finally {
    if (loadingOverlay) loadingOverlay.classList.add('hidden');
    if (runBtn) runBtn.disabled = false;
  }
}

// Render Results onto UI
function renderDetectionResults(data) {
  const sev = data.severity;

  // Update active engine badge
  const engineBadge = document.getElementById('active-engine-badge');
  if (engineBadge) {
    engineBadge.textContent = `Engine: ${data.engine_used}`;
  }

  // Set default view to annotated image
  setImageDisplayMode('annotated');

  // Clean Area Alert
  const cleanAlert = document.getElementById('clean-alert-banner');
  if (cleanAlert) {
    if (data.is_clean) {
      cleanAlert.classList.remove('hidden');
    } else {
      cleanAlert.classList.add('hidden');
    }
  }

  // Emergency High Litter Alert Notification Banner
  const alertBanner = document.getElementById('scanner-emergency-alert-banner');
  const alertQtyText = document.getElementById('scanner-alert-qty-text');
  if (alertBanner) {
    if (data.emergency_alert_triggered) {
      alertBanner.classList.remove('hidden');
      if (alertQtyText) {
        alertQtyText.textContent = `${data.detected_count} litter items detected (Safety Threshold: 4 items)`;
      }
    } else {
      alertBanner.classList.add('hidden');
    }
  }

  // Update KPI scores
  document.getElementById('metric-severity-score').textContent = sev.severity_score;
  document.getElementById('metric-total-items').textContent = data.detected_count;
  document.getElementById('metric-avg-confidence').textContent = `${sev.confidence_stats.average}%`;

  // Classification Badge styling
  const sevBadge = document.getElementById('metric-severity-level');
  sevBadge.textContent = sev.level_info.label;
  sevBadge.className = `text-xs font-bold px-2 py-0.5 rounded-full inline-block ${sev.level_info.badge_class}`;
  document.getElementById('metric-severity-desc').textContent = `${sev.area_coverage_pct}% surface coverage`;

  // Cleanup Priority Alert Box
  document.getElementById('metric-cleanup-priority').textContent = sev.cleanup_priority;
  document.getElementById('metric-cleanup-guidance').textContent = (
    sev.severity_score >= 70 ?
    "Substantial litter cluster detected: Requires immediate priority dispatch within 2-4 hours to prevent environmental dispersal." :
    sev.severity_score >= 35 ?
    "Multiple visible litter items identified: Requires scheduled janitorial sweep within 24-48 hours." :
    "Minor or isolated debris: Standard routine monitoring scheduled."
  );

  // Category Breakdown Pills
  const pillsContainer = document.getElementById('category-pills-container');
  pillsContainer.innerHTML = '';

  if (sev.category_breakdown.length === 0) {
    pillsContainer.innerHTML = '<span class="text-xs text-emerald-700 font-semibold">Zero litter items detected. Environment verified clean!</span>';
  } else {
    sev.category_breakdown.forEach(cat => {
      const pill = document.createElement('span');
      pill.className = 'px-2.5 py-1 rounded-lg text-xs font-semibold flex items-center space-x-1.5 border';
      pill.style.borderColor = cat.color;
      pill.style.backgroundColor = `${cat.color}15`;
      pill.style.color = '#1E293B';
      pill.innerHTML = `
        <span class="w-2 h-2 rounded-full" style="background-color: ${cat.color};"></span>
        <span>${cat.label}: <strong>${cat.count}</strong></span>
        <span class="text-[10px] text-slate-500">(${cat.degradation_years} yrs)</span>
      `;
      pillsContainer.appendChild(pill);
    });
  }

  if (window.lucide) lucide.createIcons();
}

// Image Display Mode Toggle (Annotated, Original, Split)
function setImageDisplayMode(mode) {
  const data = window.EcoVisionState.currentDetection;
  const mainImg = document.getElementById('main-display-img');
  const splitBox = document.getElementById('split-compare-box');
  const splitAnnotated = document.getElementById('split-annotated-img');
  const splitOriginal = document.getElementById('split-original-img');

  // Update button highlights
  ['annotated', 'original', 'split'].forEach(m => {
    const btn = document.getElementById(`btn-view-${m}`);
    if (btn) {
      if (m === mode) {
        btn.className = 'px-2.5 py-1 rounded bg-emerald-700 text-white font-semibold text-xs shadow-xs';
      } else {
        btn.className = 'px-2.5 py-1 rounded text-slate-600 hover:text-slate-900 text-xs';
      }
    }
  });

  if (!data) return;

  if (mode === 'annotated') {
    if (splitBox) splitBox.classList.add('hidden');
    if (mainImg) {
      mainImg.src = data.annotated_url;
      mainImg.classList.remove('hidden');
    }
  } else if (mode === 'original') {
    if (splitBox) splitBox.classList.add('hidden');
    if (mainImg) {
      mainImg.src = data.original_url;
      mainImg.classList.remove('hidden');
    }
  } else if (mode === 'split') {
    if (mainImg) mainImg.classList.add('hidden');
    if (splitBox && splitAnnotated && splitOriginal) {
      splitAnnotated.src = data.annotated_url;
      splitOriginal.src = data.original_url;
      splitBox.classList.remove('hidden');
      updateSplitSlider(50);
    }
  }
}

// Split Comparison Range Slider
function updateSplitSlider(val) {
  const overlayDiv = document.getElementById('split-overlay-div');
  if (overlayDiv) {
    overlayDiv.style.width = `${val}%`;
  }
}

// Preset Landmark Selector
function onLandmarkSelect(val) {
  const landmarks = {
    'quad': { lat: 18.674744, lng: 73.892006, name: 'MITAOE Main Building & Central Courtyard' },
    'cafeteria': { lat: 18.674184, lng: 73.891932, name: 'MITAOE Campus Canteen & Dining Area' },
    'promenade': { lat: 18.675450, lng: 73.891350, name: 'Alandi Road Main Gate & Walkway' },
    'transit': { lat: 18.675600, lng: 73.892650, name: 'MITAOE Student Parking & Bus Bay' },
    'science': { lat: 18.674250, lng: 73.892750, name: 'Engineering Workshop & Lab Lawn' },
    'athletic': { lat: 18.673850, lng: 73.891250, name: 'MITAOE Sports Ground & Garden' }
  };

  if (landmarks[val]) {
    document.getElementById('input-lat').value = landmarks[val].lat.toFixed(6);
    document.getElementById('input-lng').value = landmarks[val].lng.toFixed(6);
    document.getElementById('input-location-name').value = landmarks[val].name;
    document.getElementById('gps-status-badge').textContent = 'Landmark Preset';
  }
}

// HTML5 Geolocation API
function useCurrentGeolocation() {
  if (!navigator.geolocation) {
    showToast('GPS Unsupported', 'Geolocation is not supported by your browser.', 'warning');
    return;
  }

  showToast('Locating Device...', 'Fetching real-time GPS coordinates...', 'info');

  navigator.geolocation.getCurrentPosition(
    (pos) => {
      const lat = pos.coords.latitude;
      const lng = pos.coords.longitude;
      document.getElementById('input-lat').value = lat.toFixed(6);
      document.getElementById('input-lng').value = lng.toFixed(6);
      document.getElementById('gps-status-badge').textContent = 'Device GPS (Active)';
      document.getElementById('gps-status-badge').className = 'px-2 py-0.5 rounded text-[11px] font-bold bg-blue-50 text-blue-800 border border-blue-200';
      showToast('GPS Acquired', `Coordinates set to (${lat.toFixed(4)}, ${lng.toFixed(4)})`, 'success');
    },
    (err) => {
      console.warn('Geolocation error:', err);
      showToast('GPS Denied', 'Falling back to default campus coordinates.', 'warning');
    },
    { enableHighAccuracy: true, timeout: 6000 }
  );
}

// Switch to Hotspot Map & Pick Location with Pin Drop
function switchTabAndPickMapPin() {
  switchTab('map');
  setTimeout(() => {
    if (window.togglePinDropMode) {
      window.togglePinDropMode(true);
      showToast('Pin Drop Mode', 'Click anywhere on the map to set report coordinates.', 'info');
    }
  }, 200);
}

// Submit Verified Report to Database
async function submitEnvironmentalReport() {
  const data = window.EcoVisionState.currentDetection;
  if (!data) {
    showToast('Missing Analysis', 'Please scan an image first.', 'warning');
    return;
  }

  const lat = parseFloat(document.getElementById('input-lat').value);
  const lng = parseFloat(document.getElementById('input-lng').value);
  const locName = document.getElementById('input-location-name').value || 'Campus Observation Zone';
  const notes = document.getElementById('input-report-notes').value || 'Visual AI litter survey.';

  const payload = {
    latitude: lat,
    longitude: lng,
    title: `Litter Report @ ${locName}`,
    location_name: locName,
    original_image: data.original_filename,
    annotated_image: data.annotated_filename,
    detected_items_count: data.detected_count,
    detected_categories: data.severity.category_counts,
    detections: data.detections,
    severity_score: data.severity.severity_score,
    severity_level: data.severity.severity_level,
    cleanup_priority: data.severity.cleanup_priority,
    notes: notes,
    detection_engine: data.engine_used,
    status: data.is_clean ? 'resolved' : 'unresolved'
  };

  try {
    const res = await fetch('/api/reports', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    const saved = await res.json();
    if (!res.ok) throw new Error(saved.error || 'Failed to save report');

    showToast('Report Logged!', `Successfully logged report ${saved.report_uid} to live hotspot database.`, 'success');

    // Switch to Map to view the newly logged marker
    setTimeout(() => {
      switchTab('map');
    }, 1000);

  } catch (err) {
    console.error('Save Report Error:', err);
    showToast('Database Error', err.message, 'error');
  }
}

// Webcam Modal Controls
function triggerWebcamModal() {
  const modal = document.getElementById('webcam-modal');
  const video = document.getElementById('webcam-video');
  if (modal) modal.classList.remove('hidden');

  if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
    navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })
      .then(stream => {
        webcamStream = stream;
        video.srcObject = stream;
      })
      .catch(err => {
        console.warn('Webcam error:', err);
        showToast('Camera Unavailable', 'Unable to access device camera. Please upload an image instead.', 'warning');
        closeWebcamModal();
      });
  }
}

function closeWebcamModal() {
  const modal = document.getElementById('webcam-modal');
  if (modal) modal.classList.add('hidden');
  if (webcamStream) {
    webcamStream.getTracks().forEach(t => t.stop());
    webcamStream = null;
  }
}

function captureWebcamFrame() {
  const video = document.getElementById('webcam-video');
  const canvas = document.getElementById('webcam-canvas');
  if (!video || !canvas) return;

  canvas.width = video.videoWidth || 640;
  canvas.height = video.videoHeight || 480;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

  canvas.toBlob((blob) => {
    const file = new File([blob], `camera_${Date.now()}.jpg`, { type: 'image/jpeg' });
    closeWebcamModal();
    handleFileSelection(file);
    executeImageDetection();
  }, 'image/jpeg', 0.92);
}
