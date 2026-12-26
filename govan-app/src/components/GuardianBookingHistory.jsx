import React, { useEffect, useState } from "react";
import { api } from "../api";
import RebookRoute from "./RebookRoute.jsx";

export default function GuardianBookingHistory({ passengers }) {
  const [bookings, setBookings] = useState(null);
  const [error, setError] = useState("");
  async function refresh() {
    try { setBookings(await api.get("/bookings/")); setError(""); }
    catch (err) { setError(err.message); }
  }
  useEffect(() => { refresh(); }, []);
  return <section className="card">
    <h2>Route booking history</h2>
    {error && <p role="alert" className="error-text">{error}</p>}
    {bookings?.length === 0 && <p>No route bookings yet.</p>}
    {bookings?.map((booking) => <article className="booking-history-item" key={booking.id}>
      <strong>{booking.route_name}</strong>
      <p>{passengers.find((child) => child.id === booking.passenger_id)?.name || "Passenger"} · {booking.service_date || "Date not set"} · {booking.status}</p>
      <p>{booking.boarding_stop_name || "Pickup not set"} → {booking.dropoff_stop_name || "Drop-off not set"}</p>
      <RebookRoute booking={booking} onSubmitted={refresh} />
    </article>)}
  </section>;
}
