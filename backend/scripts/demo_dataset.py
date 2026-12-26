"""Initialize, verify, or reset a private, synthetic GoVan demo database."""
from __future__ import annotations
import argparse, json, os, secrets, shutil, sqlite3, subprocess, sys, uuid
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
SOURCE = BACKEND / "govan.db"
PRIVATE = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / "GoVan" / "demo-database"
DATABASE = PRIVATE / "govan-demo.sqlite"
CREDENTIALS = PRIVATE / "credentials.json"
DEMO_SUPERADMIN_EMAIL = "aimal.govan@gmail.com"
DEMO_SUPERADMIN_PASSWORD = "Aimal#govan2"
ORG_DEFS = [
    ("Lahore Student Mobility North Demo", "school", "demo-north@example.com", "Johar Town; Wapda Town; Faisal Town"),
    ("Lahore Student Mobility South Demo", "school", "demo-south@example.com", "Township; Model Town; Garden Town"),
]
AREAS = [
    ("Johar Town", 31.4697, 74.2728), ("Wapda Town", 31.4369, 74.2700),
    ("Model Town", 31.4820, 74.3235), ("Township", 31.4860, 74.3030),
    ("Faisal Town", 31.4967, 74.3150), ("Garden Town", 31.5140, 74.3260),
    ("Garden Town Link Road", 31.5070, 74.3290), ("Johar Town Expo Center", 31.4691, 74.2660),
]
SCHOOLS = [("Lahore Learning Campus North (Demo)",31.4691,74.2670),("Lahore Learning Campus South (Demo)",31.4828,74.3201)]
STUDENT_NAMES = ["Areeba Khan","Hassan Malik","Zoya Ahmed","Rayyan Ali","Maham Raza","Ibrahim Shah","Hania Siddiqui","Daniyal Qureshi","Mishal Tariq","Arham Hussain","Eshal Noor","Ayan Butt","Ayesha Iqbal","Rohan Aslam","Sana Farooq","Hamza Javed","Laiba Sheikh","Saad Mirza","Alina Akhtar","Bilal Mahmood","Anaya Chaudhry","Huzaifa Yousaf","Maira Khalid","Umar Zaman","Mehak Abbas","Taha Nawaz","Fatima Saleem","Adeel Rehman","Saira Nadeem","Aliyan Bashir","Noor Fatima","Junaid Khan","Inaya Rauf","Mustafa Nisar","Hoorain Azam","Shayan Latif","Eman Younis","Kashif Anwar","Rida Asghar","Farhan Siddiqui"]
GUARDIAN_NAMES = ["Ayesha Khan","Imran Malik","Sadia Ahmed","Faisal Ali","Nadia Raza","Usman Shah","Maryam Siddiqui","Kamran Qureshi","Sana Tariq","Bilal Hussain","Hira Noor","Tariq Butt","Nimra Iqbal","Adnan Aslam","Farah Javed","Naveed Sheikh","Rabia Mirza","Omar Akhtar","Amna Chaudhry","Rashid Yousaf","Saira Khalid","Salman Zaman","Uzma Abbas","Javed Nawaz","Shazia Saleem","Khalid Rehman","Noreen Nadeem","Arif Bashir","Saima Rauf","Shahzad Nisar","Mehwish Azam","Zubair Latif","Sadia Younis","Fahad Anwar","Kiran Asghar","Mansoor Khan","Rukhsana Malik","Waqas Ahmed","Tehmina Ali"]
DRIVER_NAMES = ["Usman Khalid","Sajid Akram","Nadeem Iqbal","Fahad Rauf","Salman Javed","Rashid Latif","Muneeb Aslam","Arslan Shah","Bilal Raza","Kamran Saleem"]
PASSWORDS = {}
NOW = datetime.now(timezone.utc)

def make_clone(reset=False):
    PRIVATE.mkdir(parents=True, exist_ok=True)
    PRIVATE.resolve().relative_to((Path(os.environ.get("LOCALAPPDATA", Path.home()/"AppData/Local"))/"GoVan").resolve())
    if reset or not DATABASE.exists():
        if not SOURCE.is_file(): raise SystemExit(f"Source database not found: {SOURCE}")
        tmp = DATABASE.with_suffix(".new.sqlite")
        if tmp.exists(): tmp.unlink()
        src=sqlite3.connect(f"file:{SOURCE.as_posix()}?mode=ro",uri=True)
        dst=sqlite3.connect(tmp)
        try: src.backup(dst)
        finally: src.close(); dst.close()
        check=sqlite3.connect(f"file:{tmp.as_posix()}?mode=ro",uri=True)
        try:
            if check.execute("PRAGMA integrity_check").fetchone()[0] != "ok": raise SystemExit("Fresh database clone failed integrity check")
        finally: check.close()
        os.replace(tmp,DATABASE)
    with sqlite3.connect(f"file:{DATABASE.as_posix()}?mode=ro",uri=True) as d:
        revision=d.execute("select version_num from alembic_version").fetchone()[0]
    os.environ["DATABASE_URL"]="sqlite:///"+DATABASE.as_posix()
    os.environ["GOVAN_ENV"]="development"
    os.environ["GOVAN_AUTO_CREATE_SCHEMA"]="0"
    os.chdir(BACKEND)
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    cfg=Config(str(BACKEND/"alembic.ini")); cfg.set_main_option("sqlalchemy.url",os.environ["DATABASE_URL"])
    head=ScriptDirectory.from_config(cfg).get_current_head()
    if revision != head:
        # Upgrade only the isolated demo clone. Never point Alembic at the
        # repository's source database, which remains a read-only clone source.
        from alembic import command
        command.upgrade(cfg,"head")
        with sqlite3.connect(f"file:{DATABASE.as_posix()}?mode=ro",uri=True) as d:
            revision=d.execute("select version_num from alembic_version").fetchone()[0]
        if revision != head:
            raise SystemExit(f"Demo clone migration stopped at {revision}; expected {head}.")
    global models, hash_password, SessionLocal
    from app import models
    from app.auth import hash_password
    from app.database import SessionLocal
    return revision

def load_credentials():
    global PASSWORDS
    if CREDENTIALS.exists():
        try: PASSWORDS=json.loads(CREDENTIALS.read_text(encoding="utf-8")).get("accounts",{})
        except Exception: PASSWORDS={}
    def save():
        payload={"warning":"Synthetic local-only demo credentials. Never publish or commit this file.","accounts":PASSWORDS}
        tmp=CREDENTIALS.with_suffix(".new")
        tmp.write_text(json.dumps(payload,indent=2),encoding="utf-8")
        os.replace(tmp,CREDENTIALS)
        selected=[
            ("Super Admin",DEMO_SUPERADMIN_EMAIL),
            ("Organization Admin","demo.admin.north@govan.test"),
            ("Fleet Manager North","demo.manager.north@govan.test"),
            ("Fleet Manager South","demo.manager.south@govan.test"),
            ("Independent Driver","demo.driver01@govan.test"),
            ("Driver with incoming requests","demo.driver03@govan.test"),
            ("Parent/Guardian","demo.guardian01@govan.test"),
            ("Student","demo.student01@govan.test"),
        ]
        lines=["GoVan LOCAL SYNTHETIC DEMO ACCOUNTS","Do not share or commit this file.",""]
        for label,email in selected:
            account=PASSWORDS.get(email)
            password=account.get("password") if isinstance(account,dict) else account
            if password:
                lines.extend([label,f"Email: {email}",f"Password: {password}",""])
        (PRIVATE/"DEMO_LOGIN.txt").write_text("\n".join(lines),encoding="utf-8")
    return save

def credential(email,role,org):
    saved=PASSWORDS.get(email)
    pw=saved.get("password") if isinstance(saved,dict) else saved
    if email == DEMO_SUPERADMIN_EMAIL:
        pw = DEMO_SUPERADMIN_PASSWORD
    elif not pw:
        pw=secrets.token_urlsafe(24)
    PASSWORDS[email]={"role":role,"organization":org,"password":pw}
    return pw

def user(db,name,email,role,org=None,phone=None,license_number=None,verified=False):
    row=db.query(models.User).filter_by(email=email).first()
    pw=credential(email,role.value if hasattr(role,"value") else str(role),org.name if org else None)
    if row and not row.is_synthetic:
        raise RuntimeError(f"Refusing to modify non-synthetic account {email}")
    if not row:
        row=models.User(name=name,email=email,hashed_password=hash_password(pw),role=role,is_active=True,is_synthetic=True,organization=org,phone=phone,license_number=license_number)
        db.add(row); db.flush()
    else:
        row.name=name; row.role=role; row.is_active=True; row.is_synthetic=True
        row.organization=org; row.phone=phone; row.license_number=license_number
        row.hashed_password=hash_password(pw)
    return row

def get_or_create(db,cls,filters,**values):
    row=db.query(cls).filter_by(**filters).first()
    if not row:
        row=cls(**values); db.add(row); db.flush()
    return row

def ensure_schema():
    with sqlite3.connect(DATABASE) as c:
        if c.execute("PRAGMA integrity_check").fetchone()[0]!="ok": raise RuntimeError("Demo DB integrity check failed")
        fk=c.execute("PRAGMA foreign_key_check").fetchall()
        if fk: raise RuntimeError(f"Demo DB has foreign-key violations: {len(fk)}")

def seed():
    save_credentials=load_credentials()
    db=SessionLocal()
    try:
        orgs=[]
        for name,kind,email,areas in ORG_DEFS:
            org=db.query(models.Organization).filter_by(name=name).first()
            if org and not org.is_synthetic: raise RuntimeError("Organization name already belongs to a non-synthetic row")
            if not org:
                org=models.Organization(name=name,type=models.OrganizationType(kind),contact_email=email,is_synthetic=True,verification_status="approved",service_areas_text=areas,subscription_plan="demo")
                db.add(org);db.flush()
            else:
                org.contact_email=email;org.is_synthetic=True;org.is_active=True;org.verification_status="approved";org.service_areas_text=areas
            orgs.append(org)
        north,south=orgs
        superadmin=user(db,"Aimal GoVan Super Admin",DEMO_SUPERADMIN_EMAIL,models.UserRole.super_admin)
        managers=[
            user(db,"Demo Organization Admin","demo.admin.north@govan.test",models.UserRole.organization_admin,north),
            user(db,"Demo Fleet Manager","demo.manager.south@govan.test",models.UserRole.fleet_manager,south),
        ]
        # Reuse existing source records as-is. Add only the 10 drivers needed to reach 15 total.
        drivers=[]; indie=[]; enterprise=[]
        for i in range(10):
            independent=i<5
            org=None if independent else (north if i<8 else south)
            d=user(db,DRIVER_NAMES[i],f"demo.driver{i+1:02d}@govan.test",models.UserRole.driver,org,f"+92 300 555{1000+i:04d}",f"DEMO-LIC-{i+1:03d}")
            d.license_expiry=date.today()+timedelta(days=365)
            drivers.append(d); (indie if independent else enterprise).append(d)
        db.flush()
        # Five independent driver vehicles and three organization vehicles bring total fleet to 12.
        vehicles=[]
        for i,d in enumerate(indie):
            v=get_or_create(db,models.Vehicle,{"plate_number":f"DEMO-LHR-I{i+1:02d}"},plate_number=f"DEMO-LHR-I{i+1:02d}",model=("Toyota Hiace","Suzuki APV","Honda BR-V","Suzuki Every","Toyota Noah")[i],vehicle_type="van",fuel_type="petrol",ownership_type="independent",capacity=12+(i%3),odometer_km=45000+1600*i,insurance_expiry=date.today()+timedelta(days=180),fitness_expiry=date.today()+timedelta(days=120),permit_expiry=date.today()+timedelta(days=150),next_service_due=date.today()+timedelta(days=40),status="active",organization_id=None,owner_user_id=d.id,is_synthetic=True)
            d.vehicle_id=v.id;vehicles.append(v)
        org_vehicles=[]
        for j,(org,count) in enumerate(((north,2),(south,1))):
            for k in range(count):
                idx=len(org_vehicles)
                v=get_or_create(db,models.Vehicle,{"plate_number":f"DEMO-LHR-E{idx+1:02d}"},plate_number=f"DEMO-LHR-E{idx+1:02d}",model=("Toyota Coaster","Isuzu Journey","Toyota Hiace")[idx],vehicle_type="bus" if idx==0 else "van",fuel_type="diesel",ownership_type="internal",capacity=22 if idx==0 else 14,odometer_km=90000+2500*idx,insurance_expiry=date.today()+timedelta(days=160),fitness_expiry=date.today()+timedelta(days=100),permit_expiry=date.today()+timedelta(days=130),next_service_due=date.today()+timedelta(days=50),status="active",organization_id=org.id,owner_user_id=None,is_synthetic=True)
                org_vehicles.append(v);vehicles.append(v)
        for i,d in enumerate(enterprise):
            v=org_vehicles[i%len(org_vehicles)];d.vehicle_id=v.id
        db.flush()
        reviewer=superadmin
        for i,d in enumerate(drivers):
            profile=db.get(models.DriverVerificationProfile,d.id)
            status="verified" if i<8 else "pending_review"
            if not profile:
                profile=models.DriverVerificationProfile(user_id=d.id,status=status,email_verified_at=NOW,service_area=AREAS[i%len(AREAS)][0],submitted_at=NOW-timedelta(days=3),reviewed_at=NOW-timedelta(days=1) if status=="verified" else None,reviewed_by_id=reviewer.id if status=="verified" else None,identity_checked=status=="verified",license_checked=status=="verified",vehicle_checked=status=="verified")
                db.add(profile)
            else:
                profile.status=status;profile.email_verified_at=NOW;profile.service_area=AREAS[i%len(AREAS)][0]
            if d in enterprise:
                org=d.organization
                mem=get_or_create(db,models.OrganizationDriverMembership,{"organization_id":org.id,"driver_user_id":d.id},organization_id=org.id,driver_user_id=d.id,invited_by_id=(managers[0].id if org.id==north.id else managers[1].id),status="active",can_view_assigned_work=True,can_manage_vehicles=False,decided_at=NOW,updated_at=NOW)
                mem.status="active";mem.can_view_assigned_work=True;mem.can_manage_vehicles=False
        # One independent driver has an outstanding invitation; it does not grant access until accepted.
        invited=indie[-1]
        get_or_create(db,models.OrganizationDriverMembership,{"organization_id":north.id,"driver_user_id":invited.id},organization_id=north.id,driver_user_id=invited.id,invited_by_id=managers[0].id,status="invited",can_view_assigned_work=False,can_manage_vehicles=False)
        schools=[]
        for i,org in enumerate(orgs):
            # Source databases can already contain schools using the old global
            # govan-demo-school-N identifiers. Keep these IDs unique per seeded
            # organization so initialization also works on a populated clone.
            school=get_or_create(db,models.School,{"organization_id":org.id},organization_id=org.id,source_id=f"govan-local-demo-{org.id}-school-{i+1}",name=SCHOOLS[i][0],area=("Johar Town" if i==0 else "Model Town"),latitude=SCHOOLS[i][1],longitude=SCHOOLS[i][2],data_source="synthetic-demo",is_synthetic=True)
            schools.append(school)
        # Seven demo routes plus the three source routes make ten. Stops are public locality anchors.
        route_defs=[(north,0),(north,1),(north,2),(north,3),(south,4),(south,5),(south,6)]
        routes=[]; route_vehicles=[]
        for idx,(org,area_idx) in enumerate(route_defs):
            area=AREAS[area_idx%len(AREAS)]
            vehicle=org_vehicles[0 if org.id==north.id else 2]
            if org.id==north.id and idx%2: vehicle=org_vehicles[1]
            route=get_or_create(db,models.Route,{"name":f"Demo {org.name.split()[-2]} Route {idx+1:02d}"},name=f"Demo {org.name.split()[-2]} Route {idx+1:02d}",pickup_time=f"{7+(idx%2):02d}:{(idx*5)%60:02d}",drop_time=f"{8+(idx%2):02d}:{(idx*5)%60:02d}",days_of_week=[0,1,2,3,4],valid_from=date.today(),is_synthetic=True,organization_id=org.id,vehicle_id=vehicle.id)
            routes.append(route);route_vehicles.append(vehicle)
            if not route.stops:
                for seq,area_row in enumerate([AREAS[(area_idx+j)%len(AREAS)] for j in range(4)]):
                    db.add(models.Stop(route_id=route.id,name=area_row[0]+" pickup",lat=area_row[1],lng=area_row[2],sequence=seq))
                db.add(models.Stop(route_id=route.id,name=SCHOOLS[0 if org.id==north.id else 1][0],lat=SCHOOLS[0 if org.id==north.id else 1][1],lng=SCHOOLS[0 if org.id==north.id else 1][2],sequence=4))
        db.flush()
        # Forty new students keep existing accounts untouched; every guardian link is explicit.
        students=[]; guardians=[]
        for i in range(39):
            g=user(db,GUARDIAN_NAMES[i],f"demo.guardian{i+1:02d}@govan.test",models.UserRole.guardian,phone=f"+92 300 556{i+1:04d}")
            guardians.append(g)
        for i,name in enumerate(STUDENT_NAMES):
            org=north if i<20 else south
            s=user(db,name,f"demo.student{i+1:02d}@govan.test",models.UserRole.passenger,org)
            students.append(s)
        db.flush()
        primary_guardians=[]
        for i,s in enumerate(students):
            g=guardians[min(i,38)]
            if i==39: g=guardians[0]
            primary_guardians.append(g)
            if not db.query(models.GuardianLink).filter_by(guardian_id=g.id,passenger_id=s.id).first():
                db.add(models.GuardianLink(guardian_id=g.id,passenger_id=s.id,relationship_label="parent",is_synthetic=True))
        for i in range(9):
            if not db.query(models.GuardianLink).filter_by(guardian_id=guardians[30+i].id,passenger_id=students[i].id).first():
                db.add(models.GuardianLink(guardian_id=guardians[30+i].id,passenger_id=students[i].id,relationship_label="guardian",is_synthetic=True))
        for i,g in enumerate(guardians):
            a=AREAS[i%len(AREAS)];school=SCHOOLS[0 if i%2==0 else 1]
            get_or_create(db,models.ParentTransportProfile,{"user_id":g.id},user_id=g.id,preferred_pickup_area=a[0],preferred_pickup_lat=a[1],preferred_pickup_lng=a[2],preferred_dropoff_area=school[0],preferred_dropoff_lat=school[1],preferred_dropoff_lng=school[2],preferred_time=f"{7+i%2:02d}:15",booking_status="active",notification_preference="all")
        for i,s in enumerate(students):
            org_idx=0 if i<20 else 1; route=routes[i%4] if org_idx==0 else routes[4+(i%3)];vehicle=route.vehicle
            a=AREAS[i%len(AREAS)];school=SCHOOLS[org_idx]
            get_or_create(db,models.StudentTransportProfile,{"user_id":s.id},user_id=s.id,school_id=schools[org_idx].id,pickup_latitude=a[1],pickup_longitude=a[2],pickup_area=a[0],destination_latitude=school[1],destination_longitude=school[2],destination_area=school[0],preferred_pickup_time=f"{7+i%2:02d}:15",preferred_dropoff_time=f"{8+i%2:02d}:10",student_status="active",assigned_operator_id=orgs[org_idx].id,assigned_vehicle_id=vehicle.id,assigned_route_id=route.id,is_synthetic=True)
        db.flush()
        # Dynamic provider listings; no static frontend responses.
        listings=[]
        for i,d in enumerate(indie):
            v=vehicles[i];a=AREAS[i%len(AREAS)];dest=SCHOOLS[i%2]
            listing=get_or_create(db,models.ProviderServiceListing,{"owner_user_id":d.id,"title":f"{a[0]} to {dest[0]} — demo"},owner_user_id=d.id,organization_id=None,vehicle_id=v.id,title=f"{a[0]} to {dest[0]} — demo",pickup_area=a[0],destination_area=dest[0],distance_km=10.0+i*1.8,available_seats=8,service_days="Mon-Fri",departure_time=f"07:{i*5:02d}",return_time="15:30",monthly_fare=19000+i*2500,status="active")
            listings.append(listing)
        # Enterprise list and draft are organization-owned.
        for i,org in enumerate(orgs):
            v=org_vehicles[0 if i==0 else 2];a=AREAS[i]
            listing=get_or_create(db,models.ProviderServiceListing,{"organization_id":org.id,"title":f"{org.name} scheduled service"},owner_user_id=None,organization_id=org.id,vehicle_id=v.id,title=f"{org.name} scheduled service",pickup_area=a[0],destination_area=SCHOOLS[i][0],distance_km=14.5+i*3,available_seats=12,service_days="Mon-Fri",departure_time="07:10",return_time="15:40",monthly_fare=26000+i*4000,status="active")
            listings.append(listing)
        # Keep one unpublished listing for a live draft-to-published demo action.
        get_or_create(db,models.ProviderServiceListing,{"owner_user_id":indie[0].id,"title":"Demo draft listing"},owner_user_id=indie[0].id,organization_id=None,vehicle_id=vehicles[0].id,title="Demo draft listing",pickup_area="Faisal Town",destination_area=SCHOOLS[0][0],distance_km=9.5,available_seats=6,service_days="Mon-Fri",departure_time="07:35",return_time="15:10",monthly_fare=22000,status="draft")
        statuses=["accepted"]*20+["pending"]*10+["rejected"]*5+["cancelled"]*5
        for i,(s,g,st) in enumerate(zip(students,primary_guardians,statuses)):
            listing=listings[i%len(listings)]
            if not db.query(models.TransportArrangement).filter_by(passenger_id=s.id).first():
                db.add(models.TransportArrangement(listing_id=listing.id,guardian_id=g.id,passenger_id=s.id,pickup=AREAS[i%len(AREAS)][0],destination=listing.destination_area,start_date=date.today()+timedelta(days=i%7),status=st))
        db.flush()
        # Explicitly synthetic trips and GPS. The two active trips are simulated, never real tracking.
        enterprise_by_org={north.id:[d for d in enterprise if d.organization_id==north.id],south.id:[d for d in enterprise if d.organization_id==south.id]}
        trips=[]
        trip_statuses=["active","active","scheduled","scheduled","completed","completed","completed"]
        for idx,((org,_),route,status) in enumerate(zip(route_defs,routes,trip_statuses)):
            drivers_for=enterprise_by_org[org.id];driver=drivers_for[idx%len(drivers_for)]
            svc=date.today() if status!="completed" else date.today()-timedelta(days=idx+1)
            trip=db.query(models.Trip).filter_by(route_id=route.id,service_date=svc).first()
            if not trip:
                trip=models.Trip(route_id=route.id,driver_id=driver.id,service_date=svc,status=status,is_simulated=True)
                db.add(trip);db.flush()
            trips.append(trip);trip.status=status;trip.is_simulated=True
            stops=db.query(models.Stop).filter_by(route_id=route.id).order_by(models.Stop.sequence).all()
            if status=="active":
                trip.started_at=NOW-timedelta(minutes=24+idx*5);trip.last_lat=stops[min(1,len(stops)-1)].lat;trip.last_lng=stops[min(1,len(stops)-1)].lng;trip.last_accuracy=15;trip.last_location_at=NOW
                if not trip.locations:
                    for j in range(6):
                        a=stops[min(j//2,len(stops)-1)]
                        trip.locations.append(models.TripLocation(lat=a.lat+(j%2)*0.0008,lng=a.lng+(j%2)*0.0006,recorded_at=NOW-timedelta(minutes=10-j*2),speed_kmh=18+j*2,heading=45.0,is_simulated=True))
            elif status=="completed":
                trip.started_at=NOW-timedelta(days=idx+1,hours=2);trip.ended_at=trip.started_at+timedelta(minutes=74);trip.last_lat=stops[-1].lat;trip.last_lng=stops[-1].lng;trip.last_location_at=trip.ended_at
                if not trip.locations:
                    for j,stop in enumerate(stops):
                        trip.locations.append(models.TripLocation(lat=stop.lat,lng=stop.lng,recorded_at=trip.started_at+timedelta(minutes=j*12),speed_kmh=20,heading=80,is_simulated=True))
            for j,stop in enumerate(stops):
                if status=="completed" or (status=="active" and j<2):
                    exists=db.query(models.TripStopEvent).filter_by(trip_id=trip.id,stop_id=stop.id).first()
                    if not exists:
                        arrived=(trip.ended_at or NOW)-timedelta(minutes=(len(stops)-j)*12)
                        db.add(models.TripStopEvent(trip_id=trip.id,stop_id=stop.id,arrived_at=arrived,departed_at=arrived+timedelta(minutes=3)))
        db.flush()
        # Legacy dated manifest examples use passengers with no active recurring arrangement.
        free_students=students[30:40]
        completed=[x for x in trips if x.status=="completed"]
        scheduled=[x for x in trips if x.status=="scheduled"]
        for i,s in enumerate(free_students):
            trip=completed[i%len(completed)] if i<6 else scheduled[(i-6)%len(scheduled)]
            route=trip.route;stops=db.query(models.Stop).filter_by(route_id=route.id).order_by(models.Stop.sequence).all()
            if not db.query(models.Booking).filter_by(passenger_id=s.id,trip_id=trip.id).first():
                db.add(models.Booking(passenger_id=s.id,route_id=route.id,boarding_stop_id=stops[i%4].id,dropoff_stop_id=stops[-1].id,status="confirmed",requested_by_user_id=primary_guardians[30+i].id,trip_id=trip.id,service_date=trip.service_date,schedule_time=route.pickup_time,requested_pickup=stops[i%4].name,requested_dropoff=stops[-1].name,is_synthetic=True,synthetic_fare=22500,decision_at=NOW,approved_by_user_id=managers[0].id,completed_at=trip.ended_at if trip.status=="completed" else None))
        db.flush()
        # Real application tables, synthetic placeholders, no emails sent and no approval bypass.
        for idx,(name,status,verified) in enumerate([("Johar Town Academy Demo","pending",False),("Wapda Town Learning Centre Demo","pending",True),("Garden Town School Demo","rejected",True)]):
            ref=str(uuid.uuid5(uuid.NAMESPACE_URL,"govan:"+name))
            app=db.query(models.OrganizationApplication).filter_by(reference=ref).first()
            if not app:
                app=models.OrganizationApplication(reference=ref,organization_name=name,organization_type=models.OrganizationType.school,contact_person_name=GUARDIAN_NAMES[idx],contact_email=f"enrollment{idx+1}@example.com",contact_phone=f"+92 300 557{idx+1:04d}",city="Lahore",address=f"{AREAS[idx][0]}, Lahore",description="Synthetic application record for local workflow demonstration; no real organization.",status=status,submitted_at=NOW-timedelta(days=2))
                db.add(app);db.flush()
            app.contact_email=f"enrollment{idx+1}@example.com"
            if app.workflow_state is None:
                app.workflow_state=models.OrganizationApplicationWorkflow(application_id=app.id,email_verified_at=NOW-timedelta(days=1) if verified else None)
            if status=="rejected":
                app.reviewed_by_id=superadmin.id;app.reviewed_at=NOW-timedelta(hours=6);app.rejection_reason="Synthetic demo rejection scenario."
        # Notifications are local DB records only; no email/SMS dispatch.
        notify_users=[superadmin,*managers,*indie,*enterprise,*guardians[:6]]
        for i,u in enumerate(notify_users):
            trip=trips[i%len(trips)]
            key=f"govan-demo-seed:notification:{u.id}"
            if not db.query(models.Notification).filter_by(event_key=key).first():
                db.add(models.Notification(user_id=u.id,title="Synthetic demo update",message="This seeded local notification demonstrates the dashboard inbox.",event_type="demo_seed",trip_id=trip.id,event_key=key,created_at=NOW-timedelta(hours=i+1),read_at=NOW-timedelta(minutes=30) if i%2==0 else None))
        for i,trip in enumerate(trips[:3]):
            key="govan-demo-seed:sos:"+str(trip.id)
            if not db.query(models.EmergencyAlert).filter_by(trip_id=trip.id,raised_by_id=trip.driver_id).first():
                db.add(models.EmergencyAlert(raised_by_id=trip.driver_id,trip_id=trip.id,lat=trip.last_lat,lng=trip.last_lng,status="open" if i==0 else "resolved",created_at=NOW-timedelta(hours=i+1)))
        for i,v in enumerate(vehicles):
            if not db.query(models.MaintenanceRecord).filter_by(vehicle_id=v.id,title="Demo preventive inspection").first():
                db.add(models.MaintenanceRecord(vehicle_id=v.id,title="Demo preventive inspection",category="inspection",status="open" if i%3 else "completed",due_at=date.today()+timedelta(days=20+i),odometer_km=v.odometer_km,cost=12500+i*500,notes="Synthetic local demo record; not a real maintenance request."))
        db.commit()
        save_credentials()
    except Exception:
        db.rollback();raise
    finally: db.close()

def counts():
    with sqlite3.connect(f"file:{DATABASE.as_posix()}?mode=ro",uri=True) as c:
        result={}
        for table in ["organizations","users","vehicles","routes","stops","guardian_links","provider_service_listings","transport_arrangements","trips","trip_locations","trip_stop_events","bookings","notifications","emergency_alerts","maintenance_records","organization_applications","organization_driver_memberships","driver_verification_profiles","schools","parent_transport_profiles","student_transport_profiles"]:
            result[table]=c.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        result["roles"]=dict(c.execute("SELECT role,count(*) FROM users GROUP BY role"))
        result["active_listings"]=c.execute("select count(*) from provider_service_listings where status='active'").fetchone()[0]
        result["integrity"]=c.execute("PRAGMA integrity_check").fetchone()[0]
        result["foreign_key_violations"]=len(c.execute("PRAGMA foreign_key_check").fetchall())
        result["alembic_revision"]=c.execute("select version_num from alembic_version").fetchone()[0]
        return result

def main():
    parser=argparse.ArgumentParser()
    action=parser.add_mutually_exclusive_group()
    action.add_argument("--initialize",action="store_true",help="clone current SQLite if needed, then seed idempotently")
    action.add_argument("--verify",action="store_true",help="verify the private demo database only")
    action.add_argument("--reset",action="store_true",help="replace only the private demo clone from current original, then seed")
    args=parser.parse_args()
    if args.verify:
        if not DATABASE.exists(): raise SystemExit("Demo DB is absent; run --initialize")
    else:
        make_clone(reset=args.reset)
        seed()
    report=counts()
    print(json.dumps({"database":str(DATABASE),"credentials_file":str(CREDENTIALS),"records":report},indent=2))
    if report["integrity"]!="ok" or report["foreign_key_violations"]: raise SystemExit("Demo database integrity check failed")
if __name__=="__main__": main()
