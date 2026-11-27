/**
 * EcoVision AI - Sustainability & Environmental Analytics Module
 * Powered by Chart.js
 */

let categoryChartInstance = null;
let timelineChartInstance = null;

async function loadAnalyticsData() {
  try {
    const res = await fetch('/api/analytics');
    const data = await res.json();

    // Update KPI Card values
    document.getElementById('kpi-total-items').textContent = data.total_items_detected.toLocaleString();
    document.getElementById('kpi-total-weight').textContent = `${data.estimated_total_weight_kg.toFixed(1)} kg`;
    document.getElementById('kpi-plastic-weight').textContent = `${data.plastic_diverted_kg.toFixed(1)} kg`;
    document.getElementById('kpi-co2-offset').textContent = `${data.co2_saved_kg.toFixed(1)} kg`;
    document.getElementById('kpi-resolution-rate').textContent = `${data.resolution_rate_pct}%`;

    // Render Charts
    renderCategoryDoughnutChart(data.category_totals);
    renderTimelineChart();

  } catch (err) {
    console.error('Failed to load analytics:', err);
  }
}

// Render Doughnut Chart for Waste Categories
function renderCategoryDoughnutChart(categoryTotals) {
  const canvas = document.getElementById('category-doughnut-chart');
  if (!canvas || !window.Chart) return;

  const labels = [];
  const counts = [];
  const bgColors = [];

  const categoryMeta = {
    'plastic_bottle': { label: 'Plastic Bottles', color: '#2563EB' },
    'plastic_bag': { label: 'Plastic Bags & Film', color: '#8B5CF6' },
    'food_packaging': { label: 'Food Packaging', color: '#F59E0B' },
    'aluminum_can': { label: 'Aluminum Cans', color: '#EF4444' },
    'paper_cardboard': { label: 'Paper & Cardboard', color: '#10B981' },
    'cup_drink': { label: 'Beverage Cups', color: '#06B6D4' }
  };

  Object.entries(categoryTotals || {}).forEach(([catKey, count]) => {
    const meta = categoryMeta[catKey] || { label: catKey.replace('_', ' '), color: '#64748B' };
    labels.push(meta.label);
    counts.push(count);
    bgColors.push(meta.color);
  });

  if (categoryChartInstance) {
    categoryChartInstance.destroy();
  }

  categoryChartInstance = new Chart(canvas, {
    type: 'doughnut',
    data: {
      labels: labels,
      datasets: [{
        data: counts,
        backgroundColor: bgColors,
        borderColor: '#FFFFFF',
        borderWidth: 2,
        hoverOffset: 6
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: {
            color: '#475569',
            boxWidth: 12,
            font: { size: 11, weight: '500' }
          }
        },
        tooltip: {
          backgroundColor: '#0F172A',
          titleColor: '#F8FAFC',
          bodyColor: '#E2E8F0',
          borderColor: '#334155',
          borderWidth: 1,
          callbacks: {
            label: function(context) {
              const total = context.dataset.data.reduce((a, b) => a + b, 0);
              const val = context.raw;
              const pct = Math.round((val / total) * 100);
              return ` ${context.label}: ${val} items (${pct}%)`;
            }
          }
        }
      },
      cutout: '68%'
    }
  });
}

// Render 14-Day Longitudinal Activity & Severity Line Chart
async function renderTimelineChart() {
  const canvas = document.getElementById('timeline-line-chart');
  if (!canvas || !window.Chart) return;

  try {
    const res = await fetch('/api/reports?severity=ALL&status=all&time_range=all');
    const reports = await res.json();

    // Group reports by day over the past 14 days
    const dayCounts = {};
    const daySeverities = {};
    const dates = [];

    for (let i = 13; i >= 0; i--) {
      const d = new Date();
      d.setDate(d.getDate() - i);
      const dateStr = d.toISOString().split('T')[0];
      dates.push(dateStr);
      dayCounts[dateStr] = 0;
      daySeverities[dateStr] = [];
    }

    reports.forEach(r => {
      const datePart = (r.created_at || '').split('T')[0];
      if (dayCounts.hasOwnProperty(datePart)) {
        dayCounts[datePart] += 1;
        daySeverities[datePart].push(r.severity_score);
      }
    });

    const displayLabels = dates.map(d => {
      const parts = d.split('-');
      return `${parts[1]}/${parts[2]}`;
    });

    const incidentCounts = dates.map(d => dayCounts[d]);
    const avgSeverities = dates.map(d => {
      const scores = daySeverities[d];
      if (!scores || scores.length === 0) return 0;
      return Math.round(scores.reduce((a, b) => a + b, 0) / scores.length);
    });

    if (timelineChartInstance) {
      timelineChartInstance.destroy();
    }

    timelineChartInstance = new Chart(canvas, {
      type: 'line',
      data: {
        labels: displayLabels,
        datasets: [
          {
            label: 'Average Severity (0-100)',
            data: avgSeverities,
            borderColor: '#EF4444',
            backgroundColor: 'rgba(239, 68, 68, 0.15)',
            borderWidth: 2.5,
            fill: true,
            tension: 0.35,
            yAxisID: 'y'
          },
          {
            label: 'Reports Logged',
            data: incidentCounts,
            borderColor: '#10B981',
            backgroundColor: 'rgba(16, 185, 129, 0.25)',
            borderWidth: 2,
            type: 'bar',
            borderRadius: 4,
            yAxisID: 'y1'
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
          mode: 'index',
          intersect: false
        },
        plugins: {
          legend: {
            position: 'top',
            labels: {
              color: '#475569',
              boxWidth: 12,
              font: { size: 11, weight: '500' }
            }
          },
          tooltip: {
            backgroundColor: '#0F172A',
            titleColor: '#F8FAFC',
            bodyColor: '#E2E8F0',
            borderColor: '#334155',
            borderWidth: 1
          }
        },
        scales: {
          x: {
            grid: { color: 'rgba(0,0,0,0.04)' },
            ticks: { color: '#64748B', font: { size: 10 } }
          },
          y: {
            type: 'linear',
            display: true,
            position: 'left',
            min: 0,
            max: 100,
            grid: { color: 'rgba(0,0,0,0.05)' },
            ticks: { color: '#DC2626', font: { size: 10 } },
            title: { display: true, text: 'Severity Score', color: '#DC2626', font: { size: 10, weight: 'bold' } }
          },
          y1: {
            type: 'linear',
            display: true,
            position: 'right',
            min: 0,
            grid: { drawOnChartArea: false },
            ticks: { color: '#15803D', stepSize: 1, font: { size: 10 } },
            title: { display: true, text: 'Reports Count', color: '#15803D', font: { size: 10, weight: 'bold' } }
          }
        }
      }
    });

  } catch (err) {
    console.error('Failed to render timeline chart:', err);
  }
}
