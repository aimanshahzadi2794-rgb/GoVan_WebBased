import React, { useState } from "react";
import { api } from "../api";

function localToday() {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

export default function RebookRoute({ booking, onSubmitted }) {
  const [route, setRoute] = useState(null);
  const [pickup, setPickup] = useState("");
  const [dropoff, setDropoff] = useState("");
  const [date, setDate] = useState(localToday);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [stopsChanged, setStopsChanged] = useState(false);

  async function open() {
    setBusy(true);
    setError("");
    try {
      const current = await api.get(`/routes/${booking.route_id}`);
      if (current.stops.length < 2) throw new Error("This route no longer has enough stops for a booking.");
      const board = current.stops.find((stop) => stop.id === booking.boarding_stop_id);
      const drop = current.stops.find((stop) => stop.id === booking.dropoff_stop_id);
      setPickup(board ? String(board.id) : "");
      setDropoff(board && drop && drop.sequence > board.sequence ? String(drop.id) : "");
      setStopsChanged(!board || !drop || drop.sequence <= board.sequence);
      setDate(localToday());
      setRoute(current);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.post("/bookings/requests", {
        route_id: booking.route_id,
        student_id: booking.passenger_id,
        boarding_stop_id: Number(pickup),
        dropoff_stop_id: Number(dropoff),
        service_date: date,
      });
      setRoute(null);
      await onSubmitted?.();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  const pickupStop = route?.stops.find((stop) => String(stop.id) === pickup);
  return <div className="rebook-route">
    {route ? <form className="rebook-form" onSubmit={submit}>
      <strong>Book {route.name} again</strong>
      {stopsChanged && <small>Previous stops are unavailable. Choose stops on this route.</small>}
      <label>Pickup stop<select required value={pickup} onChange={(event) => { setPickup(event.target.value); setDropoff(""); }}>
        <option value="">Choose pickup</option>
        {route.stops.map((stop) => <option key={stop.id} value={stop.id}>{stop.name}</option>)}
      </select></label>
      <label>Drop-off stop<select required value={dropoff} onChange={(event) => setDropoff(event.target.value)}>
        <option value="">Choose drop-off</option>
        {route.stops.filter((stop) => pickupStop && stop.sequence > pickupStop.sequence).map((stop) => <option key={stop.id} value={stop.id}>{stop.name}</option>)}
      </select></label>
      <label>Service date<input type="date" required min={localToday()} value={date} onChange={(event) => setDate(event.target.value)} /></label>
      <button disabled={busy}>Submit request</button>
      <button type="button" className="secondary" onClick={() => { setRoute(null); setError(""); }}>Close</button>
    </form> : <button type="button" className="secondary" disabled={busy} onClick={open}>{busy ? "Opening…" : "Book again"}</button>}
    {error && <p role="alert" className="error-text">{error}</p>}
  </div>;
}
