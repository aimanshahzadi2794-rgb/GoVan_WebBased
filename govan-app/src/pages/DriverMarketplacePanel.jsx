import ListingEditor from "../components/ListingEditor.jsx";
import TransportArrangements from "../components/TransportArrangements.jsx";
import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function DriverMarketplacePanel() {
  const [state, setState] = useState(null);
  const [vehicles, setVehicles] = useState([]);
  const [listings, setListings] = useState([]);
  const [memberships, setMemberships] = useState([]);
  const [profile, setProfile] = useState({ phone: "", license_number: "", license_expiry: "", service_area: "" });
  const [vehicleForm, setVehicleForm] = useState({ plate_number: "", model: "", capacity: 12 });
  const [listingForm, setListingForm] = useState({ title: "Daily transport", vehicle_id: "", pickup_area: "", destination_area: "", distance_km: 5, available_seats: 1, departure_time: "07:30", return_time: "15:00", monthly_fare: 0 });
  const [days, setDays] = useState(["Mon", "Tue", "Wed", "Thu", "Fri"]);
  const [fare, setFare] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function refresh() {
    try {
      const [onboarding, myVehicles, myListings, myMemberships] = await Promise.all([
        api.get("/driver-onboarding/me"), api.get("/marketplace/vehicles"),
        api.get("/marketplace/service-listings/mine"), api.get("/driver-memberships/me"),
      ]);
      setState(onboarding);
      setProfile({ phone: onboarding.phone || "", license_number: onboarding.license_number || "", license_expiry: onboarding.license_expiry || "", service_area: onboarding.service_area || "" });
      setVehicles(myVehicles); setListings(myListings); setMemberships(myMemberships);
      setError("");
    } catch (err) { setError(err.message); }
  }
  useEffect(() => { refresh(); }, []);

  async function run(action, success) {
    setError(""); setNotice("");
    try { await action(); setNotice(success); await refresh(); }
    catch (err) { setError(err.message); }
  }
  if (!state && !error) return <div className="card" role="status">Loading driver marketplace profile…</div>;
  return <div className="driver-marketplace-panel">
    <TransportArrangements />
    {error && <div className="error-text" role="alert">{error}</div>}
    {notice && <div className="success-text" role="status">{notice}</div>}
    {state && <section className="card"><h3>Driver verification</h3><p>Email: {state.email_verified ? "verified" : "pending verification"} · Review: {state.status}</p>{state.review_reason && <p>{state.review_reason}</p>}
      <form className="driver-profile-form" onSubmit={(e) => { e.preventDefault(); run(async () => { await api.patch("/driver-onboarding/me/profile", profile); await api.post("/driver-onboarding/me/submit"); }, "Profile submitted for review."); }}>
        <label>Phone<input value={profile.phone} onChange={(e) => setProfile({ ...profile, phone: e.target.value })} required /></label>
        <label>License number<input value={profile.license_number} onChange={(e) => setProfile({ ...profile, license_number: e.target.value })} required /></label>
        <label>License expiry<input type="date" value={(profile.license_expiry || "").slice(0, 10)} onChange={(e) => setProfile({ ...profile, license_expiry: e.target.value })} required /></label>
        <label>Service area<input value={profile.service_area} onChange={(e) => setProfile({ ...profile, service_area: e.target.value })} required /></label>
        <button disabled={!state.email_verified || !["profile_incomplete", "rejected"].includes(state.status)}>Save profile and submit for review</button>
      </form><p className="hint-text">Identity and license documents must be checked through the approved private review process before production verification.</p>
    </section>}
    <section className="card"><h3>My vehicles</h3><form onSubmit={(e) => { e.preventDefault(); run(async () => { const v = await api.post("/marketplace/vehicles", { ...vehicleForm, capacity: Number(vehicleForm.capacity) }); setListingForm({ ...listingForm, vehicle_id: String(v.id) }); }, "Vehicle added."); }}>
      <div className="grid-2"><label>Plate<input value={vehicleForm.plate_number} onChange={(e) => setVehicleForm({ ...vehicleForm, plate_number: e.target.value })} required /></label><label>Model<input value={vehicleForm.model} onChange={(e) => setVehicleForm({ ...vehicleForm, model: e.target.value })} required /></label><label>Seats<input type="number" min="1" value={vehicleForm.capacity} onChange={(e) => setVehicleForm({ ...vehicleForm, capacity: e.target.value })} required /></label></div><button>Add vehicle</button>
    </form>{vehicles.map((v) => <p key={v.id}>{v.plate_number} · {v.model} · {v.capacity} seats</p>)}</section>
    <section className="card"><h3>Service listings</h3><form onSubmit={(e) => { e.preventDefault(); run(() => api.post("/marketplace/service-listings", { ...listingForm, vehicle_id: Number(listingForm.vehicle_id), distance_km: Number(listingForm.distance_km), available_seats: Number(listingForm.available_seats), monthly_fare: Number(listingForm.monthly_fare), service_days: days }), "Draft listing created."); }}>
      <div className="grid-2"><label>Title<input value={listingForm.title} onChange={(e) => setListingForm({ ...listingForm, title: e.target.value })} required /></label><label>Vehicle<select value={listingForm.vehicle_id} onChange={(e) => setListingForm({ ...listingForm, vehicle_id: e.target.value })} required><option value="">Choose vehicle</option>{vehicles.map((v) => <option key={v.id} value={v.id}>{v.plate_number} · {v.model}</option>)}</select></label><label>Pickup area<input value={listingForm.pickup_area} onChange={(e) => setListingForm({ ...listingForm, pickup_area: e.target.value })} required /></label><label>Destination<input value={listingForm.destination_area} onChange={(e) => setListingForm({ ...listingForm, destination_area: e.target.value })} required /></label><label>One-way km<input type="number" min="0.1" step="0.1" value={listingForm.distance_km} onChange={(e) => setListingForm({ ...listingForm, distance_km: e.target.value })} /></label><label>Seats<input type="number" min="1" value={listingForm.available_seats} onChange={(e) => setListingForm({ ...listingForm, available_seats: e.target.value })} /></label><label>Departure<input type="time" value={listingForm.departure_time} onChange={(e) => setListingForm({ ...listingForm, departure_time: e.target.value })} /></label><label>Return<input type="time" value={listingForm.return_time} onChange={(e) => setListingForm({ ...listingForm, return_time: e.target.value })} /></label><label>Monthly fare (PKR)<input type="number" min="0" value={listingForm.monthly_fare} onChange={(e) => setListingForm({ ...listingForm, monthly_fare: e.target.value })} /></label></div><fieldset><legend>Service days</legend>{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((day) => <label key={day}><input type="checkbox" checked={days.includes(day)} onChange={(e) => setDays(e.target.checked ? [...days, day] : days.filter((value) => value !== day))} />{day}</label>)}</fieldset><button disabled={!vehicles.length || !days.length}>Save draft listing</button>
    </form><div className="driver-header-actions"><button className="secondary" disabled={!days.length} onClick={() => run(async () => { const result = await api.post("/marketplace/fare-recommendation", { distance_km: Number(listingForm.distance_km), service_days_per_week: days.length }); setFare(result); }, "Fare estimate calculated.")}>Recommend monthly fare</button>{fare && <span>{fare.recommended_monthly_fare} {fare.currency} · advisory</span>}</div>{listings.map((l) => <article key={l.id} className="card"><ListingEditor listing={l} vehicles={vehicles} onSave={refresh} /><strong>{l.title}</strong><p>{l.pickup_area} → {l.destination_area} · {l.status} · PKR {l.monthly_fare}/month</p><button className="secondary" disabled={l.status !== "active" && state?.status !== "verified"} onClick={() => run(() => api.patch(`/marketplace/service-listings/${l.id}/status`, { status: l.status === "active" ? "inactive" : "active" }), "Listing status updated.")}>{l.status === "active" ? "Deactivate" : "Publish"}</button></article>)}</section>
    <section className="card"><h3>Enterprise invitations</h3>{memberships.length ? memberships.map((m) => <p key={m.id}>{m.organization_name} · {m.status}{m.status === "invited" && <> <button onClick={() => run(() => api.post(`/driver-memberships/me/${m.id}/respond`, { accept: true }), "Invitation accepted.")}>Accept</button> <button className="secondary" onClick={() => run(() => api.post(`/driver-memberships/me/${m.id}/respond`, { accept: false }), "Invitation declined.")}>Decline</button></>}</p>) : <p>No invitations yet.</p>}</section>
  </div>;
}
