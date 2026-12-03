import React, { useEffect, useState } from "react";
import { api } from "../api";

const SUPER_ADMIN_URL = import.meta.env.VITE_SUPER_ADMIN_URL || "http://localhost:5175";
const ORGANIZATION_ADMIN_URL = import.meta.env.VITE_ORGANIZATION_ADMIN_URL || "http://localhost:5173";

export default function Login({ onLoggedIn, portal = "organization" }) {
  const isSuperAdminPortal = portal === "superadmin";
  const [mode, setMode] = useState(() => (
    !isSuperAdminPortal && new URLSearchParams(window.location.search).get("signup") === "organization-admin"
      ? "organization-signup"
      : "login"
  ));
  const [needsFirstAdmin, setNeedsFirstAdmin] = useState(false);
  const [bootstrapEnabled, setBootstrapEnabled] = useState(false);
  const [legacyAdminPresent, setLegacyAdminPresent] = useState(false);
  const [checkingBootstrap, setCheckingBootstrap] = useState(true);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [bootstrapToken, setBootstrapToken] = useState("");
  const [organizations, setOrganizations] = useState([]);
  const [organizationId, setOrganizationId] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    api.getBootstrapStatus()
      .then((status) => {
        if (!cancelled) {
          setNeedsFirstAdmin(status.needs_first_admin);
          setBootstrapEnabled(status.admin_bootstrap_enabled);
          setLegacyAdminPresent(Boolean(status.legacy_admin_present));
          setCheckingBootstrap(false);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message);
          setCheckingBootstrap(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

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
      if (mode === "register") {
        if (!isSuperAdminPortal || !needsFirstAdmin || !bootstrapEnabled) {
          throw new Error("Initial Super Admin setup is not available. Contact the server operator.");
        }
        await api.bootstrapAdmin({ name, email, password }, bootstrapToken);
        setMode("login");
        setNeedsFirstAdmin(false);
        setBootstrapEnabled(false);
        setBootstrapToken("");
      }
      const user = await api.login(email, password);
      if (isSuperAdminPortal && user.role !== "super_admin") {
        api.logout();
        throw new Error("This portal is for Super Admin accounts. Use the Organization Admin Portal to sign in.");
      }
      if (!isSuperAdminPortal && !["organization_admin", "fleet_manager"].includes(user.role)) {
        api.logout();
        throw new Error("This portal is for organization administrators. Use the Super Admin portal for platform management.");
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
          <img src="/logo.svg" alt="GoVan" />
          <div className="wordmark">Go<span>Van</span></div>
          <span className="admin-portal-label">{isSuperAdminPortal ? "SUPER ADMIN PORTAL" : "ORGANIZATION PORTAL"}</span>
        </div>
        <p className="sub">
          {mode === "login"
            ? isSuperAdminPortal
              ? "Super Admin sign-in for platform-wide organization management."
              : "Sign in to manage your organization's fleet."
            : mode === "register"
              ? "Create the first super administrator account to get started."
              : "Create an admin account with the contact email from your approved organization application."}
        </p>
        {isSuperAdminPortal && needsFirstAdmin && bootstrapEnabled && mode !== "organization-signup" && (
          <div className="tabs auth-tabs">
            <button
              type="button"
              className={`tab ${mode === "login" ? "active" : ""}`}
              onClick={() => { setError(""); setMode("login"); setBootstrapToken(""); }}
            >
              Log in
            </button>
            <button
              type="button"
              className={`tab ${mode === "register" ? "active" : ""}`}
              onClick={() => { setError(""); setMode("register"); }}
            >
              Create initial Super Admin
            </button>
          </div>
        )}
        <form onSubmit={submit}>
          {((mode === "register" && needsFirstAdmin && bootstrapEnabled) || mode === "organization-signup") && (
            <div className="field">
              <label>Full name</label>
              <input value={name} onChange={(event) => setName(event.target.value)} required />
            </div>
          )}
          {mode === "register" && needsFirstAdmin && bootstrapEnabled && (
            <div className="field">
              <label>Deployment bootstrap code</label>
              <input
                type="password"
                autoComplete="off"
                value={bootstrapToken}
                onChange={(event) => setBootstrapToken(event.target.value)}
                required
              />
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
                : mode === "register"
                  ? "Create initial Super Admin"
                  : "Create organization admin account"}
          </button>
        </form>
        {checkingBootstrap ? (
          <p className="hint-text" role="status">Checking administrator setup...</p>
        ) : mode === "organization-signup" ? (
          <p className="hint-text">Only the contact email on an approved application can create an account. The account is ready to use immediately.</p>
        ) : isSuperAdminPortal && needsFirstAdmin && legacyAdminPresent ? (
          <p className="hint-text">A legacy admin account has no portal privileges. Use the out-of-band bootstrap code to create a separate Super Admin; the legacy account will remain unchanged.</p>
        ) : isSuperAdminPortal && needsFirstAdmin && bootstrapEnabled ? (
          <p className="hint-text">Use the one-time bootstrap code supplied by the server operator to create the initial Super Admin.</p>
        ) : isSuperAdminPortal && needsFirstAdmin ? (
          <p className="hint-text">Initial administrator setup is disabled. The operator must configure GOVAN_ADMIN_BOOTSTRAP_TOKEN.</p>
        ) : isSuperAdminPortal ? (
          <p className="hint-text">Use the Super Admin account to manage organizations and access requests.</p>
        ) : needsFirstAdmin ? (
          <p className="hint-text">First, set up the Super Admin Portal at <a href={SUPER_ADMIN_URL}>{SUPER_ADMIN_URL}</a>.</p>
        ) : (
          <p className="hint-text">Organization Admin accounts are created by the contact listed on an approved organization application.</p>
        )}
        {mode === "organization-signup" ? (
          <p className="auth-switch">Already have access? <a href="/" onClick={returnToLogin}>Back to sign in</a></p>
        ) : isSuperAdminPortal ? (
          <p className="auth-switch">Organization Admin? <a href={ORGANIZATION_ADMIN_URL}>Sign in here</a></p>
        ) : (
          <>
            <p className="auth-switch">Need organization admin access? <a href="?signup=organization-admin" onClick={openOrganizationSignup}>Sign up</a></p>
            <p className="auth-switch">Super Admin? <a href={`${SUPER_ADMIN_URL}/?tab=organizations`}>Open the separate Super Admin Portal</a></p>
          </>
        )}
      </div>
    </div>
  );
}
