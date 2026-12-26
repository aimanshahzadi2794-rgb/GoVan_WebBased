import React, { useEffect, useRef, useState } from "react";
import { api } from "../api";
import RouteSearch from "../components/RouteSearch";

export default function Login({ onLoggedIn }) {
  const [resetToken, setResetToken] = useState(
    () => new URLSearchParams(window.location.search).get("reset_token") || "",
  );
  const [driverToken, setDriverToken] = useState(() => new URLSearchParams(window.location.search).get("driver_token") || "");
  const [mode, setMode] = useState(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.has("guardian_token")) return "guardian-complete";
    if (params.has("reset_token")) return "reset";
    if (params.has("driver_token")) return "driver-verify";
    const requestedMode = params.get("mode");
    return ["register", "driver-register"].includes(requestedMode) ? requestedMode : "login";
  });
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [confirmPassword, setConfirmPassword] = useState("");
  const [organizations, setOrganizations] = useState([]);
  const [organizationId, setOrganizationId] = useState("");
  const [memberRole, setMemberRole] = useState("passenger");
  const [organizationsLoading, setOrganizationsLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const formSection = useRef(null);

  useEffect(() => {
    const url = new URL(window.location.href);
    if (url.searchParams.has("mode")) {
      url.searchParams.delete("mode");
      window.history.replaceState({}, "", url);
    }
  }, []);

  useEffect(() => {
    if (mode !== "register") return undefined;
    let active = true;
    setOrganizationsLoading(true);
    setError("");
    api.organizationOptions()
      .then((items) => {
        if (!active) return;
        setOrganizations(items);
        setOrganizationId((current) => items.some((item) => String(item.id) === current) ? current : "");
      })
      .catch((err) => { if (active) setError(err.message); })
      .finally(() => { if (active) setOrganizationsLoading(false); });
    return () => { active = false; };
  }, [mode]);
  async function submit(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    if (mode === "reset" && password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      if (mode === "guardian" || mode === "guardian-complete") {
        const url = new URL(window.location.href);
        const result = mode === "guardian"
          ? await api.post("/guardian-onboarding/request", { email })
          : await api.post("/guardian-onboarding/complete", { name, password, token: url.searchParams.get("guardian_token") });
        url.searchParams.delete("guardian_token");
        window.history.replaceState({}, "", url);
        setPassword("");
        setNotice(result.message);
        setMode("login");
      } else if (mode === "driver-register") {
        const result = await api.registerIndependentDriver({ name, email, password, phone });
        setPassword("");
        setNotice(result.message);
        setMode("login");
      } else if (mode === "driver-verify") {
        await api.verifyDriverEmail(driverToken);
        setNotice("Email verified. You can now sign in and finish your driver profile.");
        setDriverToken("");
        const url = new URL(window.location.href);
        url.searchParams.delete("driver_token");
        window.history.replaceState({}, "", url);
        setMode("login");
      } else if (mode === "register") {
        await api.requestOrganizationMembership({
          name,
          email,
          password,
          role: memberRole,
          organization_id: Number(organizationId),
        });
        setPassword("");
        setConfirmPassword("");
        setNotice("Signup request submitted. You can sign in after the organization admin approves it.");
        setMode("login");
      } else if (mode === "forgot") {
        const result = await api.forgotPassword(email);
        setNotice(result.message);
        setMode("login");
      } else if (mode === "reset") {
        const result = await api.resetPassword(resetToken, password);
        api.logout();
        setNotice(result.message);
        setPassword("");
        setConfirmPassword("");
        setResetToken("");
        const url = new URL(window.location.href);
        url.searchParams.delete("reset_token");
        window.history.replaceState({}, "", url);
        setMode("login");
      } else {
        const user = await api.login(email, password);
        onLoggedIn(user);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="centered-screen">
      <div className="route-scene" aria-hidden="true">
  <svg viewBox="0 0 700 500" preserveAspectRatio="xMidYMax slice">
    <path className="route-path" d="M 40 460 C 160 340, 220 420, 320 300 C 430 170, 540 240, 640 110" />
    <circle className="route-pin start" cx="40" cy="460" r="7" />
    <circle className="route-pin end" cx="640" cy="110" r="7" />
    <g className="route-van">
      <circle r="6" fill="#fff" />
    </g>
  </svg>

  <svg className="skyline" viewBox="0 0 700 120" preserveAspectRatio="none">
    <path
      fill="#ffffff"
      d="M0,120 L0,80 L30,80 L30,50 L55,50 L55,90 L80,90 L80,30 L110,30 L110,70 L140,70 L140,45 L170,45 L170,95 L200,95 L200,20 L235,20 L235,65 L265,65 L265,85 L300,85 L300,40 L330,40 L330,75 L365,75 L365,10 L400,10 L400,60 L430,60 L430,90 L460,90 L460,35 L495,35 L495,70 L525,70 L525,50 L560,50 L560,95 L595,95 L595,25 L630,25 L630,80 L660,80 L660,55 L700,55 L700,120 Z"
    />
  </svg>
</div>

      <div className="login-card">
        <div className="login-logo">
          <img src="/logo.png" alt="GoVan" />
          <div className="wordmark">
            Go<span>Van</span>
          </div>
        </div>
        <RouteSearch onChooseOrganization={(id, role) => {
          setOrganizationId(String(id));
          setMemberRole(role);
          setError("");
          setNotice("");
          setMode("register");
          requestAnimationFrame(() => formSection.current?.scrollIntoView({ behavior: "smooth", block: "start" }));
        }} />
        <div ref={formSection} className="entry-form-heading">
          <h1>{mode === "login" ? "Welcome back" : mode === "choose" ? "Create an account" : mode === "register" ? (memberRole === "guardian" ? "Guardian signup" : memberRole === "driver" ? "Driver signup" : "Student signup") : mode === "guardian" || mode === "guardian-complete" ? "Parent / Guardian" : mode === "driver-register" ? "Driver signup" : "Account access"}</h1>
        </div>
        <p className="sub">
          {mode === "guardian" && "Create an independent guardian account"}
          {mode === "guardian-complete" && "Finish guardian registration"}
          {mode === "choose" && "Choose your account type"}
          {mode === "login" && "Sign in to your dashboard"}
          {mode === "register" && "Request access to an organization"}
          {mode === "driver-register" && "Register as an independent driver"}
          {mode === "driver-verify" && "Verify your email to continue driver onboarding"}
          {mode === "forgot" && "We will generate a password reset link if your account exists"}
          {mode === "reset" && "Choose a new password for your account"}
        </p>

        {mode === "choose" ? <div className="auth-switch">
          <button onClick={() => { setMemberRole("guardian"); setOrganizationId(""); setMode("register"); }}>Parent / Guardian</button>
          <button onClick={() => { setMemberRole("passenger"); setOrganizationId(""); setMode("register"); }}>Student</button>
          <button onClick={() => { setMemberRole("driver"); setOrganizationId(""); setMode("register"); }}>Driver</button>
          <button onClick={() => setMode("guardian")}>Independent guardian</button>
          <button onClick={() => setMode("driver-register")}>Independent driver</button>

          <button onClick={() => setMode("login")}>Back to sign in</button>
        </div> : <form onSubmit={submit}>
          {(mode === "guardian-complete" || mode === "register" || mode === "driver-register") && (
            <div className="field">
              <label>Full name</label>
              <input value={name} onChange={(e) => setName(e.target.value)} required />
            </div>
          )}
          {mode !== "guardian-complete" && mode !== "reset" && mode !== "driver-verify" && (
            <div className="field">
              <label>Email</label>
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </div>
          )}
          {(mode === "guardian-complete" || mode === "login" || mode === "register" || mode === "driver-register" || mode === "reset") && (
            <div className="field">
              <label>{mode === "reset" ? "New password" : "Password"}</label>
              <input
                type={showPassword ? "text" : "password"}
                minLength={mode === "reset" ? 8 : ["driver-register", "guardian-complete"].includes(mode) ? 10 : undefined}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <button type="button" aria-pressed={showPassword} onClick={() => setShowPassword(!showPassword)}>{showPassword ? "Hide password" : "Show password"}</button>
            </div>
          )}
          {mode === "reset" && (
            <div className="field">
              <label>Confirm new password</label>
              <input
                type="password"
                minLength={8}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                required
              />
            </div>
          )}
          {mode === "driver-register" && <div className="field"><label>Phone</label><input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} required minLength={7} /></div>}


          {mode === "register" && (
            <div className="field">
              <label>Organization</label>
              <select
                value={organizationId}
                onChange={(e) => setOrganizationId(e.target.value)}
                required
                disabled={organizationsLoading || organizations.length === 0}
              >
                <option value="" disabled>
                  {organizationsLoading ? "Loading organizations..." : "Select your organization"}
                </option>
                {organizations.map((organization) => (
                  <option key={organization.id} value={organization.id}>
                    {organization.name}
                  </option>
                ))}
              </select>
              {!organizationsLoading && organizations.length === 0 && (
                <small>No organizations are accepting member requests right now.</small>
              )}
            </div>
          )}
          {error && <div className="error-text">{error}</div>}
          {notice && <div className="hint-text" role="status">{notice}</div>}
          {mode === "login" && error.includes("Verify your email") && <button type="button" className="secondary" style={{ width: "100%", marginTop: 8 }} onClick={async () => { try { const result = await api.post("/driver-onboarding/verification-resend", { email }); setNotice(result.message); setError(""); } catch (err) { setError(err.message); } }}>Resend verification instructions</button>}

          <button type="submit" disabled={busy || (mode === "register" && (organizationsLoading || !organizationId))} style={{ width: "100%" }}>
            {busy
              ? "Please wait..."
              : mode === "guardian" ? "Send verification email"
              : mode === "guardian-complete" ? "Create guardian account"
              : mode === "login"
                ? "Log in"
                : mode === "register"
                  ? "Request organization access"
                  : mode === "driver-register"
                    ? "Submit driver registration"
                    : mode === "driver-verify"
                      ? "Verify email"
                      : mode === "forgot"
                    ? "Request reset link"
                    : "Reset password"}
          </button>
        </form>}

        {mode === "login" && (
          <>
            <button type="button" className="secondary" style={{ width: "100%", marginTop: 10 }} onClick={() => { setError(""); setNotice(""); setMode("forgot"); }}>Forgot password?</button>
          </>
        )}
        {(mode === "guardian" || mode === "guardian-complete" || mode === "forgot" || mode === "reset" || mode === "driver-register" || mode === "driver-verify") && (
          <button
            type="button"
            className="secondary"
            style={{ width: "100%", marginTop: 10 }}
            onClick={() => { setError(""); setNotice(""); setMode("login"); }}
          >
            Back to log in
          </button>
        )}
        {mode === "login" && (
          <p className="auth-switch">
            Don&apos;t have an account?{" "}
            <button type="button" onClick={() => { setError(""); setNotice(""); setMode("choose"); }}>
              Sign up
            </button>
          </p>
        )}
        {mode === "register" && (
          <p className="auth-switch">
            Already have an account?{" "}
            <button type="button" onClick={() => { setError(""); setNotice(""); setMode("login"); }}>
              Sign in
            </button>
          </p>
        )}
        <p className="hint-text">Fleet admin? Use the GoVan Admin Portal on desktop instead.</p>
      </div>
    </div>
  );
}
