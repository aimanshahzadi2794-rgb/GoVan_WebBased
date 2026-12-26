import React, { useState } from "react";
import { api } from "../api";

export default function RouteSearch({ onChooseOrganization }) {
  const [pickup, setPickup] = useState("");
  const [dropoff, setDropoff] = useState("");
  const [results, setResults] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function search(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResults(null);
    try {
      const query = new URLSearchParams({ pickup: pickup.trim(), dropoff: dropoff.trim() });
      setResults(await api.get("/route-discovery?" + query));
    } catch (err) {
      setError(err.message || "Route search is unavailable.");
    } finally {
      setBusy(false);
    }
  }

  return <section className="entry-route-search" aria-label="Find organization routes">
    <h2>Find a route</h2>
    <p className="route-search-caption">Search pickup and drop-off locations before signing in or signing up.</p>
    <form onSubmit={search}>
      <label>Pickup location<input value={pickup} onChange={(e) => setPickup(e.target.value)} placeholder="Area or stop name" minLength={2} maxLength={160} required /></label>
      <label>Drop-off location<input value={dropoff} onChange={(e) => setDropoff(e.target.value)} placeholder="School, area or stop name" minLength={2} maxLength={160} required /></label>
      <small>Unrecognized places may be looked up with OpenStreetMap.</small>
      <button disabled={busy}>{busy ? "Searching…" : "Search routes"}</button>
    </form>
    {error && <p role="alert" className="error-text">{error}</p>}
    {results?.length === 0 && <p role="status">No matching organization routes found.</p>}
    {results?.map((route) => <article className="entry-route-result" key={route.route_id}>
      <strong>{route.organization_name}</strong>
      <div>{route.route_name}</div>
      <small>{route.pickup_stop}{route.pickup_match === "nearby" && ` (${route.pickup_distance_km} km away)`} → {route.dropoff_stop}{route.dropoff_match === "nearby" && ` (${route.dropoff_distance_km} km away)`}</small>
      {route.pickup_time && <small>Pickup {route.pickup_time}</small>}
      {(route.valid_from || route.valid_to) && <small>Service dates: {route.valid_from || "Any start"} – {route.valid_to || "No end date"}</small>}
      {route.upcoming && <small>Upcoming route</small>}
      {route.schedule_conflict && <small role="status">No operating days within these dates. The organization needs to update the schedule.</small>}
      {onChooseOrganization && route.organization_id != null && <div className="route-signup-actions">
        {([["passenger", "Student"], ["guardian", "Guardian"], ["driver", "Driver"]]).map(([role, label]) =>
          <button key={role} type="button" className="secondary" onClick={() => onChooseOrganization(route.organization_id, role)}>{label} signup</button>
        )}
      </div>}
    </article>)}
  </section>;
}
