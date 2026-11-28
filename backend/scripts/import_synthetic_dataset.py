"""Idempotently import the Lahore synthetic dataset into a selected SQLite DB.

Run from backend/: python scripts/import_synthetic_dataset.py --database PATH
Use --dry-run to validate and roll back. The command never sends notifications.
"""
import argparse
import csv
import json
import secrets
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app import models
from app.auth import hash_password

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "govan_dataset" / "synthetic"
SOURCE = "govan_synthetic_seed_20261122"
FILES = {
    "school": "govan_schools_synthetic.csv", "operator": "govan_operators_synthetic.csv",
    "parent": "govan_parents_synthetic.csv", "student": "govan_students_synthetic.csv",
    "vehicle": "govan_vehicles_synthetic.csv", "driver": "govan_drivers_synthetic.csv",
    "route": "govan_routes_synthetic.csv", "stop": "govan_route_stops_synthetic.csv",
    "trip": "govan_trips_simulated.csv", "gps": "govan_gps_trajectories_simulated.csv",
    "label": "govan_trip_labels_simulated.csv", "booking": "govan_booking_records_synthetic.csv",
}
SOURCE_ID_FIELDS = {
    "school":"school_id", "operator":"operator_id", "parent":"parent_id",
    "student":"student_id", "vehicle":"vehicle_id", "driver":"driver_id",
    "route":"route_id", "stop":"stop_id", "trip":"trip_id",
    "label":"trip_id", "booking":"booking_id",
}


def read_rows():
    result = {}
    for entity, filename in FILES.items():
        with (DATA / filename).open(encoding="utf-8-sig", newline="") as stream:
            result[entity] = list(csv.DictReader(stream))
    return result


def dt(value):
    return datetime.fromisoformat(value) if value else None


def parse_location(value):
    area, coords = value.rsplit("|", 1)
    lat, lng = coords.split(",", 1)
    return area, float(lat), float(lng)


def import_dataset(database: Path, dry_run=False, batch_size=2000):
    rows = read_rows()
    for entity, field in SOURCE_ID_FIELDS.items():
        identities = [str(row.get(field, "")).strip() for row in rows[entity]]
        if any(not identity for identity in identities):
            raise ValueError(f"{entity} CSV contains an empty {field}")
        if len(set(identities)) != len(identities):
            raise ValueError(f"{entity} CSV contains duplicate {field} values")
    for index, row in enumerate(rows["gps"]):
        if not row.get("trip_id") or not row.get("timestamp"):
            raise ValueError(f"GPS CSV row {index + 2} has no trip_id or timestamp")
    # Dataset accounts are deliberately non-login demo identities. Hash one
    # unpersisted, high-entropy credential once instead of spending several
    # minutes generating 1,040 bcrypt hashes; no plaintext credential is kept.
    synthetic_password_hash = hash_password(secrets.token_urlsafe(48))
    engine = create_engine(f"sqlite:///{database.resolve().as_posix()}", connect_args={"timeout":30})
    report = {entity: {"read":len(items),"inserted":0,"skipped":0,"updated":0} for entity,items in rows.items()}
    maps = {}
    try:
        with Session(engine) as db:
            with db.begin():
                # This importer is insert-only: a source map means the prior run owns the row.
                existing = {(m.source_entity,m.source_id):m for m in db.scalars(
                    select(models.DatasetImportMap).where(models.DatasetImportMap.source_name==SOURCE)
                )}
                expected_maps = sum(len(items) for items in rows.values()) + len(rows["school"])
                if existing:
                    if len(existing) != expected_maps:
                        raise ValueError(
                            f"incomplete prior import: found {len(existing)} source mappings, "
                            f"expected {expected_maps}; refusing to add to a partial import"
                        )
                    for entity in rows:
                        report[entity]["skipped"] = len(rows[entity])
                    return {"status":"already_imported","entities":report,"mapped":len(existing)}

                def map_record(entity, source_id, table, target_id):
                    key=(entity,str(source_id))
                    if key in maps: raise ValueError(f"duplicate source identity {key}")
                    maps[key]=(table,target_id)
                    db.add(models.DatasetImportMap(source_name=SOURCE,source_entity=entity,source_id=str(source_id),target_table=table,target_id=target_id))

                def preserve(entity, source_id, payload):
                    db.add(models.DatasetSourceRow(source_name=SOURCE,source_entity=entity,source_id=str(source_id),payload=payload,data_source=payload.get("data_source", "synthetic")))

                orgs={}; vehicles={}; users={}; routes={}; schools={}; stops={}; trips={};
                # Schools and operator organizations.
                for r in rows["school"]:
                    org=models.Organization(name=r["synthetic_school_name"],type=models.OrganizationType.school,is_active=True,is_synthetic=True,verification_status="synthetic")
                    db.add(org); db.flush()
                    school=models.School(organization_id=org.id,source_id=r["school_id"],name=r["synthetic_school_name"],area=r["area"],latitude=float(r["latitude"]),longitude=float(r["longitude"]),data_source=r["data_source"],is_synthetic=True)
                    db.add(school); db.flush(); schools[r["school_id"]]=school.id
                    map_record("school",r["school_id"],"schools",school.id); preserve("school",r["school_id"],r); report["school"]["inserted"]+=1
                    map_record("school_org",r["school_id"],"organizations",org.id)
                for r in rows["operator"]:
                    org=models.Organization(name=r["synthetic_operator_name"],type=models.OrganizationType.fleet_owner,is_active=True,is_synthetic=True,verification_status=r["verification_status"],service_areas_text=r["service_areas"],subscription_plan=r["subscription_plan"])
                    db.add(org); db.flush(); orgs[r["operator_id"]]=org.id
                    map_record("operator",r["operator_id"],"organizations",org.id); preserve("operator",r["operator_id"],r); report["operator"]["inserted"]+=1
                    for area in dict.fromkeys(x.strip() for x in r["service_areas"].split(";") if x.strip()): db.add(models.OrganizationServiceArea(organization_id=org.id,area=area))

                # Parents are assigned tenant scope from their sole synthetic child/operator.
                students_by_parent={}
                for r in rows["student"]: students_by_parent.setdefault(r["parent_id"],[]).append(r)
                parent_org={}
                for parent, children in students_by_parent.items():
                    org_ids={orgs[c["assigned_operator_id"]] for c in children}
                    if len(org_ids)!=1: raise ValueError(f"parent {parent} spans multiple operator organizations")
                    parent_org[parent]=next(iter(org_ids))
                for r in rows["parent"]:
                    area,lat,lng=parse_location(r["preferred_pickup_location"]); drop,dlat,dlng=parse_location(r["preferred_dropoff_location"])
                    email=f"{r['parent_id'].lower()}@synthetic.govan.invalid"
                    if db.scalar(select(models.User.id).where(models.User.email==email)) is not None: raise ValueError(f"synthetic parent email collision: {email}")
                    user=models.User(name=r["synthetic_name"],email=email,hashed_password=synthetic_password_hash,role=models.UserRole.guardian,is_active=True,organization_id=parent_org[r["parent_id"]],is_synthetic=True)
                    db.add(user); db.flush(); users[r["parent_id"]]=user.id
                    db.add(models.ParentTransportProfile(user_id=user.id,preferred_pickup_area=area,preferred_pickup_lat=lat,preferred_pickup_lng=lng,preferred_dropoff_area=drop,preferred_dropoff_lat=dlat,preferred_dropoff_lng=dlng,preferred_time=r["preferred_time"],booking_status=r["booking_status"],notification_preference=r["notification_preference"]))
                    map_record("parent",r["parent_id"],"users",user.id); preserve("parent",r["parent_id"],r); report["parent"]["inserted"]+=1

                # Vehicles then drivers, preserving synthetic registration labels.
                drivers_by_id={r["driver_id"]:r for r in rows["driver"]}
                for r in rows["vehicle"]:
                    if r["operator_id"] not in orgs: raise ValueError(f"vehicle {r['vehicle_id']} has missing operator")
                    assigned_driver=drivers_by_id.get(r["assigned_driver_id"])
                    if assigned_driver is None or assigned_driver["assigned_vehicle_id"] != r["vehicle_id"]:
                        raise ValueError(f"vehicle {r['vehicle_id']} has missing or mismatched assigned driver")
                    v=models.Vehicle(plate_number=r["registration_number"],model=r["vehicle_type"],vehicle_type=r["vehicle_type"],fuel_type="petrol",ownership_type="external",capacity=int(r["seating_capacity"]),odometer_km=0,status="active",organization_id=orgs[r["operator_id"]],is_synthetic=True,source_status=r["vehicle_status"],source_available_seats=int(r["available_seats"]))
                    db.add(v); db.flush(); vehicles[r["vehicle_id"]]=v.id
                    map_record("vehicle",r["vehicle_id"],"vehicles",v.id); preserve("vehicle",r["vehicle_id"],r); report["vehicle"]["inserted"]+=1
                drivers_by_vehicle={}
                for r in rows["driver"]: drivers_by_vehicle[r["assigned_vehicle_id"]]=r
                for r in rows["driver"]:
                    email=f"{r['driver_id'].lower()}@synthetic.govan.invalid"
                    if db.scalar(select(models.User.id).where(models.User.email==email)) is not None: raise ValueError(f"synthetic driver email collision: {email}")
                    u=models.User(name=r["synthetic_name"],email=email,hashed_password=synthetic_password_hash,role=models.UserRole.driver,is_active=True,organization_id=db.get(models.Vehicle,vehicles[r["assigned_vehicle_id"]]).organization_id,vehicle_id=vehicles[r["assigned_vehicle_id"]],is_synthetic=True)
                    db.add(u); db.flush(); users[r["driver_id"]]=u.id
                    db.add(models.DriverDatasetProfile(user_id=u.id,license_status=r["license_status"],availability_status=r["availability_status"],data_source=r["data_source"]))
                    map_record("driver",r["driver_id"],"users",u.id); preserve("driver",r["driver_id"],r); report["driver"]["inserted"]+=1

                for r in rows["route"]:
                    if r["assigned_vehicle_id"] not in vehicles: raise ValueError(f"route {r['route_id']} has missing vehicle")
                    v=db.get(models.Vehicle,vehicles[r["assigned_vehicle_id"]])
                    route=models.Route(name=f"{r['origin_area']} to {r['destination_area']}",pickup_time="",drop_time="",days_of_week=[],organization_id=v.organization_id,vehicle_id=v.id,is_synthetic=True)
                    db.add(route); db.flush(); routes[r["route_id"]]=route.id
                    db.add(models.RouteDatasetDetail(route_id=route.id,source_id=r["route_id"],origin_area=r["origin_area"],destination_area=r["destination_area"],origin_latitude=float(r["origin_latitude"]),origin_longitude=float(r["origin_longitude"]),destination_latitude=float(r["destination_latitude"]),destination_longitude=float(r["destination_longitude"]),distance_km=float(r["road_network_distance_km"]),estimated_duration_minutes=int(r["estimated_duration_minutes"]),geometry_wkt=r["route_geometry"],trip_class=r["trip_class"],route_status=r["route_status"],data_source=r["data_source"]))
                    map_record("route",r["route_id"],"routes",route.id); preserve("route",r["route_id"],r); report["route"]["inserted"]+=1
                stop_source={}
                for r in rows["stop"]:
                    if r["route_id"] not in routes: raise ValueError(f"stop {r['stop_id']} has missing route")
                    s=models.Stop(route_id=routes[r["route_id"]],name=r["stop_area"],lat=float(r["stop_latitude"]),lng=float(r["stop_longitude"]),sequence=int(r["stop_sequence"]))
                    db.add(s); db.flush(); stop_source[r["stop_id"]]=s.id
                    db.add(models.StopDatasetDetail(stop_id=s.id,source_id=r["stop_id"],estimated_arrival_time=r["estimated_arrival_time"],estimated_departure_time=r["estimated_departure_time"],simulated_boarding_count=int(r["boarding_count"]),simulated_dropoff_count=int(r["dropoff_count"]),data_source=r["data_source"]))
                    map_record("stop",r["stop_id"],"stops",s.id); preserve("stop",r["stop_id"],r); report["stop"]["inserted"]+=1

                # Students are passenger users with separate transport profiles and guardian links.
                for r in rows["student"]:
                    if r["school_id"] not in schools or r["assigned_route_id"] not in routes or r["assigned_vehicle_id"] not in vehicles or r["assigned_operator_id"] not in orgs: raise ValueError(f"student {r['student_id']} has unresolved required relationship")
                    source_route=next(x for x in rows["route"] if x["route_id"]==r["assigned_route_id"])
                    source_vehicle=next(x for x in rows["vehicle"] if x["vehicle_id"]==r["assigned_vehicle_id"])
                    if source_route["assigned_vehicle_id"]!=r["assigned_vehicle_id"] or source_vehicle["operator_id"]!=r["assigned_operator_id"]:
                        raise ValueError(f"student {r['student_id']} has mismatched assigned operator, vehicle, or route")
                    email=f"{r['student_id'].lower()}@synthetic.govan.invalid"
                    if db.scalar(select(models.User.id).where(models.User.email==email)) is not None: raise ValueError(f"synthetic student email collision: {email}")
                    u=models.User(name=f"Synthetic Student {r['student_id']}",email=email,hashed_password=synthetic_password_hash,role=models.UserRole.passenger,is_active=True,organization_id=orgs[r["assigned_operator_id"]],is_synthetic=True)
                    db.add(u); db.flush(); users[r["student_id"]]=u.id
                    db.add(models.StudentTransportProfile(user_id=u.id,school_id=schools[r["school_id"]],pickup_latitude=float(r["pickup_latitude"]),pickup_longitude=float(r["pickup_longitude"]),pickup_area=r["pickup_area"],destination_latitude=float(r["destination_latitude"]),destination_longitude=float(r["destination_longitude"]),destination_area=r["destination_area"],preferred_pickup_time=r["preferred_pickup_time"],preferred_dropoff_time=r["preferred_dropoff_time"],student_status=r["student_status"],assigned_operator_id=orgs[r["assigned_operator_id"]],assigned_vehicle_id=vehicles[r["assigned_vehicle_id"]],assigned_route_id=routes[r["assigned_route_id"]],is_synthetic=True))
                    if r["parent_id"] not in users: raise ValueError(f"student {r['student_id']} has missing parent")
                    db.add(models.GuardianLink(guardian_id=users[r["parent_id"]],passenger_id=u.id,relationship_label="guardian",is_synthetic=True))
                    map_record("student",r["student_id"],"users",u.id); preserve("student",r["student_id"],r); report["student"]["inserted"]+=1

                trip_dates={}
                for r in rows["trip"]:
                    if r["route_id"] not in routes or r["vehicle_id"] not in vehicles: raise ValueError(f"trip {r['trip_id']} has missing route/vehicle")
                    source_route=next(x for x in rows["route"] if x["route_id"]==r["route_id"])
                    if source_route["assigned_vehicle_id"]!=r["vehicle_id"]:
                        raise ValueError(f"trip {r['trip_id']} vehicle does not match its route")
                    route=db.get(models.Route,routes[r["route_id"]]); driver_id=next((users[d["driver_id"]] for d in rows["driver"] if d["assigned_vehicle_id"]==r["vehicle_id"]),None)
                    if driver_id is None: raise ValueError(f"trip {r['trip_id']} has no mapped driver")
                    trip=models.Trip(route_id=route.id,driver_id=driver_id,status="scheduled",created_at=dt(r["scheduled_start_time"]),started_at=None,ended_at=None,is_simulated=True)
                    db.add(trip); db.flush(); trips[r["trip_id"]]=trip.id
                    trip_dates[r["trip_id"]]=r
                    db.add(models.TripDatasetDetail(trip_id=trip.id,source_id=r["trip_id"],scheduled_start_at=dt(r["scheduled_start_time"]),simulated_actual_start_at=dt(r["actual_simulated_start_time"]),simulated_actual_arrival_at=dt(r["actual_simulated_arrival_time"]),data_source=r["data_source"]))
                    map_record("trip",r["trip_id"],"trips",trip.id); preserve("trip",r["trip_id"],r); report["trip"]["inserted"]+=1

                labels={r["trip_id"]:r for r in rows["label"]}
                for r in rows["label"]:
                    if r["trip_id"] not in trips: raise ValueError(f"trip label has missing trip {r['trip_id']}")
                    label=models.TripLabel(trip_id=trips[r["trip_id"]],scheduled_start_at=dt(r["scheduled_start_time"]),simulated_actual_start_at=dt(r["actual_simulated_start_time"]),scheduled_arrival_at=dt(r["scheduled_arrival_time"]),simulated_actual_arrival_at=dt(r["actual_simulated_arrival_time"]),duration_minutes=float(r["actual_simulated_duration_minutes"]),route_distance_km=float(r["route_distance_km"]),delay_minutes=float(r["delay_minutes"]),peak_period=r["peak_period"].lower()=="true",day_of_week=r["day_of_week"],data_source=r["data_source"])
                    db.add(label); db.flush(); map_record("label",r["trip_id"],"trip_labels",label.id); preserve("label",r["trip_id"],r); report["label"]["inserted"]+=1

                gps_rows=rows["gps"]
                for start in range(0,len(gps_rows),batch_size):
                    batch=gps_rows[start:start+batch_size]
                    objs=[]
                    for offset,r in enumerate(batch):
                        if r["trip_id"] not in trips: raise ValueError(f"GPS row references missing trip {r['trip_id']}")
                        trip_source = trip_dates[r["trip_id"]]
                        if r["vehicle_id"] != trip_source["vehicle_id"] or r["route_id"] != trip_source["route_id"]:
                            raise ValueError(f"GPS row for trip {r['trip_id']} has mismatched vehicle or route")
                        loc=models.TripLocation(trip_id=trips[r["trip_id"]],lat=float(r["latitude"]),lng=float(r["longitude"]),recorded_at=dt(r["timestamp"]),speed_kmh=float(r["speed_kmh"]),heading=float(r["heading"]),road_segment_id=r["road_segment_id"],distance_remaining_km=float(r["distance_remaining_km"]),is_simulated=True)
                        objs.append(loc)
                    db.add_all(objs); db.flush()
                    for offset,(loc,r) in enumerate(zip(objs,batch)):
                        sid=f"{r['trip_id']}:{r['timestamp']}:{start+offset}"
                        map_record("gps",sid,"trip_locations",loc.id); preserve("gps",sid,r)
                    report["gps"]["inserted"]+=len(batch)

                # No row has a defensible trip/service date, so even source
                # approved/confirmed rows remain unallocated pending requests.
                # Preserve the exact dataset status in source_status and raw JSON.
                status_map={"requested":"pending","approved":"pending","confirmed":"pending","rejected":"rejected","cancelled":"cancelled","completed":"completed"}
                for r in rows["booking"]:
                    if any(r[k] not in m for k,m in [("parent_id",users),("student_id",users),("route_id",routes)]): raise ValueError(f"booking {r['booking_id']} has unresolved parent/student/route")
                    student_source=next((student_row for student_row in rows["student"] if student_row["student_id"]==r["student_id"]),None)
                    if student_source is None or student_source["parent_id"]!=r["parent_id"]:
                        raise ValueError(f"booking {r['booking_id']} parent does not match its student guardian")
                    route_source=next((route_row for route_row in rows["route"] if route_row["route_id"]==r["route_id"]),None)
                    if route_source is None or route_source["assigned_vehicle_id"]!=r["vehicle_id"]:
                        raise ValueError(f"booking {r['booking_id']} has a vehicle that does not match its route")
                    vehicle_source=next((vehicle_row for vehicle_row in rows["vehicle"] if vehicle_row["vehicle_id"]==r["vehicle_id"]),None)
                    if vehicle_source is None or vehicle_source["operator_id"]!=r["operator_id"]:
                        raise ValueError(f"booking {r['booking_id']} has an operator that does not match its vehicle")
                    if r["booking_status"] not in status_map: raise ValueError(f"booking {r['booking_id']} has unknown status {r['booking_status']}")
                    booking=models.Booking(passenger_id=users[r["student_id"]],requested_by_user_id=users[r["parent_id"]],route_id=routes[r["route_id"]],boarding_stop_id=None,dropoff_stop_id=None,status=status_map[r["booking_status"]],created_at=dt(r["booking_timestamp"]),trip_id=None,service_date=None,schedule_time=r["requested_schedule"],requested_pickup=r["requested_pickup"],requested_dropoff=r["requested_dropoff"],source_status=r["booking_status"],synthetic_fare=float(r["monthly_fare"]),is_synthetic=True,decision_at=dt(r["confirmation_timestamp"]))
                    db.add(booking); db.flush(); map_record("booking",r["booking_id"],"bookings",booking.id); preserve("booking",r["booking_id"],r); report["booking"]["inserted"]+=1

                # Preserve each source row as JSON, including fields mapped to derived/core columns.
                for entity, items in rows.items():
                    if entity in {"school","operator","parent","student","vehicle","driver","route","stop","trip","gps","label","booking"}:
                        continue
                    for idx,r in enumerate(items):
                        key=r.get("trip_id") or f"row-{idx}"
                        preserve(entity,key,r)
                db.flush()
                result = {"status":"dry_run_rolled_back" if dry_run else "imported","entities":report,"maps":len(maps),"batch_size":batch_size}
                if dry_run:
                    raise _RollbackDryRun(result)
        return result
    except _RollbackDryRun as dry:
        return dry.result
    finally:
        engine.dispose()


class _RollbackDryRun(Exception):
    def __init__(self, result):
        self.result = result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database",type=Path,required=True)
    parser.add_argument("--dry-run",action="store_true")
    parser.add_argument("--batch-size",type=int,default=2000)
    args=parser.parse_args()
    if args.batch_size<1: parser.error("--batch-size must be positive")
    try: result=import_dataset(args.database,args.dry_run,args.batch_size)
    except Exception as exc:
        print(f"IMPORT FAILED (transaction rolled back): {type(exc).__name__}: {exc}",file=sys.stderr); return 1
    print(json.dumps(result,indent=2)); return 0


if __name__=="__main__": raise SystemExit(main())
