import NotificationsBell from "./components/NotificationsBell.jsx";
import React, { useEffect, useState } from "react";
import { api } from "./api";
import Login from "./pages/Login.jsx";
import AdminDashboard from "./pages/AdminDashboard.jsx";
import TopBar from "./components/TopBar.jsx";

const IS_SUPER_ADMIN_PORTAL = import.meta.env.VITE_PORTAL === "superadmin";
const SUPER_ADMIN_URL = import.meta.env.VITE_SUPER_ADMIN_URL || "http://localhost:5175";

export default function App() {
  const [user, setUser] = useState(() => {
    const savedUser = api.currentUser();
    const allowedRole = IS_SUPER_ADMIN_PORTAL
      ? savedUser?.role === "super_admin"
      : ["organization_admin", "fleet_manager", "super_admin"].includes(savedUser?.role);

    if (savedUser && !allowedRole) {
      api.logout();
      return null;
    }
    return savedUser;
  });
  const legacySuperAdminPath = !IS_SUPER_ADMIN_PORTAL && window.location.pathname.replace(/\/+$/, "") === "/superadmin";

  useEffect(() => {
    document.title = IS_SUPER_ADMIN_PORTAL || user?.role === "super_admin"
      ? "GoVan Super Admin"
      : "GoVan Organization Admin";
  }, [user?.role]);

  useEffect(() => {
    if (legacySuperAdminPath) {
      window.location.replace(`${SUPER_ADMIN_URL}/?${new URLSearchParams(window.location.search)}`);
    }
  }, [legacySuperAdminPath]);

  if (legacySuperAdminPath) return null;

  function handleLogout() {
    api.logout();
    setUser(null);
  }

  if (!user) {
    return <Login onLoggedIn={setUser} portal={IS_SUPER_ADMIN_PORTAL ? "superadmin" : "organization"} />;
  }

  return (
    <div className="app-shell">
      <TopBar user={user} onLogout={handleLogout} />
      <aside className="notification-anchor" aria-label="Notifications"><NotificationsBell /></aside>
      <AdminDashboard user={user} />
    </div>
  );
}
