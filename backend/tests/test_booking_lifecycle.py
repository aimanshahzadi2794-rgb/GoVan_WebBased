from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from sqlalchemy import text

from app import models
from app.auth import hash_password
from .conftest import TestingSessionLocal
from .test_dataset_apis import _headers, _tenant


def test_isolated_lifecycle_test_database_integrity():
    with TestingSessionLocal() as db:
        assert db.execute(text("PRAGMA foreign_key_check")).all() == []
        assert db.execute(text("PRAGMA integrity_check")).scalar_one() == "ok"


def _request(client, tenant, guardian_headers):
    with TestingSessionLocal() as db:
        drop = models.Stop(route_id=tenant["route_id"], name="Later", lat=31.6, lng=74.4, sequence=2)
        db.add(drop); db.commit(); drop_id=drop.id
    return client.post("/bookings/requests", headers=guardian_headers, json={
        "student_id":tenant["student_id"],"route_id":tenant["route_id"],
        "service_date":(date.today()+timedelta(days=3)).isoformat(),
        "boarding_stop_id":tenant["stop_id"],"dropoff_stop_id":drop_id,
    })


def test_guardian_request_manager_approval_driver_manifest_and_audit(client):
    with TestingSessionLocal() as db:
        tenant = _tenant(db, "life")
        second = models.Stop(route_id=tenant["route"].id, name="Drop", lat=31.6, lng=74.4, sequence=2)
        db.add(second); db.commit()
        student, route, trip, drop_id = tenant["student"].id, tenant["route"].id, tenant["trip"].id, second.id
        guardian_id, manager_id, driver_id = tenant["guardian"].id, tenant["manager"].id, tenant["driver"].id
    guardian = _headers(client, "guardian-life@test.invalid")
    manager = _headers(client, "manager-life@test.invalid")
    driver = _headers(client, "driver-life@test.invalid")
    payload = {"student_id": student, "route_id": route, "service_date": (date.today()+timedelta(days=3)).isoformat(),
        "boarding_stop_id": 1, "dropoff_stop_id": drop_id}
    created = client.post("/bookings/requests", json=payload, headers=guardian)
    assert created.status_code == 201, created.text
    assert created.json()["status"] == "pending"
    assert created.json()["service_date"] == payload["service_date"]
    listed = client.get("/bookings/management?status=pending", headers=manager)
    assert listed.status_code == 200 and any(x["id"] == created.json()["id"] for x in listed.json())
    approved = client.post(f"/bookings/{created.json()['id']}/approve", json={"trip_id": trip}, headers=manager)
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "confirmed" and approved.json()["approved_by_user_id"] == manager_id
    manifest = client.get("/bookings/driver/assignments", headers=driver)
    assert manifest.status_code == 200 and manifest.json()[0]["student_id"] == student
    assert client.post(f"/trips/{trip}/start",headers=driver).status_code==200
    assert client.post(f"/bookings/{created.json()['id']}/cancel",headers=manager).status_code==409
    assert client.post(f"/trips/{trip}/end",headers=driver).status_code==200
    completed=client.get("/bookings/management?status=completed",headers=manager).json()
    assert any(x["id"]==created.json()["id"] and x["completed_at"] for x in completed)
    with TestingSessionLocal() as db:
        assert db.query(models.ActivityLog).filter(models.ActivityLog.actor_id == guardian_id, models.ActivityLog.action == "booking.submitted").count() == 1
        assert db.query(models.ActivityLog).filter(models.ActivityLog.actor_id == manager_id, models.ActivityLog.action == "booking.approved").count() == 1
        assert db.query(models.Notification).filter(models.Notification.event_type == "booking_approved").count() >= 1


def test_guardian_cannot_request_unlinked_student_and_manager_tenant_scope(client):
    with TestingSessionLocal() as db:
        a, b = _tenant(db, "isoA"), _tenant(db, "isoB")
        db.add(models.Stop(route_id=a["route"].id, name="Drop A", lat=31.6, lng=74.4, sequence=2))
        db.commit()
        data = {"student_id": b["student"].id, "route_id": b["route"].id,
            "service_date": (date.today()+timedelta(days=3)).isoformat(),
            "boarding_stop_id": b["stop"].id, "dropoff_stop_id": b["stop"].id}
    guardian_a = _headers(client, "guardian-isoA@test.invalid")
    manager_a = _headers(client, "manager-isoA@test.invalid")
    assert client.post("/bookings/requests", json=data, headers=guardian_a).status_code == 404
    assert client.get("/bookings/management?student_id="+str(data["student_id"]), headers=manager_a).json() == []


def test_student_date_specific_request_is_pending_and_rejects_duplicate_date(client):
    with TestingSessionLocal() as db:
        tenant = _tenant(db, "student-date")
        drop = models.Stop(
            route_id=tenant["route"].id,
            name="Final stop",
            lat=31.7,
            lng=74.5,
            sequence=2,
        )
        db.add(drop)
        db.commit()
        student_id = tenant["student"].id
        route_id = tenant["route"].id
        pickup_id = tenant["stop"].id
        dropoff_id = drop.id
    student = _headers(client, "student-student-date@test.invalid")
    service_date = (date.today() + timedelta(days=2)).isoformat()
    request = {
        "route_id": route_id,
        "service_date": service_date,
        "boarding_stop_id": pickup_id,
        "dropoff_stop_id": dropoff_id,
    }

    created = client.post("/bookings/requests", headers=student, json=request)
    assert created.status_code == 201, created.text
    assert created.json()["passenger_id"] == student_id
    assert created.json()["requested_by_user_id"] == student_id
    assert created.json()["service_date"] == service_date
    assert created.json()["status"] == "pending"
    assert client.post("/bookings/requests", headers=student, json=request).status_code == 409

    history = client.get("/bookings/", headers=student)
    saved = next(row for row in history.json() if row["id"] == created.json()["id"])
    assert saved["service_date"] == service_date
    assert saved["status"] == "pending"

    # The shared date-aware endpoint never lets a passenger submit for another student.
    assert client.post(
        "/bookings/requests",
        headers=student,
        json={**request, "student_id": student_id + 999},
    ).status_code == 404

    # Old PWA contract remains accepted and explicitly unallocated/date-less.
    legacy = client.post("/bookings/", headers=student, json={"route_id": route_id})
    assert legacy.status_code == 201
    assert legacy.json()["status"] == "pending"
    assert legacy.json()["service_date"] is None


def test_rejection_requires_manager_reason_and_cannot_be_repeated(client):
    with TestingSessionLocal() as db:
        t=_tenant(db,"reject")
        t={"student_id":t["student"].id,"route_id":t["route"].id,"stop_id":t["stop"].id}
        db.commit()
    guardian=_headers(client,"guardian-reject@test.invalid")
    manager=_headers(client,"manager-reject@test.invalid")
    request=_request(client,t,guardian)
    assert request.status_code==201,request.text
    assert client.post(f"/bookings/{request.json()['id']}/reject",json={"rejection_reason":"No"},headers=manager).status_code==422
    rejected=client.post(f"/bookings/{request.json()['id']}/reject",json={"rejection_reason":"Route unavailable"},headers=manager)
    assert rejected.status_code==200 and rejected.json()["status"]=="rejected"
    assert rejected.json()["rejection_reason"]=="Route unavailable"
    assert client.post(f"/bookings/{request.json()['id']}/reject",json={"rejection_reason":"Retry decision"},headers=manager).status_code==409
    guardian_rows=client.get("/bookings/requests",headers=guardian).json()
    assert next(x for x in guardian_rows if x["id"]==request.json()["id"])["rejection_reason"]=="Route unavailable"


def test_guardian_cancel_is_owner_scoped_pending_only_and_idempotency_rejected(client):
    with TestingSessionLocal() as db:
        t=_tenant(db,"cancel")
        org_id=t["organization"].id
        t={"student_id":t["student"].id,"route_id":t["route"].id,"stop_id":t["stop"].id}
        db.add(models.User(name="Other Guardian",email="guardian-other-cancel@test.invalid",hashed_password=hash_password("Passw0rd!"),role=models.UserRole.guardian,organization_id=org_id))
        db.commit()
    guardian=_headers(client,"guardian-cancel@test.invalid")
    other=_headers(client,"guardian-other-cancel@test.invalid")
    request=_request(client,t,guardian)
    assert request.status_code==201,request.text
    path=f"/bookings/requests/{request.json()['id']}/cancel"
    assert client.patch(path,headers=other).status_code==404
    assert client.patch(path,headers=guardian).json()["status"]=="cancelled"
    assert client.patch(path,headers=guardian).status_code==409


def test_capacity_exhaustion_and_rejected_cancelled_or_unallocated_rows(client):
    with TestingSessionLocal() as db:
        t=_tenant(db,"capacity")
        drop=models.Stop(route_id=t["route"].id,name="End",lat=31.7,lng=74.5,sequence=2); db.add(drop)
        students=[]
        for n in range(2,5):
            student=models.User(name=f"Student {n}",email=f"capacity-student-{n}@test.invalid",hashed_password=hash_password("Passw0rd!"),role=models.UserRole.passenger,organization_id=t["organization"].id)
            db.add(student); db.flush(); db.add(models.GuardianLink(guardian_id=t["guardian"].id,passenger_id=student.id,relationship_label="guardian")); students.append(student.id)
        db.commit()
        ids={"org":t["organization"].id,"guardian":t["guardian"].id,"manager":t["manager"].id,"student":t["student"].id,"route":t["route"].id,"trip":t["trip"].id,"driver":t["driver"].id,"pickup":t["stop"].id,"drop":drop.id,"students":students}
        # Explicitly prove an unallocated synthetic confirmed row does not occupy a trip seat.
        db.add(models.Booking(passenger_id=ids["student"],route_id=ids["route"],status="confirmed",is_synthetic=True,trip_id=None,service_date=None))
        db.commit()
    guardian=_headers(client,"guardian-capacity@test.invalid"); manager=_headers(client,"manager-capacity@test.invalid")
    service=(date.today()+timedelta(days=5)).isoformat()
    def make_request(sid):
        return client.post("/bookings/requests",headers=guardian,json={"student_id":sid,"route_id":ids["route"],"service_date":service,"boarding_stop_id":ids["pickup"],"dropoff_stop_id":ids["drop"]})
    first=make_request(ids["student"]); second=make_request(ids["students"][0]); third=make_request(ids["students"][1])
    assert all(r.status_code==201 for r in (first,second,third))
    approved=client.post(f"/bookings/{first.json()['id']}/approve",headers=manager,json={"trip_id":ids["trip"]})
    assert approved.status_code==200,approved.text
    full=client.post(f"/bookings/{third.json()['id']}/approve",headers=manager,json={"trip_id":ids["trip"]})
    assert full.status_code==409
    rejected=client.post(f"/bookings/{second.json()['id']}/reject",headers=manager,json={"rejection_reason":"No seat available"})
    assert rejected.status_code==200
    cancelled=client.post(f"/bookings/{first.json()['id']}/cancel",headers=manager)
    assert cancelled.status_code==200
    # Rejected and cancelled rows no longer reserve the only seat; synthetic unallocated row is ignored.
    next_approved=client.post(f"/bookings/{third.json()['id']}/approve",headers=manager,json={"trip_id":ids["trip"]})
    assert next_approved.status_code==200,next_approved.text
    another_date=(date.today()+timedelta(days=6)).isoformat()
    fourth=client.post("/bookings/requests",headers=guardian,json={"student_id":ids["students"][2],"route_id":ids["route"],"service_date":another_date,"boarding_stop_id":ids["pickup"],"dropoff_stop_id":ids["drop"]})
    assert fourth.status_code==201
    different_day=client.post(f"/bookings/{fourth.json()['id']}/approve",headers=manager,json={"trip_id":ids["trip"]})
    assert different_day.status_code==409
    other_trip = client.post(
        "/trips/",
        headers=manager,
        json={"route_id": ids["route"], "driver_id": ids["driver"], "service_date": another_date},
    )
    assert other_trip.status_code == 201, other_trip.text
    different_day=client.post(f"/bookings/{fourth.json()['id']}/approve",headers=manager,json={"trip_id":other_trip.json()["id"]})
    assert different_day.status_code==200


def test_two_concurrent_managers_cannot_approve_past_final_seat(client):
    with TestingSessionLocal() as db:
        t=_tenant(db,"race")
        drop=models.Stop(route_id=t["route"].id,name="End",lat=31.7,lng=74.5,sequence=2); db.add(drop)
        second_student=models.User(name="Second",email="race-student-2@test.invalid",hashed_password=hash_password("Passw0rd!"),role=models.UserRole.passenger,organization_id=t["organization"].id)
        second_manager=models.User(name="Second manager",email="race-manager-2@test.invalid",hashed_password=hash_password("Passw0rd!"),role=models.UserRole.fleet_manager,organization_id=t["organization"].id)
        db.add_all([second_student,second_manager]); db.flush()
        db.add(models.GuardianLink(guardian_id=t["guardian"].id,passenger_id=second_student.id,relationship_label="guardian"))
        db.commit()
        ids={"route":t["route"].id,"trip":t["trip"].id,"pickup":t["stop"].id,"drop":drop.id,"student1":t["student"].id,"student2":second_student.id}
    guardian=_headers(client,"guardian-race@test.invalid")
    manager1=_headers(client,"manager-race@test.invalid"); manager2=_headers(client,"race-manager-2@test.invalid")
    day=(date.today()+timedelta(days=4)).isoformat()
    requests=[]
    for sid in (ids["student1"],ids["student2"]):
        response=client.post("/bookings/requests",headers=guardian,json={"student_id":sid,"route_id":ids["route"],"service_date":day,"boarding_stop_id":ids["pickup"],"dropoff_stop_id":ids["drop"]})
        assert response.status_code==201,response.text; requests.append(response.json()["id"])
    barrier=Barrier(2)
    def decide(args):
        booking_id,headers=args; barrier.wait(timeout=10)
        return client.post(f"/bookings/{booking_id}/approve",headers=headers,json={"trip_id":ids["trip"]})
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(decide,[(requests[0],manager1),(requests[1],manager2)]))
    assert sorted(r.status_code for r in results)==[200,409],[r.text for r in results]
    with TestingSessionLocal() as db:
        assert db.query(models.Booking).filter(models.Booking.trip_id==ids["trip"],models.Booking.service_date==date.fromisoformat(day),models.Booking.status=="confirmed",models.Booking.is_synthetic.is_(False)).count()==1


def test_cross_organization_manager_cannot_reject_or_approve(client):
    with TestingSessionLocal() as db:
        a,b=_tenant(db,"decisionA"),_tenant(db,"decisionB")
        drop=models.Stop(route_id=a["route"].id,name="End",lat=31.7,lng=74.5,sequence=2); db.add(drop); db.commit()
        ids={"student":a["student"].id,"route":a["route"].id,"pickup":a["stop"].id,"drop":drop.id,"booking_route":b["route"].id}
    guardian=_headers(client,"guardian-decisionA@test.invalid")
    manager_b=_headers(client,"manager-decisionB@test.invalid")
    request=client.post("/bookings/requests",headers=guardian,json={"student_id":ids["student"],"route_id":ids["route"],"service_date":(date.today()+timedelta(days=2)).isoformat(),"boarding_stop_id":ids["pickup"],"dropoff_stop_id":ids["drop"]})
    assert request.status_code==201
    bid=request.json()["id"]
    assert client.post(f"/bookings/{bid}/reject",headers=manager_b,json={"rejection_reason":"Unauthorized"}).status_code==404
    assert client.post(f"/bookings/{bid}/approve",headers=manager_b,json={"trip_id":1}).status_code==404
    assert client.get("/bookings/management?status=pending",headers=_headers(client,"manager-decisionA@test.invalid")).json()[0]["status"]=="pending"
