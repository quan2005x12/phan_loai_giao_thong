const API_BASE = '/api/v1';

async function handleResponse(res) {
  if (!res.ok) {
    let msg = `Lỗi máy chủ (${res.status})`;
    try {
      const data = await res.json();
      if (data.detail) msg = data.detail;
    } catch {
      // ignore non-json error
    }
    throw new Error(msg);
  }
  if (res.status === 204) return null;
  return res.json();
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  return handleResponse(res);
}

export async function predictImage({ file, mode, method, minClipConf }) {
  const form = new FormData();
  form.append('file', file);
  form.append('mode', mode);
  form.append('method', method);
  form.append('min_clip_conf', String(minClipConf));
  form.append('save_history', 'true');

  const res = await fetch(`${API_BASE}/predictions/image`, {
    method: 'POST',
    body: form,
  });
  return handleResponse(res);
}

export async function fetchRules(params = {}) {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '' && v !== 'all') {
      qs.set(k, String(v));
    }
  });
  const res = await fetch(`${API_BASE}/rules?${qs.toString()}`);
  return handleResponse(res);
}

export async function fetchAnalytics() {
  const res = await fetch(`${API_BASE}/analytics`);
  return handleResponse(res);
}

export async function fetchHistory(limit = 30) {
  const res = await fetch(`${API_BASE}/history?limit=${limit}`);
  return handleResponse(res);
}

export async function fetchHistoryDetail(id) {
  const res = await fetch(`${API_BASE}/history/${id}`);
  return handleResponse(res);
}

export async function deleteHistoryRecord(id) {
  const res = await fetch(`${API_BASE}/history/${id}`, { method: 'DELETE' });
  return handleResponse(res);
}
