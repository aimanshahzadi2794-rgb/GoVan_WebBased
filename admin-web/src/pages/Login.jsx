import React, { useEffect, useState } from "react";
import { api } from "../api";

const ORGANIZATION_ADMIN_URL = import.meta.env.VITE_ORGANIZATION_ADMIN_URL || "http://localhost:5173";
const GOVAN_WEBSITE_URL = import.meta.env.VITE_GOVAN_WEBSITE_URL || (import.meta.env.DEV
  ? `${window.location.protocol}//${window.location.hostname}:5500/INDEX.HTML`
  : `${window.location.origin}/INDEX.HTML`);

export default function Login({ onLoggedIn, portal = "organization" }) {
  const isSuperAdminPortal = portal === "superadmin";
  const [mode, setMode] = useState(() => (
    !isSuperAdminPortal && new URLSearchParams(window.location.search).get("signup") === "organization-admin"
      ? "organization-signup"
      : "login"
  ));
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [organizations, setOrganizations] = useState([]);
  const [organizationId, setOrganizationId] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (mode !== "organization-signup") return undefined;
    let cancelled = false;
    api.getOrganizationSignupOptions()
      .then((options) => {
        if (!cancelled) setOrganizations(options);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [mode]);

  function openOrganizationSignup(event) {
    event?.preventDefault();
    setError("");
    setNotice("");
    setMode("organization-signup");
  }

  function returnToLogin(event) {
    event?.preventDefault();
    setError("");
    setMode("login");
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    setBusy(true);
    try {
      if (mode === "organization-signup") {
        await api.createOrganizationAdminAccount({
          name,
          email,
          password,
          organization_id: Number(organizationId),
        });
        const user = await api.login(email, password);
        if (!["organization_admin", "fleet_manager"].includes(user.role)) {
          api.logout();
          throw new Error("This portal is for organization administrator accounts.");
        }
        onLoggedIn(user);
        return;
      }
      const user = await api.login(email, password);
      if (isSuperAdminPortal && user.role !== "super_admin") {
        api.logout();
        throw new Error("This portal is for Super Admin accounts. Use the Organization Admin Portal to sign in.");
      }
      if (!isSuperAdminPortal && !["organization_admin", "fleet_manager", "super_admin"].includes(user.role)) {
        api.logout();
        throw new Error("This account does not have access to an administrator portal.");
      }
      onLoggedIn(user);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="centered-screen admin-auth-screen">
      <div className="admin-auth-scene" aria-hidden="true">
        <svg viewBox="0 0 700 500" preserveAspectRatio="xMidYMax slice">
          <path className="admin-auth-route" d="M 40 460 C 160 340, 220 420, 320 300 C 430 170, 540 240, 640 110" />
          <circle className="admin-auth-pin start" cx="40" cy="460" r="7" />
          <circle className="admin-auth-pin end" cx="640" cy="110" r="7" />
          <g className="admin-auth-van">
            <circle r="6" fill="#fff" />
          </g>
        </svg>
        <div className="admin-auth-copy">
          <span>GOVAN FLEET MANAGEMENT</span>
          <h1>Every route,<br />under control.</h1>
          <p>Manage your fleet and keep every journey moving safely.</p>
        </div>
        <svg className="admin-auth-skyline" viewBox="0 0 700 120" preserveAspectRatio="none">
          <path
            fill="#ffffff"
            d="M0,120 L0,80 L30,80 L30,50 L55,50 L55,90 L80,90 L80,30 L110,30 L110,70 L140,70 L140,45 L170,45 L170,95 L200,95 L200,20 L235,20 L235,65 L265,65 L265,85 L300,85 L300,40 L330,40 L330,75 L365,75 L365,10 L400,10 L400,60 L430,60 L430,90 L460,90 L460,35 L495,35 L495,70 L525,70 L525,50 L560,50 L560,95 L595,95 L595,25 L630,25 L630,80 L660,80 L660,55 L700,55 L700,120 Z"
          />
        </svg>
      </div>
      <div className="login-card admin-login-card">
        <div className="login-logo">
          <img src="/logo.png" alt="GoVan" />
          <div className="wordmark">Go<span>Van</span></div>
          <span className="admin-portal-label">{isSuperAdminPortal ? "SUPER ADMIN PORTAL" : "ADMIN PORTAL"}</span>
        </div>
        <p className="sub">
          {mode === "login"
            ? isSuperAdminPortal
              ? "Super Admin sign-in for platform-wide organization management."
              : "Sign in to open the dashboard for your administrator account."
            : "Create an admin account with the contact email from your approved organization application."}
        </p>
        <form onSubmit={submit}>
          {mode === "organization-signup" && (
            <div className="field">
              <label>Full name</label>
              <input value={name} onChange={(event) => setName(event.target.value)} required />
            </div>
          )}
          {mode === "organization-signup" && (
            <div className="field">
              <label htmlFor="organization-signup-organization">Existing organization</label>
              <select
                id="organization-signup-organization"
                value={organizationId}
                onChange={(event) => setOrganizationId(event.target.value)}
                required
              >
                <option value="">Select your organization</option>
                {organizations.map((organization) => (
                  <option key={organization.id} value={organization.id}>
                    {organization.name} · {organization.type.replaceAll("_", " ")}
                  </option>
                ))}
              </select>
              {organizations.length === 0 && !error && (
                <small className="hint-text">No active organizations are available yet. Contact the GoVan Super Admin.</small>
              )}
            </div>
          )}
          <div className="field">
            <label>Email</label>
            <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
          </div>
          <div className="field">
            <label>Password</label>
            <input
              type="password"
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </div>
          {error && <div className="error-text" role="alert">{error}</div>}
          {notice && <div className="success-text" role="status">{notice}</div>}
          <button type="submit" disabled={busy} style={{ width: "100%" }}>
            {busy
              ? "Please wait..."
              : mode === "login"
                ? "Log in"
              : "Create organization admin account"}
          </button>
        </form>
        {mode === "organization-signup" && (
          <p className="hint-text">Only the contact email on an approved application can create an account. The account is ready to use immediately.</p>
        )}
        {mode === "organization-signup" ? (
          <p className="auth-switch">Already have access? <a href="/" onClick={returnToLogin}>Back to sign in</a></p>
        ) : isSuperAdminPortal ? (
          <>
            <p className="auth-switch">New Super Admin? <a href="/super-admin-signup.html">Sign up</a></p>
            <p className="auth-switch">Organization Admin? <a href={ORGANIZATION_ADMIN_URL}>Sign in here</a></p>
          </>
        ) : (
          <p className="auth-switch">Need organization admin access? <a href="?signup=organization-admin" onClick={openOrganizationSignup}>Sign up</a></p>
        )}
        <p className="auth-switch"><a href={GOVAN_WEBSITE_URL}>Back to GoVan website</a></p>
      </div>
    </div>
  );
}
