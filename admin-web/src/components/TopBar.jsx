import React from "react";

export default function TopBar({ user, onLogout }) {
  const websiteUrl = import.meta.env.VITE_GOVAN_WEBSITE_URL ||
    (import.meta.env.DEV
      ? `${window.location.protocol}//${window.location.hostname}:5500/INDEX.HTML`
      : `${window.location.origin}/INDEX.HTML`);

  return (
    <div className="topbar">
      <div className="brand">
        <img src="/logo.svg" alt="TravelEase" />
        TravelEase
      </div>
      <div className="user-chip">
        <span>{user.name}</span>
        <span className="badge">{user.role}</span>
        <a className="website-link" href={websiteUrl}>
          GoVan website
        </a>
        <button className="secondary" onClick={onLogout}>
          Log out
        </button>
      </div>
    </div>
  );
}
