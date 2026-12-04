import SupportReport from "./SupportReport.jsx";
import React, { useState } from "react";
import { api } from "../api";
import TransportArrangements from "./TransportArrangements.jsx";

export default function TransportDiscovery({ passengers }) {
  const [filters, setFilters] = useState({ pickup: "", destination: "", min_fare: "", max_fare: "", seats: "1" });
  const [rows, setRows] = useState(null);
  const [selected, select] = useState(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function search(event) {
    event?.preventDefault();
    setBusy(true);
    setError("");
    try {
      const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value !== ""));
      setRows(await api.get("/marketplace/discovery?" + query));
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function request(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      await api.post("/marketplace/arrangements", {
        listing_id: selected.id,
        passenger_id: Number(form.get("child")),
        pickup: form.get("pickup"),
        destination: form.get("destination"),
        start_date: form.get("start"),
      });
      select(null);
      setRefreshKey((value) => value + 1);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  return <>
    <section className="card">
      <h2>Find recurring transport</h2>
      <form onSubmit={search}>
        {[
          ["pickup", "Pickup", "text"], ["destination", "Destination", "text"],
          ["min_fare", "Minimum monthly fare (PKR)", "number"],
          ["max_fare", "Maximum monthly fare (PKR)", "number"], ["seats", "Minimum available seats", "number"],
        ].map(([key, label, type]) => <label key={key}>{label}
          <input type={type} min={key === "seats" ? 1 : 0} value={filters[key]}
            onChange={(event) => setFilters({ ...filters, [key]: event.target.value })} />
        </label>)}
        <label>Service day<select value={filters.service_day || ""} onChange={(event) => setFilters({ ...filters, service_day: event.target.value })}>
          <option value="">Any day</option>
          {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((day) => <option key={day}>{day}</option>)}
        </select></label>
        <button disabled={busy}>Search</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {rows?.length === 0 && <p>No verified service matches your search.</p>}
      {rows?.map((row) => <article className="card" key={row.id}>
        <h3>{row.title}</h3>
        <p>{row.provider_name} · {row.verification_status} · {row.vehicle_model} ({row.vehicle_type})</p>
        <p>{row.pickup} → {row.destination} · {row.distance_km} km</p>
        <p>{row.service_days.join(", ")} · {row.departure_time}{row.return_time && " / " + row.return_time}</p>
        <p>PKR {row.monthly_fare} per month · {row.available_seats} currently available · reserved only after acceptance</p>
        <button disabled={!passengers.length} onClick={() => select(row)}>Request transport</button>
        <SupportReport listingId={row.id} />
      </article>)}
      {selected && <form key={selected.id} onSubmit={request}>
        <h3>Request {selected.title}</h3>
        <label>Child<select name="child" required>{passengers.map((child) =>
          <option key={child.id} value={child.id}>{child.name}</option>)}</select></label>
        <label>Requested pickup<input name="pickup" defaultValue={selected.pickup} required /></label>
        <label>Requested destination<input name="destination" defaultValue={selected.destination} required /></label>
        <label>Service start<input name="start" type="date" required /></label>
        <button disabled={busy}>Send request</button>
        <button type="button" onClick={() => select(null)}>Close</button>
      </form>}
    </section>
    <TransportArrangements parent refreshKey={refreshKey} onChange={() => { if (rows) search(); }} />
  </>;
}
