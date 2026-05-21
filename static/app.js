/* ==========================================================
   BharatCart Analytics — Dashboard JavaScript
   Indian E-Commerce · Customer Purchase Behavior Analysis
   ========================================================== */

'use strict';

/* ── Chart.js Global Defaults ───────────────────────────── */
Chart.defaults.color          = '#94a3b8';
Chart.defaults.borderColor    = 'rgba(255,255,255,0.06)';
Chart.defaults.font.family    = "'Inter', sans-serif";
Chart.defaults.plugins.tooltip.backgroundColor = '#0c111c';
Chart.defaults.plugins.tooltip.borderWidth     = 1;
Chart.defaults.plugins.tooltip.padding         = 12;

/* ── Indian Colour Palette ───────────────────────────────── */
const PALETTE = [
  '#FF9933','#10b981','#22d3ee','#8b5cf6',
  '#f43f5e','#f97316','#14b8a6','#3b82f6',
  '#a78bfa','#34d399','#fb923c','#60a5fa',
  '#e879f9','#4ade80','#f472b6'
];

/* ── Rupee Formatter ─────────────────────────────────────── */
function fmtINR(v) {
  if (v >= 10_000_000) return `₹${(v/10_000_000).toFixed(2)} Cr`;
  if (v >= 100_000)    return `₹${(v/100_000).toFixed(2)} L`;
  if (v >= 1_000)      return `₹${(v/1_000).toFixed(1)}K`;
  return `₹${v.toFixed(0)}`;
}

function fmtNum(v) {
  return new Intl.NumberFormat('en-IN').format(Math.round(v));
}

/* ── Counter Animation ───────────────────────────────────── */
function animateCounter(el, end, fmt) {
  const dur = 1500;
  const t0  = performance.now();
  function tick(now) {
    const p = Math.min((now - t0) / dur, 1);
    const e = 1 - Math.pow(1 - p, 4);
    el.textContent = fmt(end * e);
    if (p < 1) requestAnimationFrame(tick);
    else el.textContent = fmt(end);
  }
  requestAnimationFrame(tick);
}

/* ── Fetch Helper ────────────────────────────────────────── */
async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}: ${url}`);
  return res.json();
}

/* ── Chart Registry ──────────────────────────────────────── */
const charts = {};
function destroyChart(key) { if (charts[key]) { charts[key].destroy(); delete charts[key]; } }

/* ── Tooltip border colour helper ───────────────────────── */
function ttBorder(color) {
  return { borderColor: color + '66' };
}

/* ══════════════════════════════════════════════════════
   1. KPI CARDS
══════════════════════════════════════════════════════ */
async function loadKPIs() {
  const d = await fetchJSON('/api/kpis');

  animateCounter(document.getElementById('val-revenue'), d.total_revenue,  fmtINR);
  animateCounter(document.getElementById('val-txns'),    d.total_txns,     fmtNum);
  animateCounter(document.getElementById('val-aov'),     d.avg_order_value, fmtINR);

  document.getElementById('val-city').textContent     = d.top_city     || '—';
  document.getElementById('val-payment').textContent  = d.top_payment  || '—';
  document.getElementById('val-category').textContent = d.top_category || '—';

  // Update model badge
  const badge = document.getElementById('modelBadge');
  if (badge) { badge.textContent = 'Model Ready'; badge.classList.add('ready'); }
}

/* ══════════════════════════════════════════════════════
   2. MONTHLY SALES — Dual-axis Line + Bar
══════════════════════════════════════════════════════ */
async function loadMonthlySales() {
  const data   = await fetchJSON('/api/monthly_sales');
  const labels = data.map(d => d.month);
  const sales  = data.map(d => d.sales);
  const orders = data.map(d => d.orders);

  const ctx = document.getElementById('monthlySalesChart').getContext('2d');
  destroyChart('monthly');

  const grad = ctx.createLinearGradient(0, 0, 0, 320);
  grad.addColorStop(0, 'rgba(255,153,51,0.4)');
  grad.addColorStop(1, 'rgba(255,153,51,0.0)');

  charts.monthly = new Chart(ctx, {
    data: {
      labels,
      datasets: [
        {
          type: 'line',
          label: 'Revenue (₹)',
          data: sales,
          borderColor: '#FF9933',
          borderWidth: 3,
          backgroundColor: grad,
          fill: true,
          tension: 0.45,
          pointBackgroundColor: '#FF9933',
          pointBorderColor: '#fff',
          pointBorderWidth: 2,
          pointRadius: 5,
          pointHoverRadius: 8,
          yAxisID: 'yRev',
        },
        {
          type: 'bar',
          label: 'Orders',
          data: orders,
          backgroundColor: 'rgba(34,211,238,0.2)',
          borderColor: '#22d3ee',
          borderWidth: 1.5,
          borderRadius: 5,
          yAxisID: 'yOrd',
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { position: 'top', labels: { usePointStyle: true, padding: 20 } },
        tooltip: {
          ...ttBorder('#FF9933'),
          callbacks: {
            label: ctx => ctx.datasetIndex === 0
              ? ` Revenue: ${fmtINR(ctx.raw)}`
              : ` Orders: ${fmtNum(ctx.raw)}`
          }
        }
      },
      scales: {
        x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748b' } },
        yRev: {
          position: 'left',
          grid: { color: 'rgba(255,255,255,0.04)' },
          ticks: { color: '#FF9933', callback: v => fmtINR(v) }
        },
        yOrd: {
          position: 'right',
          grid: { drawOnChartArea: false },
          ticks: { color: '#22d3ee', callback: v => fmtNum(v) }
        }
      }
    }
  });
}

/* ══════════════════════════════════════════════════════
   3. CITY REVENUE — Horizontal Bar
══════════════════════════════════════════════════════ */
async function loadCityRevenue() {
  const data = await fetchJSON('/api/city_sales');
  const sorted = [...data].sort((a, b) => b.revenue - a.revenue);

  const ctx = document.getElementById('cityRevenueChart').getContext('2d');
  destroyChart('city');

  charts.city = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: sorted.map(d => d.city),
      datasets: [{
        label: 'Revenue',
        data: sorted.map(d => d.revenue),
        backgroundColor: PALETTE,
        borderRadius: 7,
        borderSkipped: false,
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true, maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: c => ` ${fmtINR(c.raw)}` } }
      },
      scales: {
        x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748b', callback: v => fmtINR(v) } },
        y: { grid: { display: false }, ticks: { color: '#94a3b8', font: { size: 11 } } }
      }
    }
  });
}

/* ══════════════════════════════════════════════════════
   4. STATE REVENUE — Horizontal Bar
══════════════════════════════════════════════════════ */
async function loadStateRevenue() {
  const data = await fetchJSON('/api/state_sales');
  const sorted = [...data].sort((a, b) => b.revenue - a.revenue);

  const ctx = document.getElementById('stateRevenueChart').getContext('2d');
  destroyChart('state');

  charts.state = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: sorted.map(d => d.state),
      datasets: [{
        label: 'Revenue',
        data: sorted.map(d => d.revenue),
        backgroundColor: PALETTE.slice(2),
        borderRadius: 7,
        borderSkipped: false,
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true, maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: c => ` ${fmtINR(c.raw)}` } }
      },
      scales: {
        x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748b', callback: v => fmtINR(v) } },
        y: { grid: { display: false }, ticks: { color: '#94a3b8', font: { size: 11 } } }
      }
    }
  });
}

/* ══════════════════════════════════════════════════════
   5. PAYMENT METHODS — Doughnut + List
══════════════════════════════════════════════════════ */
async function loadPayments() {
  const data   = await fetchJSON('/api/payment_usage');
  const sorted = [...data].sort((a, b) => b.count - a.count);
  const total  = sorted.reduce((s, d) => s + d.count, 0);

  const ctx = document.getElementById('paymentDonutChart').getContext('2d');
  destroyChart('payment');

  charts.payment = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: sorted.map(d => d.type),
      datasets: [{
        data: sorted.map(d => d.count),
        backgroundColor: PALETTE,
        borderColor: '#0c111c',
        borderWidth: 3,
        hoverOffset: 10,
      }]
    },
    options: {
      responsive: true, maintainAspectRatio: false, cutout: '68%',
      plugins: {
        legend: { position: 'bottom', labels: { padding: 14, usePointStyle: true, pointStyleWidth: 10 } },
        tooltip: {
          callbacks: {
            label: c => ` ${c.label}: ${fmtNum(c.raw)} (${((c.raw/total)*100).toFixed(1)}%)`
          }
        }
      }
    }
  });

  /* Animated payment bars */
  const listEl = document.getElementById('paymentList');
  listEl.innerHTML = '';
  sorted.forEach((item, i) => {
    const pct = (item.count / total * 100).toFixed(1);
    const row = document.createElement('div');
    row.className = 'payment-row';
    row.innerHTML = `
      <span class="payment-name">${item.type}</span>
      <div class="payment-bar-wrap">
        <div class="payment-bar" style="width:0%;background:${PALETTE[i]};" data-w="${pct}"></div>
      </div>
      <span class="payment-count">${fmtNum(item.count)}</span>`;
    listEl.appendChild(row);
  });
  requestAnimationFrame(() => {
    document.querySelectorAll('.payment-bar').forEach(b => { b.style.width = b.dataset.w + '%'; });
  });
}

/* ══════════════════════════════════════════════════════
   6. TOP CATEGORIES — Vertical Bar
══════════════════════════════════════════════════════ */
async function loadTopProducts() {
  const data   = await fetchJSON('/api/top_products');
  const sorted = [...data].sort((a, b) => b.revenue - a.revenue);

  const ctx = document.getElementById('topProductsChart').getContext('2d');
  destroyChart('products');

  charts.products = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: sorted.map(d => d.product_id),   // product_id now holds category name
      datasets: [{
        label: 'Revenue (₹)',
        data: sorted.map(d => d.revenue),
        backgroundColor: PALETTE,
        borderRadius: 8,
        borderSkipped: false,
      }]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: c => ` Revenue: ${fmtINR(c.raw)}`,
            afterLabel: (c) => {
              const item = sorted[c.dataIndex];
              return [` Orders: ${fmtNum(item.orders)}`, ` Avg Rating: ${item.avg_rating}`];
            }
          }
        }
      },
      scales: {
        x: { grid: { display: false }, ticks: { color: '#64748b', maxRotation: 35, font: { size: 10 } } },
        y: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748b', callback: v => fmtINR(v) } }
      }
    }
  });
}

/* ══════════════════════════════════════════════════════
   7. DEVICE USAGE — Doughnut
══════════════════════════════════════════════════════ */
async function loadDeviceChart() {
  const data = await fetchJSON('/api/device_usage');
  const ctx  = document.getElementById('deviceChart').getContext('2d');
  destroyChart('device');

  charts.device = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: data.map(d => d.device),
      datasets: [{
        data: data.map(d => d.count),
        backgroundColor: ['#FF9933','#22d3ee','#8b5cf6'],
        borderColor: '#0c111c', borderWidth: 3, hoverOffset: 8,
      }]
    },
    options: {
      responsive: true, maintainAspectRatio: false, cutout: '65%',
      plugins: {
        legend: { position: 'bottom', labels: { padding: 12, usePointStyle: true } },
        tooltip: { callbacks: { label: c => ` ${c.label}: ${fmtNum(c.raw)}` } }
      }
    }
  });
}

/* ══════════════════════════════════════════════════════
   8. AGE GROUP — Pie
══════════════════════════════════════════════════════ */
async function loadAgeChart() {
  const data = await fetchJSON('/api/age_analysis');
  const ctx  = document.getElementById('ageChart').getContext('2d');
  destroyChart('age');

  charts.age = new Chart(ctx, {
    type: 'pie',
    data: {
      labels: data.map(d => d.age_group),
      datasets: [{
        data: data.map(d => d.orders),
        backgroundColor: PALETTE.slice(1,6),
        borderColor: '#0c111c', borderWidth: 3, hoverOffset: 8,
      }]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: {
        legend: { position: 'bottom', labels: { padding: 12, usePointStyle: true } },
        tooltip: { callbacks: { label: c => ` ${c.label}: ${fmtNum(c.raw)} orders` } }
      }
    }
  });
}

/* ══════════════════════════════════════════════════════
   9. GENDER SPLIT — Doughnut
══════════════════════════════════════════════════════ */
async function loadGenderChart() {
  const data = await fetchJSON('/api/gender_analysis');
  const ctx  = document.getElementById('genderChart').getContext('2d');
  destroyChart('gender');

  charts.gender = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: data.map(d => d.gender),
      datasets: [{
        data: data.map(d => d.count),
        backgroundColor: ['#22d3ee','#ec4899'],
        borderColor: '#0c111c', borderWidth: 3, hoverOffset: 8,
      }]
    },
    options: {
      responsive: true, maintainAspectRatio: false, cutout: '65%',
      plugins: {
        legend: { position: 'bottom', labels: { padding: 12, usePointStyle: true } },
        tooltip: { callbacks: { label: c => ` ${c.label}: ${fmtNum(c.raw)}` } }
      }
    }
  });
}

/* ══════════════════════════════════════════════════════
   10. AGE PURCHASE RATE — Horizontal Bar
══════════════════════════════════════════════════════ */
async function loadAgeRateChart() {
  const data = await fetchJSON('/api/age_analysis');
  const ctx  = document.getElementById('ageRateChart').getContext('2d');
  destroyChart('ageRate');

  charts.ageRate = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.map(d => d.age_group),
      datasets: [{
        label: 'Purchase Rate (%)',
        data: data.map(d => d.purchase_rate),
        backgroundColor: PALETTE.slice(1,6),
        borderRadius: 8,
        borderSkipped: false,
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true, maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: c => ` Purchase Rate: ${c.raw}%` } }
      },
      scales: {
        x: {
          grid: { color: 'rgba(255,255,255,0.04)' },
          ticks: { color: '#64748b', callback: v => v + '%' },
          max: 100
        },
        y: { grid: { display: false }, ticks: { color: '#94a3b8' } }
      }
    }
  });
}

/* ══════════════════════════════════════════════════════
   PREDICTION BUTTON
══════════════════════════════════════════════════════ */
async function populatePredictForm() {
  try {
    // 1. Populate Cities
    const cities = await fetchJSON('/api/city_sales');
    const citySelect = document.getElementById('city');
    if (citySelect) {
      citySelect.innerHTML = '';
      cities.sort((a, b) => a.city.localeCompare(b.city));
      cities.forEach(c => {
        const opt = document.createElement('option');
        opt.value = c.city;
        opt.textContent = c.city;
        if (c.city.toLowerCase() === 'bangalore') opt.selected = true;
        citySelect.appendChild(opt);
      });
    }

    // 2. Populate States
    const states = await fetchJSON('/api/state_sales');
    const stateSelect = document.getElementById('state');
    if (stateSelect) {
      stateSelect.innerHTML = '';
      states.sort((a, b) => a.state.localeCompare(b.state));
      states.forEach(s => {
        const opt = document.createElement('option');
        opt.value = s.state;
        opt.textContent = s.state;
        if (s.state.toLowerCase() === 'karnataka') opt.selected = true;
        stateSelect.appendChild(opt);
      });
    }

    // 3. Populate Categories
    const categories = await fetchJSON('/api/top_products');
    const catSelect = document.getElementById('category');
    if (catSelect) {
      catSelect.innerHTML = '';
      categories.sort((a, b) => a.product_id.localeCompare(b.product_id));
      categories.forEach(c => {
        const opt = document.createElement('option');
        opt.value = c.product_id;
        opt.textContent = c.product_id;
        if (c.product_id.toLowerCase() === 'electronics') opt.selected = true;
        catSelect.appendChild(opt);
      });
    }

    // 4. Populate Payment Methods
    const payments = await fetchJSON('/api/payment_usage');
    const paySelect = document.getElementById('payment_method');
    if (paySelect) {
      paySelect.innerHTML = '';
      payments.sort((a, b) => a.type.localeCompare(b.type));
      payments.forEach(p => {
        const opt = document.createElement('option');
        opt.value = p.type;
        opt.textContent = p.type;
        if (p.type.toLowerCase() === 'upi') opt.selected = true;
        paySelect.appendChild(opt);
      });
    }

    // 5. Populate Device Types
    const devices = await fetchJSON('/api/device_usage');
    const devSelect = document.getElementById('device_type');
    if (devSelect) {
      devSelect.innerHTML = '';
      devices.sort((a, b) => a.device.localeCompare(b.device));
      devices.forEach(d => {
        const opt = document.createElement('option');
        opt.value = d.device;
        opt.textContent = d.device;
        if (d.device.toLowerCase() === 'mobile') opt.selected = true;
        devSelect.appendChild(opt);
      });
    }
  } catch (err) {
    console.error("Failed to populate prediction form:", err);
  }
}

function initSliders() {
  const ageInput = document.getElementById('age');
  const ageVal = document.getElementById('age-val');
  if (ageInput && ageVal) {
    ageInput.addEventListener('input', (e) => {
      ageVal.textContent = e.target.value;
    });
  }

  const discInput = document.getElementById('discount_percentage');
  const discVal = document.getElementById('discount-val');
  if (discInput && discVal) {
    discInput.addEventListener('input', (e) => {
      discVal.textContent = e.target.value + '%';
    });
  }

  const ratingInput = document.getElementById('rating');
  const ratingVal = document.getElementById('rating-val');
  if (ratingInput && ratingVal) {
    ratingInput.addEventListener('input', (e) => {
      ratingVal.textContent = e.target.value;
    });
  }
}

async function initPrediction() {
  // Dynamic form populating & slider binding
  await populatePredictForm();
  initSliders();

  // Helper to load customer profile details and autofill form
  async function loadCustomerProfile(customerId) {
    if (!customerId) return;
    const searchBtn = document.getElementById('autofillBtn');
    const originalText = searchBtn ? searchBtn.textContent : 'Load Profile';
    if (searchBtn) {
      searchBtn.textContent = 'Loading...';
      searchBtn.disabled = true;
    }

    try {
      const data = await fetchJSON(`/api/customer/${encodeURIComponent(customerId.trim())}`);
      
      const fields = [
        'gender', 'age', 'city', 'state', 'category', 'price', 
        'discount_percentage', 'rating', 'quantity', 'payment_method', 
        'session_duration_mins', 'pages_viewed', 'added_to_cart', 
        'cart_abandonment', 'device_type'
      ];

      fields.forEach(field => {
        const el = document.getElementsByName(field)[0] || document.getElementById(field);
        if (el && data[field] !== undefined) {
          const valStr = String(data[field]).trim().toLowerCase();
          if (el.tagName === 'SELECT') {
            let found = false;
            for (let i = 0; i < el.options.length; i++) {
              if (el.options[i].value.toLowerCase() === valStr) {
                el.selectedIndex = i;
                found = true;
                break;
              }
            }
            if (!found) {
              const opt = document.createElement('option');
              opt.value = data[field];
              opt.textContent = data[field];
              opt.selected = true;
              el.appendChild(opt);
            }
          } else {
            el.value = data[field];
          }
          // Dispatch input and change events so listeners (including sliders) update
          el.dispatchEvent(new Event('input'));
          el.dispatchEvent(new Event('change'));
        }
      });

      // Update badge elements
      const ageVal = document.getElementById('age-val');
      if (ageVal && data.age !== undefined) ageVal.textContent = data.age;
      
      const discVal = document.getElementById('discount-val');
      if (discVal && data.discount_percentage !== undefined) discVal.textContent = data.discount_percentage + '%';
      
      const ratingVal = document.getElementById('rating-val');
      if (ratingVal && data.rating !== undefined) ratingVal.textContent = data.rating;

      // Glow effect indicating form autofilled successfully
      const formGrid = document.querySelector('.form-grid');
      if (formGrid) {
        formGrid.style.transition = 'box-shadow 0.3s ease';
        formGrid.style.boxShadow = '0 0 20px rgba(255, 153, 51, 0.3)';
        setTimeout(() => {
          formGrid.style.boxShadow = 'none';
        }, 1000);
      }
    } catch (err) {
      alert(`Customer lookup failed: ${err.message}`);
    } finally {
      if (searchBtn) {
        searchBtn.textContent = originalText;
        searchBtn.disabled = false;
      }
    }
  }

  // Set up Autofill form event listeners
  const searchInput = document.getElementById('customerSearchInput');
  const searchBtn = document.getElementById('autofillBtn');

  if (searchBtn && searchInput) {
    searchBtn.addEventListener('click', () => {
      const custId = searchInput.value.trim();
      if (!custId) {
        alert('Please enter a Customer ID first.');
        return;
      }
      loadCustomerProfile(custId);
    });

    searchInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        searchBtn.click();
      }
    });
  }

  const suggestBtns = document.querySelectorAll('.suggest-btn');
  suggestBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const custId = btn.textContent.trim();
      if (searchInput) {
        searchInput.value = custId;
      }
      loadCustomerProfile(custId);
    });
  });

  const form = document.getElementById('predictForm');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const btn = document.getElementById('predictBtn');
    const res = document.getElementById('predictResult');
    btn.textContent = 'Running AI...';
    btn.disabled = true;
    res.style.display = 'none';

    // Build prediction payload
    const formData = new FormData(form);
    const payload = {};
    formData.forEach((value, key) => {
      if (['age', 'price', 'discount_percentage', 'quantity', 'pages_viewed', 'added_to_cart', 'cart_abandonment'].includes(key)) {
        payload[key] = parseInt(value, 10);
      } else if (['rating', 'session_duration_mins'].includes(key)) {
        payload[key] = parseFloat(value);
      } else {
        payload[key] = value;
      }
    });

    try {
      const response = await fetch('/api/predict', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(payload)
      });
      
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || `HTTP error! status: ${response.status}`);
      }

      const d = await response.json();
      const icon = d.prediction === 1 ? '✅' : '⚠️';
      const conf = d.confidence ? ` (${d.confidence}% confidence)` : '';
      res.innerHTML = `
        <div class="pred-label">${icon} ${d.label}${conf}</div>
        <div class="pred-detail">
          Prediction Code : <strong>${d.prediction}</strong><br>
          ${d.probability
            ? `Probability — Not Purchase: <strong>${(d.probability[0]*100).toFixed(1)}%</strong>
               &nbsp;|&nbsp; Purchase: <strong>${(d.probability[1]*100).toFixed(1)}%</strong>`
            : ''}
        </div>`;
      res.style.display = 'block';
    } catch (err) {
      res.innerHTML = `<div class="pred-label" style="color:#f43f5e;">Model Error</div>
                       <div class="pred-detail">${err.message}</div>`;
      res.style.display = 'block';
    } finally {
      btn.textContent = 'Run AI Prediction \u2192';
      btn.disabled = false;
    }
  });
}

/* ══════════════════════════════════════════════════════
   SIDEBAR SCROLL HIGHLIGHT
══════════════════════════════════════════════════════ */
function initNavHighlight() {
  const sections = document.querySelectorAll('section[id]');
  const navItems = document.querySelectorAll('.nav-item');
  const io = new IntersectionObserver(entries => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        navItems.forEach(n => n.classList.remove('active'));
        const a = document.querySelector(`#nav-${e.target.id}`);
        if (a) a.classList.add('active');
      }
    });
  }, { rootMargin: '-25% 0px -65% 0px' });
  sections.forEach(s => io.observe(s));
}

/* ══════════════════════════════════════════════════════
   HAMBURGER
══════════════════════════════════════════════════════ */
function initHamburger() {
  document.getElementById('hamburgerBtn').addEventListener('click', () => {
    document.getElementById('sidebar').classList.toggle('open');
  });
}

/* ══════════════════════════════════════════════════════
   REFRESH
══════════════════════════════════════════════════════ */
function initRefresh() {
  document.getElementById('refreshBtn').addEventListener('click', async e => {
    const btn = e.currentTarget;
    btn.classList.add('spinning');
    await loadAll();
    setTimeout(() => btn.classList.remove('spinning'), 700);
  });
}

/* ══════════════════════════════════════════════════════
   LOAD ALL
══════════════════════════════════════════════════════ */
async function loadAll() {
  await Promise.all([
    loadKPIs(),
    loadMonthlySales(),
    loadCityRevenue(),
    loadStateRevenue(),
    loadPayments(),
    loadTopProducts(),
    loadDeviceChart(),
    loadAgeChart(),
    loadGenderChart(),
    loadAgeRateChart(),
  ]);
}

/* ══════════════════════════════════════════════════════
   INIT ON DOM READY
══════════════════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', async () => {
  initNavHighlight();
  initHamburger();
  initRefresh();
  await initPrediction();
  await loadAll();
});
