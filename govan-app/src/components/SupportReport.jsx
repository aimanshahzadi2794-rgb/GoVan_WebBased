import React, { useState } from "react";
import { api } from "../api";

export default function SupportReport({ listingId, arrangementId }) {
  const [message, setMessage] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const result = await api.post("/marketplace/support-reports", {
        listing_id: listingId, arrangement_id: arrangementId, message,
      });
      setMessage("");
      setStatus(`Report #${result.id} submitted.`);
    } catch (error) { setStatus(error.message); }
    finally { setBusy(false); }
  }
  return <details><summary>Report an issue</summary>
    <form onSubmit={submit}>
      <label>What needs attention?<textarea value={message} minLength={10} maxLength={1000}
        onChange={(event) => setMessage(event.target.value)} required /></label>
      <button disabled={busy}>Send report</button>
      {status && <p role="status">{status}</p>}
    </form>
  </details>;
}
