import React, { useEffect, useState } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import { api } from "./api";
import Login from "./pages/Login.jsx";
import DriverDashboard from "./pages/DriverDashboard.jsx";
import PassengerDashboard from "./pages/PassengerDashboard.jsx";
import GuardianDashboard from "./pages/GuardianDashboard.jsx";
import TopBar from "./components/TopBar.jsx";
import OfflineBanner from "./components/OfflineBanner.jsx";

export default function App() {
  const [user, setUser] = useState(() => (
    ["reset_token", "guardian_token", "driver_token"].some(key => new URLSearchParams(window.location.search).has(key))
      ? null
      : api.currentUser() && { ...api.currentUser(), name: "" }
  ));

  const sessionToken = localStorage.getItem("govan_token");
  const userId = user?.id;
  useEffect(() => {
    if (!sessionToken || userId == null) return;
    let active = true;
    api.get("/auth/me").then(profile => {
      if (active && localStorage.getItem("govan_token") === sessionToken) {
        localStorage.setItem("govan_user", JSON.stringify(profile));
        setUser(profile);
      }
    }).catch(error => {
      if (active && error.status === 401 && localStorage.getItem("govan_token") === sessionToken) {
        api.logout();
        setUser(null);
      }
    });
    return () => { active = false; };
  }, [sessionToken, userId]);

  function handleLogout() {
    api.logout();
    setUser(null);
  }

  if (!user) {
    return (
      <>
        <OfflineBanner />
        <Login onLoggedIn={setUser} />
      </>
    );
  }

  if (["admin", "super_admin", "organization_admin", "fleet_manager"].includes(user.role)) {
    return (
      <>
        <OfflineBanner />
        <div className="centered-screen">
          <div className="login-card" style={{ textAlign: "center" }}>
            <div className="login-logo">
              <img src="/logo.svg" alt="GoVan" />
              <div className="wordmark">Go<span>Van</span></div>
            </div>
            <p className="sub">
              This app serves drivers, passengers and guardians. Management accounts should use the GoVan Admin Portal.
            </p>
            <button className="secondary" onClick={handleLogout} style={{ width: "100%" }}>
              Log out
            </button>
          </div>
        </div>
      </>
    );
  }

  const dashboardByRole = {
    driver: <DriverDashboard user={user} />,
    passenger: <PassengerDashboard user={user} />,
    guardian: <GuardianDashboard user={user} />,
  };

  if (!dashboardByRole[user.role]) {
    return (
      <div className="centered-screen">
        <div className="login-card" style={{ textAlign: "center" }}>
          <p className="sub">This account role is not available in the Parent PWA.</p>
          <button className="secondary" onClick={handleLogout} style={{ width: "100%" }}>
            Log out
          </button>
        </div>
      </div>
    );
  }

  return (
    <>
      <OfflineBanner />
      <div className="app-shell">
        <TopBar user={user} onLogout={handleLogout} />
        <Routes>
          <Route path="/" element={dashboardByRole[user.role] || <Navigate to="/" />} />
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </div>
    </>
  );
}
