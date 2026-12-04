from datetime import date
import json
import sys

from scripts import mobile_auth_demo as demo
from .conftest import register_and_login


def test_mobile_demo_rerun_and_guardian_request(client, monkeypatch, tmp_path):
    outbox = tmp_path / "GoVan" / "demo" / "outbox"
    outbox.mkdir(parents=True)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("GOVAN_ENV", "development")
    monkeypatch.setenv("GOVAN_DEV_EMAIL_OUTBOX_DIR", str(outbox))
    monkeypatch.setenv("GOVAN_DRIVER_VERIFICATION_URL", "http://127.0.0.1:5174/")
    monkeypatch.delenv("GOVAN_SMTP_HOST", raising=False)
    admin = "reviewer@example.com"
    register_and_login(client, admin, role="super_admin")
    monkeypatch.setattr(demo.httpx, "Client", lambda **kwargs: client)
    monkeypatch.setattr(sys, "argv", ["demo", "--outbox", str(outbox), "--approve"])
    monkeypatch.setattr("builtins.input", lambda prompt: admin if "email" in prompt else "yes")
    monkeypatch.setattr(demo, "getpass", lambda: "Passw0rd!")
    demo.main()
    demo.main()
    accounts = json.loads((outbox.parent / "synthetic-mobile-accounts.json").read_text())
    def session(role):
        account = accounts[role]
        result = client.post("/auth/login", data={"username": account["email"], "password": account["password"]})
        assert result.status_code == 200
        return result.json()
    guardian, student, driver = [session(role) for role in ("guardian", "student", "driver")]
    headers = {"Authorization": "Bearer " + guardian["access_token"]}
    listings = client.get("/marketplace/discovery", params={"pickup": "Synthetic North"}).json()
    assert len(listings) == 1 and listings[0]["verification_status"] == "verified"
    request = client.post("/marketplace/arrangements", headers=headers, json={
        "listing_id": listings[0]["id"], "passenger_id": student["user"]["id"],
        "pickup": "Synthetic North", "destination": "Demo Campus", "start_date": str(date.today())})
    assert request.status_code == 201 and request.json()["status"] == "pending"
    trips = client.get("/trips/", headers={"Authorization": "Bearer " + driver["access_token"]}).json()
    assert len(trips) == 1
