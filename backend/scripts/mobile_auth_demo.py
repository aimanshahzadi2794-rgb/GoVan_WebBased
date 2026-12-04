"""Prepare a private, synthetic demo using the loopback development API and its email outbox."""
import argparse
from datetime import date, timedelta
from email import message_from_string
from getpass import getpass
import json
import os
from pathlib import Path
import secrets
from urllib.parse import parse_qs, urlsplit

import httpx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outbox", required=True, type=Path)
    parser.add_argument("--approve", action="store_true", help="Sign in as Super Admin for synthetic review and scheduling")
    args = parser.parse_args()
    private = (Path(os.environ["LOCALAPPDATA"]) / "GoVan").resolve()
    outbox = args.outbox.resolve(strict=True)
    if not outbox.is_relative_to(private) or outbox.name != "outbox":
        parser.error("Use the private GoVan development outbox.")
    path = outbox.parent / "synthetic-mobile-accounts.json"
    if not path.exists():
        with path.open("x", encoding="utf-8") as f:
            run = secrets.token_hex(5)
            json.dump({role: {"email": f"govan-{role}-{run}@example.com", "password": secrets.token_urlsafe(22)}
                       for role in ("guardian", "student", "driver")}, f, indent=2)
    accounts = json.loads(path.read_text(encoding="utf-8"))
    api = httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False, timeout=15)
    def call(method, endpoint, token=None, **kwargs):
        response = api.request(method, endpoint, headers={"Authorization": "Bearer " + token} if token else {}, **kwargs)
        if response.is_error:
            raise SystemExit(f"{method} {endpoint}: HTTP {response.status_code}. Existing state preserved.")
        return response.json()
    def login(role):
        account = accounts[role]
        response = api.post("/auth/login", data={"username": account["email"], "password": account["password"]})
        if response.status_code in (401, 403):
            return None
        response.raise_for_status()
        return response.json()
    def inbox(role, kind, key):
        for item in sorted(outbox.glob(kind + "-*.eml"), key=lambda p: p.stat().st_mtime, reverse=True):
            msg = message_from_string(item.read_text(encoding="utf-8"))
            if msg["To"] == accounts[role]["email"]:
                for line in msg.get_payload().splitlines():
                    values = parse_qs(urlsplit(line).query).get(key)
                    if values:
                        return values[0]
        raise SystemExit("Expected development email missing. Check the local outbox configuration.")
    guardian = login("guardian")
    if not guardian:
        call("POST", "/guardian-onboarding/request", json={"email": accounts["guardian"]["email"]})
        call("POST", "/guardian-onboarding/complete", json={"name": "Synthetic Demo Guardian",
             "password": accounts["guardian"]["password"], "token": inbox("guardian","guardian_enrollment","guardian_token")})
        guardian = login("guardian")
    driver = login("driver")
    if not driver:
        call("POST", "/driver-onboarding/register", json={**accounts["driver"], "name":"Synthetic Demo Driver","phone":"00000000000"})
        call("POST", "/driver-onboarding/verify-email", json={"token":inbox("driver","driver_email_verification","driver_token")})
        driver = login("driver")
    dt = driver["access_token"]
    plate = "DEMO-" + accounts["driver"]["email"].split("@")[0][-10:].upper()
    vehicles = call("GET","/marketplace/vehicles",dt)
    van = next((v for v in vehicles if v["plate_number"] == plate), None)
    if not van:
        van = call("POST","/marketplace/vehicles",dt,json={"plate_number":plate,"model":"Synthetic Demo Van","capacity":8})
    profile = call("GET","/driver-onboarding/me",dt)
    if profile["status"] == "profile_incomplete":
        call("PATCH","/driver-onboarding/me/profile",dt,json={"license_number":plate,"license_expiry":str(date.today()+timedelta(days=365)),"service_area":"Synthetic North"})
        call("POST","/driver-onboarding/me/submit",dt)
    title = "Synthetic North to Demo Campus"
    listings = call("GET","/marketplace/service-listings/mine",dt)
    listing = next((v for v in listings if v["title"] == title), None)
    if not listing:
        listing = call("POST","/marketplace/service-listings",dt,json={"title":title,"vehicle_id":van["id"],"pickup_area":"Synthetic North","destination_area":"Demo Campus","distance_km":8,"available_seats":6,"service_days":["Mon","Tue","Wed","Thu","Fri"],"departure_time":"07:30","return_time":"14:30","monthly_fare":10000})
    print("Independent guardian, email-verified driver, vehicle and listing prepared. Private identities:",path)
    if not args.approve:
        print("Use --approve to finish with your local Super Admin account.")
        return
    admin = call("POST","/auth/login",data={"username":input("Local Super Admin email: ").strip(),"password":getpass()})
    if admin["user"]["role"] != "super_admin":
        raise SystemExit("Super Admin authorization required.")
    at = admin["access_token"]
    student = login("student")
    if not student:
        call("POST","/users/",at,json={**accounts["student"],"name":"Synthetic Demo Student","role":"passenger"})
        student = login("student")
    link_endpoint = f"/users/{student['user']['id']}/guardians"
    gid = guardian["user"]["id"]
    if not any(v["guardian_id"] == gid for v in call("GET",link_endpoint,at)):
        call("POST",link_endpoint,at,json={"guardian_id":gid,"relationship":"synthetic demo guardian"})
    if call("GET","/driver-onboarding/me",dt)["status"] == "pending_review":
        if input("Confirm you reviewed this synthetic driver, license and demo vehicle (yes/no): ").strip() != "yes":
            raise SystemExit("Review remains pending.")
        call("POST",f"/admin/driver-reviews/{driver['user']['id']}",at,json={"decision":"approve","identity_checked":True,"license_checked":True,"vehicle_checked":True})
    if listing["status"] != "active":
        call("PATCH",f"/marketplace/service-listings/{listing['id']}/status",dt,json={"status":"active"})
    def pages(endpoint):
        offset = 0
        while True:
            rows = call("GET", endpoint, at, params={"offset": offset, "limit": 100})
            yield from rows
            if len(rows) < 100:
                return
            offset += len(rows)

    routes = pages("/routes/")
    route = next((r for r in routes if r["name"] == title and r["vehicle_id"] == van["id"]),None)
    if not route:
        route = call("POST","/routes/",at,json={"name":title,"vehicle_id":van["id"],"pickup_time":"07:30","drop_time":"08:00","days_of_week":[0,1,2,3,4],"stops":[{"name":"Synthetic North","lat":31.50,"lng":74.30,"sequence":0},{"name":"Demo Campus","lat":31.52,"lng":74.32,"sequence":1}]})
    if not any(t["route_id"] == route["id"] and t["driver_id"] == driver["user"]["id"] for t in pages("/trips/")):
        day = date.today() + timedelta(days=1)
        while day.weekday() >= 5:
            day += timedelta(days=1)
        call("POST","/trips/",at,json={"route_id":route["id"],"driver_id":driver["user"]["id"],"service_date":str(day)})
    print("Synthetic family linked, listing active, and trip scheduled.")

if __name__ == "__main__":
    main()
