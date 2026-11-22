requireAuth();

const slug = new URLSearchParams(window.location.search).get('slug');
const errorEl = document.getElementById('error');
const PALETTE = ['#4f46e5', '#06b6d4', '#f59e0b', '#10b981', '#ef4444', '#8b5cf6'];

document.getElementById('logout').addEventListener('click', logout);

function showError(message) {
  errorEl.textContent = message;
}

function renderCharts(data) {
  new Chart(document.getElementById('line-chart'), {
    type: 'line',
    data: {
      labels: data.clicks_over_time.labels,
      datasets: [{
        label: 'Clicks',
        data: data.clicks_over_time.values,
        borderColor: '#4f46e5',
        backgroundColor: 'rgba(79,70,229,0.15)',
        fill: true,
        tension: 0.3,
        pointRadius: 2,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
    },
  });

  new Chart(document.getElementById('bar-chart'), {
    type: 'bar',
    data: {
      labels: data.top_referrers.map((r) => r.name),
      datasets: [{
        label: 'Clicks',
        data: data.top_referrers.map((r) => r.count),
        backgroundColor: PALETTE,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
    },
  });

  new Chart(document.getElementById('doughnut-chart'), {
    type: 'doughnut',
    data: {
      labels: data.devices.map((d) => d.name),
      datasets: [{
        data: data.devices.map((d) => d.count),
        backgroundColor: PALETTE,
      }],
    },
    options: { plugins: { legend: { position: 'bottom' } } },
  });

  const countries = document.getElementById('countries');
  if (data.top_countries.length === 0) {
    countries.innerHTML = '<tr><td colspan="2" class="py-4 text-center text-slate-400">No clicks yet</td></tr>';
  } else {
    countries.innerHTML = data.top_countries
      .map((c) => `<tr class="border-b border-slate-100"><td class="py-2">${esc(c.name)}</td><td class="py-2 text-right font-semibold">${c.count}</td></tr>`)
      .join('');
  }
}

async function load() {
  if (!slug) {
    showError('No link selected.');
    return;
  }
  try {
    const data = await api('/links/' + encodeURIComponent(slug) + '/analytics');
    document.getElementById('short').textContent = data.short_url;
    document.getElementById('original').textContent = data.original_url;
    document.getElementById('total').textContent = data.total_clicks;
    document.getElementById('public').href = '/stats/' + encodeURIComponent(slug);
    renderCharts(data);
  } catch (err) {
    showError(err.message);
  }
}

document.getElementById('delete').addEventListener('click', async () => {
  if (!slug || !confirm('Delete this link and all of its click history?')) return;
  try {
    await api('/links/' + encodeURIComponent(slug), { method: 'DELETE' });
    window.location.href = 'dashboard.html';
  } catch (err) {
    showError(err.message);
  }
});

load();
