import React, { useState } from "react";
import { api } from "../api";

const weekdays = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const fields = [
  ["title", "Title", "text"], ["pickup_area", "Pickup area", "text"],
  ["destination_area", "Destination", "text"], ["distance_km", "One-way km", "number"],
  ["available_seats", "Seats", "number"], ["departure_time", "Departure", "time"],
  ["return_time", "Return", "time"], ["monthly_fare", "Monthly fare (PKR)", "number"],
];

export default function ListingEditor({ listing, vehicles, onSave }) {
  const [form, setForm] = useState(listing);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const set = (key, value) => setForm((previous) => ({ ...previous, [key]: value }));
  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.patch(`/marketplace/service-listings/${listing.id}`, {
        ...Object.fromEntries(fields.map(([key, , type]) => [
          key, type === "number" ? Number(form[key]) : form[key] || null,
        ])),
        vehicle_id: Number(form.vehicle_id), service_days: form.service_days,
      });
      await onSave();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  return <details><summary>Edit listing</summary>
    <form onSubmit={submit}>
      {fields.map(([key, label, type]) => <label key={key}>{label}
        <input type={type} value={form[key] ?? ""} required={key !== "return_time"}
          step={key === "available_seats" ? "1" : "any"} onChange={(event) => set(key, event.target.value)} />
      </label>)}
      <label>Vehicle<select value={form.vehicle_id} onChange={(event) => set("vehicle_id", event.target.value)} required>
        {vehicles.map((vehicle) => <option key={vehicle.id} value={vehicle.id}>{vehicle.model} · {vehicle.plate_number}</option>)}
      </select></label>
      <fieldset><legend>Service days</legend>{weekdays.map((day) => <label key={day}>
        <input type="checkbox" checked={form.service_days.includes(day)} onChange={(event) =>
          set("service_days", event.target.checked ? weekdays.filter((item) => item === day || form.service_days.includes(item))
            : form.service_days.filter((item) => item !== day))} />{day}
      </label>)}</fieldset>
      {error && <p role="alert">{error}</p>}
      <button disabled={busy || !form.service_days.length}>Save listing</button>
    </form>
  </details>;
}
