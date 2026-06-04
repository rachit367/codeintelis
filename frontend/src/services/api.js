

const API_BASE = '/api';

function getHeaders() {
  const token = localStorage.getItem('token');
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers['Authorization'] = `Bearer ${token}`;
  return headers;
}

async function handleResponse(res) {
  if (!res.ok) {
    const err = await res.json().catch(() => ({ message: res.statusText }));
    throw new Error(err.message || err.detail || 'Request failed');
  }
  return res.json();
}


let _refreshing = null;
async function fetchWithRefresh(url, options = {}) {
  let res = await fetch(url, options);
  if (res.status === 401 && localStorage.getItem('refresh_token')) {

    if (!_refreshing) {
      _refreshing = refreshToken().catch(() => null).finally(() => { _refreshing = null; });
    }
    const refreshed = await _refreshing;
    if (refreshed) {

      const newHeaders = { ...options.headers };
      newHeaders['Authorization'] = `Bearer ${refreshed.access_token}`;
      res = await fetch(url, { ...options, headers: newHeaders });
    }
  }
  return res;
}


export async function register(email, password, fullName) {
  const res = await fetch(`${API_BASE}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password, full_name: fullName }),
  });
  return handleResponse(res);
}

export async function login(email, password) {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  return handleResponse(res);
}

export async function getProfile() {
  const res = await fetchWithRefresh(`${API_BASE}/auth/me`, { headers: getHeaders() });
  return handleResponse(res);
}

export async function refreshToken() {
  const rt = localStorage.getItem('refresh_token');
  if (!rt) throw new Error('No refresh token');
  const res = await fetch(`${API_BASE}/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: rt }),
  });
  const data = await handleResponse(res);
  localStorage.setItem('token', data.access_token);
  if (data.refresh_token) localStorage.setItem('refresh_token', data.refresh_token);
  return data;
}

export async function logout() {
  const rt = localStorage.getItem('refresh_token');
  if (rt) {
    await fetch(`${API_BASE}/auth/logout`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: rt }),
    }).catch(() => {});
  }
  localStorage.removeItem('token');
  localStorage.removeItem('refresh_token');
}


export async function getGoogleAuthUrl() {
  const res = await fetch(`${API_BASE}/auth/google`);
  return handleResponse(res);
}

export async function exchangeGoogleCode(code, state) {
  const res = await fetch(`${API_BASE}/auth/google/callback`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ code, state }),
  });
  return handleResponse(res);
}

export async function getGithubAuthUrl() {
  const res = await fetch(`${API_BASE}/auth/github`);
  return handleResponse(res);
}

export async function exchangeGithubCode(code, state) {
  const res = await fetch(`${API_BASE}/auth/github/callback`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ code, state }),
  });
  return handleResponse(res);
}


export async function uploadProject(file, name) {
  const token = localStorage.getItem('token');
  const formData = new FormData();
  formData.append('file', file);
  formData.append('name', name);

  const res = await fetchWithRefresh(`${API_BASE}/projects/`, {
    method: 'POST',
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body: formData,
  });
  return handleResponse(res);
}

export async function listProjects() {
  const res = await fetchWithRefresh(`${API_BASE}/projects/`, { headers: getHeaders() });
  return handleResponse(res);
}

export async function getProject(id) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${id}`, { headers: getHeaders() });
  return handleResponse(res);
}


export async function triggerAnalysis(projectId, forceReanalyze = false) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/analyze`, {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify({ force_reanalyze: forceReanalyze }),
  });
  return handleResponse(res);
}

export async function getAnalysisReport(projectId) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/analysis`, {
    headers: getHeaders(),
  });
  return handleResponse(res);
}

export async function getFileAnalyses(projectId) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/analysis/files`, {
    headers: getHeaders(),
  });
  return handleResponse(res);
}

export async function getDependencyGraph(projectId) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/analysis/dependency-graph`, {
    headers: getHeaders(),
  });
  return handleResponse(res);
}

export async function explainEntity(projectId, filePath, entityType, entityName) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/analysis/explain-entity`, {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify({
      file_path: filePath,
      entity_type: entityType,
      entity_name: entityName,
    }),
  });
  return handleResponse(res);
}


export async function triggerMigration(projectId, strategy) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/migrate`, {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify({ strategy }),
  });
  return handleResponse(res);
}

export async function getMigrationReport(projectId) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/migration`, {
    headers: getHeaders(),
  });
  return handleResponse(res);
}


export async function generatePdfReport(projectId, reportType) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/generate-pdf-report`, {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify({ report_type: reportType }),
  });
  return handleResponse(res);
}

export async function getFileContent(projectId, filePath) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/analysis/file-content?file_path=${encodeURIComponent(filePath)}`, {
    headers: getHeaders(),
  });
  return handleResponse(res);
}


export async function triggerCodeMigration(projectId, targetLanguage, sourceLanguage = null) {
  const body = { target_language: targetLanguage };
  if (sourceLanguage) body.source_language = sourceLanguage;
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/code-migrate`, {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify(body),
  });
  return handleResponse(res);
}

export async function getCodeMigrationReport(projectId) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/code-migration`, {
    headers: getHeaders(),
  });
  return handleResponse(res);
}

export async function getCodeMigrationStatus(projectId) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/code-migration/status`, {
    headers: getHeaders(),
  });
  return handleResponse(res);
}

export async function getCodeMigrationFiles(projectId) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/code-migration/files`, {
    headers: getHeaders(),
  });
  return handleResponse(res);
}

export async function downloadCodeMigration(projectId) {
  const res = await fetchWithRefresh(`${API_BASE}/projects/${projectId}/code-migration/download`, {
    headers: getHeaders(),
  });
  if (!res.ok) throw new Error(`Download failed: ${res.status} ${res.statusText}`);
  return res.blob();
}
