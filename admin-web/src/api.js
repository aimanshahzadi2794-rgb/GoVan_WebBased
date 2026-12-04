const configuredBaseUrl = import.meta.env.VITE_API_URL?.trim();
const BASE_URL = configuredBaseUrl || (import.meta.env.DEV
  ? `${window.location.protocol}//${window.location.hostname}:8000`
  : window.location.origin);
if (import.meta.env.PROD && new URL(BASE_URL, window.location.href).protocol !== "https:") {
  throw new Error("Configure the production API URL to use HTTPS.");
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

function authHeaders() {
  const token = localStorage.getItem("govan_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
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
    throw new Error(formatDetail(detail, res.statusText));
  }
  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  async login(email, password) {
    const form = new URLSearchParams();
    form.set("username", email);
    form.set("password", password);
    const res = await fetch(`${BASE_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form,
    });
    const data = await handle(res);
    localStorage.setItem("govan_token", data.access_token);
    localStorage.setItem("govan_user", JSON.stringify(data.user));
    return data.user;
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
    const res = await fetch(`${BASE_URL}${path}`, { headers: { ...authHeaders() } });
    return handle(res);
  },

  async getBootstrapStatus() {
    return this.get("/auth/bootstrap-status");
  },

  async bootstrapAdmin(payload, token) {
    const res = await fetch(`${BASE_URL}/auth/bootstrap-admin`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-GoVan-Bootstrap-Token": token,
      },
      body: JSON.stringify(payload),
    });
    return handle(res);
  },

  async getOrganizationSignupOptions() {
    return this.get("/auth/organization-options");
  },

  async createOrganizationAdminAccount(payload) {
    return this.post("/auth/organization-admin-signup", payload);
  },

  async getDriverReviews(status = "pending_review") {
    return this.get(`/admin/driver-reviews?status=${encodeURIComponent(status)}`);
  },

  async reviewDriver(userId, decision, reason = "", evidenceChecked = false) {
    return this.post(`/admin/driver-reviews/${userId}`, { decision, reason, identity_checked: evidenceChecked, license_checked: evidenceChecked, vehicle_checked: evidenceChecked });
  },

  async inviteDriver(organizationId, payload) {
    return this.post(`/organizations/${organizationId}/driver-invitations`, payload);
  },

  async getOrganizationDriverMemberships(organizationId) {
    return this.get(`/organizations/${organizationId}/driver-memberships`);
  },

  async revokeDriverMembership(organizationId, membershipId) {
    return this.post(`/organizations/${organizationId}/driver-memberships/${membershipId}/revoke`);
  },

  async getProviderServiceListings() {
    return this.get("/marketplace/service-listings/mine");
  },

  async getProviderVehicles() {
    return this.get("/marketplace/vehicles");
  },

  async createProviderServiceListing(payload) {
    return this.post("/marketplace/service-listings", payload);
  },

  async setProviderListingStatus(listingId, status) {
    return this.patch(`/marketplace/service-listings/${listingId}/status`, { status });
  },

  async getUsers() {
    return this.get("/users/");
  },

  async getOrganizationAdminRequests() {
    return this.get("/users/organization-admin-requests");
  },

  async getMemberRegistrationRequests() {
    return this.get("/users/member-registration-requests");
  },

  async approveMemberRegistrationRequest(requestId) {
    return this.post(`/users/member-registration-requests/${requestId}/approve`);
  },

  async rejectMemberRegistrationRequest(requestId) {
    return this.post(`/users/member-registration-requests/${requestId}/reject`);
  },

  async approveOrganizationAdminRequest(userId) {
    return this.post(`/users/${userId}/approve-organization-admin`);
  },

  async rejectOrganizationAdminRequest(userId) {
    return this.del(`/users/${userId}/organization-admin-request`);
  },

  async createUser(payload) {
    return this.post("/users/", payload);
  },

  async updateUser(userId, payload) {
    return this.patch(`/users/${userId}`, payload);
  },

  async getPassengerGuardians(passengerId) {
    return this.get(`/users/${passengerId}/guardians`);
  },

  async linkGuardian(passengerId, payload) {
    return this.post(`/users/${passengerId}/guardians`, payload);
  },

  async unlinkGuardian(passengerId, guardianId) {
    return this.del(`/users/${passengerId}/guardians/${guardianId}`);
  },

  async getOrganizations() {
    return this.get("/organizations/");
  },

  async getOrganizationApplications() {
    return this.get("/organization-applications/");
  },

  async approveOrganizationApplication(applicationId) {
    return this.post(`/organization-applications/${applicationId}/approve`);
  },

  async rejectOrganizationApplication(applicationId, rejection_reason) {
    return this.post(`/organization-applications/${applicationId}/reject`, { rejection_reason });
  },

  async createOrganization(payload) {
    return this.post("/organizations/", payload);
  },

  async updateOrganization(organizationId, payload) {
    return this.patch(`/organizations/${organizationId}`, payload);
  },

  async deleteOrganization(organizationId) {
    return this.del(`/organizations/${organizationId}`);
  },

  async getTripPath(tripId) {
    return this.get(`/trips/${tripId}/path`);
  },

  async getTripStops(tripId) {
    return this.get(`/trips/${tripId}/stops`);
  },

  async getReportSummary(filters) {
    const query = new URLSearchParams();
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== "" && value !== null && value !== undefined) {
        query.set(key, value);
      }
    });
    return this.get(`/reports/summary?${query.toString()}`);
  },

  async post(path, body) {
    const res = await fetch(`${BASE_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify(body || {}),
    });
    return handle(res);
  },

  async patch(path, body) {
    const res = await fetch(`${BASE_URL}${path}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify(body || {}),
    });
    return handle(res);
  },

  async del(path) {
    const res = await fetch(`${BASE_URL}${path}`, { method: "DELETE", headers: { ...authHeaders() } });
    return handle(res);
  },
};
