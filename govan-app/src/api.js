const configuredBaseUrl = import.meta.env.VITE_API_URL?.trim();
const BASE_URL = configuredBaseUrl || (import.meta.env.DEV
  ? `${window.location.protocol}//${window.location.hostname}:8000`
  : window.location.origin);
if (import.meta.env.PROD && new URL(BASE_URL, window.location.href).protocol !== "https:") {
  throw new Error("Configure the production API URL to use HTTPS.");
}

function authHeaders() {
  const token = localStorage.getItem("govan_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request(url, options) {
  try {
    const response = await fetch(url, options);
    window.dispatchEvent(new CustomEvent("govan:connection", {
      detail: { online: true },
    }));
    return response;
  } catch (error) {
    window.dispatchEvent(new CustomEvent("govan:connection", {
      detail: { online: false },
    }));
    throw error;
  }
}

async function handle(res) {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = formatDetail(body.detail, detail);
    } catch (e) {
      // response had no JSON body; keep statusText
    }
    const error = new Error(formatDetail(detail, res.statusText));
    error.status = res.status;
    throw error;
  }
  if (res.status === 204) return null;
  return res.json();
}

function formatDetail(detail, fallback) {
  if (typeof detail === "string") return detail;
  if (!Array.isArray(detail)) return fallback;

  const messages = detail.map((issue) => {
    const field = Array.isArray(issue?.loc) ? issue.loc.at(-1) : null;
    const message = String(issue?.msg || "Invalid value.");
    if (field === "email" && /not a valid email address/i.test(message)) {
      return "Please enter a valid email address.";
    }
    if (field === "password" && issue?.type === "string_too_short") {
      return "Password must be at least 8 characters.";
    }
    const label = field ? `${String(field).replaceAll("_", " ")}: ` : "";
    return `${label}${message}`;
  });
  return messages.filter(Boolean).join(" ") || fallback;
}

export const api = {
  async login(email, password) {
    const form = new URLSearchParams();
    form.set("username", email);
    form.set("password", password);
    const res = await request(`${BASE_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form,
    });
    const data = await handle(res);
    localStorage.setItem("govan_token", data.access_token);
    localStorage.setItem("govan_user", JSON.stringify(data.user));
    return data.user;
  },

  async registerIndependentDriver(payload) {
    const res = await request(`${BASE_URL}/driver-onboarding/register`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
    });
    return handle(res);
  },

  async verifyDriverEmail(token) {
    return this.post("/driver-onboarding/verify-email", { token });
  },

  async organizationOptions() {
    const res = await request(`${BASE_URL}/auth/organization-options`, {});
    return handle(res);
  },

  async requestOrganizationMembership(payload) {
    const res = await request(`${BASE_URL}/auth/member-signup`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    return handle(res);
  },
  async forgotPassword(email) {
    const res = await request(`${BASE_URL}/auth/forgot-password`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    });
    return handle(res);
  },

  async resetPassword(token, password) {
    const res = await request(`${BASE_URL}/auth/reset-password`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token, password }),
    });
    return handle(res);
  },

  logout() {
    localStorage.removeItem("govan_token");
    localStorage.removeItem("govan_user");
  },

  currentUser() {
    const raw = localStorage.getItem("govan_user");
    return raw ? JSON.parse(raw) : null;
  },

  async get(path) {
    const res = await request(`${BASE_URL}${path}`, { headers: { ...authHeaders() } });
    return handle(res);
  },

  async getGuardianPassengers() {
    return this.get("/guardian/passengers");
  },

  async getActiveTripsForMe(passengerId) {
    const query = passengerId ? `?passenger_id=${encodeURIComponent(passengerId)}` : "";
    return this.get(`/trips/active-for-me${query}`);
  },

  async post(path, body) {
    const res = await request(`${BASE_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify(body || {}),
    });
    return handle(res);
  },

  async patch(path, body) {
    const res = await request(`${BASE_URL}${path}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify(body || {}),
    });
    return handle(res);
  },

  async del(path) {
    const res = await request(`${BASE_URL}${path}`, { method: "DELETE", headers: { ...authHeaders() } });
    return handle(res);
  },
};
