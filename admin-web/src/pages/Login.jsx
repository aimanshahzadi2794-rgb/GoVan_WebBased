import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Login({ onLoggedIn }) {
  const [mode, setMode] = useState("login");
  const [needsFirstAdmin, setNeedsFirstAdmin] = useState(false);
  const [bootstrapEnabled, setBootstrapEnabled] = useState(false);
  const [checkingBootstrap, setCheckingBootstrap] = useState(true);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [bootstrapToken, setBootstrapToken] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const passengerAppUrl = new URL(
    import.meta.env.VITE_PASSENGER_APP_URL ||
      `${window.location.protocol}//${window.location.hostname}:5174/`,
    window.location.href,
  );
  passengerAppUrl.searchParams.set("mode", "register");

  useEffect(() => {
    let cancelled = false;
    api.getBootstrapStatus()
      .then((status) => {
        if (!cancelled) {
          setNeedsFirstAdmin(status.needs_first_admin);
          setBootstrapEnabled(status.admin_bootstrap_enabled);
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

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "register") {
        await api.bootstrapAdmin({ name, email, password }, bootstrapToken);
        setMode("login");
        setNeedsFirstAdmin(false);
        setBootstrapEnabled(false);
        setBootstrapToken("");
      }
      const user = await api.login(email, password);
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
          <span>TRAVELEASE FLEET MANAGEMENT</span>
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
          <img src="/logo.svg" alt="TravelEase" />
          <div className="wordmark">Travel<span>Ease</span></div>
          <span className="admin-portal-label">ADMIN PORTAL</span>
        </div>
        <p className="sub">
          {mode === "login"
            ? "Welcome back. Sign in to manage your fleet."
            : "Create the first super administrator account to get started."}
        </p>
        {needsFirstAdmin && bootstrapEnabled && (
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
              Create initial admin
            </button>
          </div>
        )}
        <form onSubmit={submit}>
          {mode === "register" && needsFirstAdmin && bootstrapEnabled && (
            <div className="field">
              <label>Full name</label>
              <input value={name} onChange={(e) => setName(e.target.value)} required />
            </div>
          )}
          {mode === "register" && needsFirstAdmin && bootstrapEnabled && (
            <div className="field">
              <label>Deployment bootstrap code</label>
              <input
                type="password"
                autoComplete="off"
                value={bootstrapToken}
                onChange={(e) => setBootstrapToken(e.target.value)}
                required
              />
            </div>
          )}
          <div className="field">
            <label>Email</label>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <div className="field">
            <label>Password</label>
            <input
              type="password"
              autoComplete={mode === "register" ? "new-password" : "current-password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>
          {error && <div className="error-text" role="alert">{error}</div>}
          <button type="submit" disabled={busy} style={{ width: "100%" }}>
            {busy ? "Please wait..." : mode === "login" ? "Log in" : "Create admin account"}
          </button>
        </form>
        {checkingBootstrap ? (
          <p className="hint-text" role="status">Checking administrator setup...</p>
        ) : needsFirstAdmin && bootstrapEnabled ? (
          <p className="hint-text">Use the one-time bootstrap code supplied by the server operator to create the initial super administrator.</p>
        ) : needsFirstAdmin ? (
          <p className="hint-text">Initial administrator setup is disabled. The operator must configure GOVAN_ADMIN_BOOTSTRAP_TOKEN.</p>
        ) : (
          <p className="hint-text">Admin accounts are created by an existing administrator.</p>
        )}
        <p className="auth-switch">
          Don&apos;t have an account? <a href={passengerAppUrl.toString()}>Sign up</a>
        </p>
      </div>
    </div>
  );
}
