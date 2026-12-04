import SupportReport from "./SupportReport.jsx";
import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function TransportArrangements({ parent = false, refreshKey = 0, onChange }) {
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const path = "/marketplace/arrangements";
  useEffect(() => {
    let live = true;
    function refresh() {
      api.get(path).then((data) => { if (live) setRows(data); })
      .catch((err) => { if (live) setError(err.message); });
    }
    refresh();
    const timer = window.setInterval(refresh, 10000);
    return () => { live = false; window.clearInterval(timer); };
  }, [refreshKey]);

  async function transition(id, status) {
    setBusy(true);
    setError("");
    try {
      await api.patch(path + "/" + id, { status });
      setRows(await api.get(path));
      onChange?.();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  return <section className="card">
    <h2>{parent ? "My transport arrangements" : "Incoming transport requests"}</h2>
    {error && <p role="alert">{error}</p>}
    {!rows.length && <p>No arrangements yet.</p>}
    {rows.map((row) => <article key={row.id}>
      <h3>{row.title}</h3>
      {parent && <SupportReport arrangementId={row.id} />}
      <p>{row.pickup} → {row.destination} · {row.start_date} · {row.status}</p>
      {!parent && row.status === "pending" && <>
        <button disabled={busy} onClick={() => transition(row.id, "accepted")}>Accept</button>
        <button disabled={busy} onClick={() => transition(row.id, "rejected")}>Reject</button>
      </>}
      {((parent && row.status === "pending") || row.status === "accepted") &&
        <button disabled={busy} onClick={() => transition(row.id, "cancelled")}>Cancel arrangement</button>}
    </article>)}
  </section>;
}
