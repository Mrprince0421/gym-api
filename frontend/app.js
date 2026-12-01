const API = "/api";

function saveAuth(data) {
  localStorage.setItem("token", data.access_token);
  localStorage.setItem("role", data.role);
  localStorage.setItem("name", data.name);
}

function logout() {
  localStorage.clear();
  window.location.href = "/index.html";
}

function checkAccess(expectedRole) {
  const token = localStorage.getItem("token");
  const role = localStorage.getItem("role");
  if (!token || role !== expectedRole) {
    logout();
  }
  const userLabel = document.getElementById("userName");
  if (userLabel) userLabel.textContent = localStorage.getItem("name");
}

async function apiFetch(endpoint, options = {}) {
  const token = localStorage.getItem("token");
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API}${endpoint}`, { ...options, headers });
  const servedBy = res.headers.get("X-Served-By");
  if (servedBy) console.log(`Respondido por: ${servedBy}`);

  const json = await res.json();
  if (!res.ok) throw new Error(json.message || "Erro na requisição");
  return json;
}