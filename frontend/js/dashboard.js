requireAuth();

const listEl = document.getElementById('links');
const msgEl = document.getElementById('msg');
const formEl = document.getElementById('create-form');
const createBtn = document.getElementById('create-btn');

document.getElementById('logout').addEventListener('click', logout);

function showMsg(text, ok) {
  msgEl.textContent = text;
  msgEl.className = 'text-sm mt-3 min-h-[1.25rem] ' + (ok ? 'text-emerald-600' : 'text-red-600');
}

function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) {
    return navigator.clipboard.writeText(text);
  }
  return new Promise((resolve, reject) => {
    const area = document.createElement('textarea');
    area.value = text;
    area.style.position = 'fixed';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    try {
      document.execCommand('copy') ? resolve() : reject(new Error('Copy failed'));
    } catch (err) {
      reject(err);
    } finally {
      document.body.removeChild(area);
    }
  });
}

function rowHtml(link) {
  const created = new Date(link.created_at).toLocaleDateString();
  const badge = link.expired
    ? '<span class="ml-2 text-xs bg-amber-100 text-amber-800 px-1.5 py-0.5 rounded">expired</span>'
    : '';
  return `
    <tr class="border-b border-slate-100">
      <td class="py-3 pr-4 font-mono">
        <a class="text-indigo-600 hover:underline" href="${esc(link.short_url)}" target="_blank" rel="noopener">${esc(link.short_url)}</a>${badge}
      </td>
      <td class="py-3 pr-4 max-w-xs truncate text-slate-600" title="${esc(link.original_url)}">${esc(link.original_url)}</td>
      <td class="py-3 pr-4 text-right font-semibold">${link.total_clicks}</td>
      <td class="py-3 pr-4 text-slate-500 whitespace-nowrap">${esc(created)}</td>
      <td class="py-3">
        <div class="flex flex-wrap gap-2">
          <button class="btn" data-copy="${esc(link.short_url)}">Copy</button>
          <button class="btn" data-qr="${esc(link.slug)}">QR</button>
          <a class="btn" href="analytics.html?slug=${encodeURIComponent(link.slug)}">Analytics</a>
          <a class="btn" href="${esc(link.stats_url)}" target="_blank" rel="noopener">Public</a>
        </div>
      </td>
    </tr>`;
}

async function loadLinks() {
  try {
    const links = await api('/links');
    if (links.length === 0) {
      listEl.innerHTML =
        '<tr><td colspan="5" class="py-8 text-center text-slate-400">No links yet. Create your first one above.</td></tr>';
      return;
    }
    listEl.innerHTML = links.map(rowHtml).join('');
  } catch (err) {
    showMsg(err.message, false);
  }
}

formEl.addEventListener('submit', async (event) => {
  event.preventDefault();
  showMsg('', true);
  createBtn.disabled = true;

  const body = { url: document.getElementById('url').value.trim() };
  const slug = document.getElementById('slug').value.trim();
  const expires = document.getElementById('expires').value;
  if (slug) body.custom_slug = slug;
  if (expires) body.expires_at = new Date(expires).toISOString();

  try {
    const link = await api('/links', { method: 'POST', body });
    formEl.reset();
    showMsg('Created ' + link.short_url, true);
    await loadLinks();
  } catch (err) {
    showMsg(err.message, false);
  } finally {
    createBtn.disabled = false;
  }
});

listEl.addEventListener('click', async (event) => {
  const copyBtn = event.target.closest('[data-copy]');
  const qrBtn = event.target.closest('[data-qr]');

  if (copyBtn) {
    try {
      await copyText(copyBtn.dataset.copy);
      const original = copyBtn.textContent;
      copyBtn.textContent = 'Copied!';
      setTimeout(() => (copyBtn.textContent = original), 1200);
    } catch (err) {
      showMsg('Could not copy to clipboard', false);
    }
  }

  if (qrBtn) {
    try {
      const response = await api('/links/' + encodeURIComponent(qrBtn.dataset.qr) + '/qrcode', { raw: true });
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = qrBtn.dataset.qr + '-qr.png';
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      showMsg(err.message, false);
    }
  }
});

loadLinks();
