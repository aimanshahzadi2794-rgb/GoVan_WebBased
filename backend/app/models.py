"""
ORM models for the GoVan MVP.

Kept intentionally small: enough entities to make every dashboard feature
actually work end-to-end, without dragging in every entity from the full
SRS (billing, CCTV, etc. are documented as later phases, not MVP).
"""
import enum
from datetime import date, datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Date, ForeignKey, Enum, Text, JSON, false,
    UniqueConstraint, Index, CheckConstraint, text,
)
from sqlalchemy.orm import relationship

from .database import Base


class UserRole(str, enum.Enum):
    super_admin = "super_admin"
    organization_admin = "organization_admin"
    fleet_manager = "fleet_manager"
    # Retained for old database rows only; the legacy role has no portal access.
    admin = "admin"
    driver = "driver"
    passenger = "passenger"
    guardian = "guardian"


class OrganizationType(str, enum.Enum):
    school = "school"
    college = "college"
    university = "university"
    office = "office"
    university_office = "university_office"
    company = "company"
    fleet_owner = "fleet_owner"
    other = "other"


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    type = Column(Enum(OrganizationType), nullable=False)
    contact_email = Column(String, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    is_synthetic = Column(Boolean, nullable=False, default=False, server_default=false())
    verification_status = Column(String, nullable=True)
    service_areas_text = Column(Text, nullable=True)
    subscription_plan = Column(String, nullable=True)

    users = relationship("User", back_populates="organization")
    vehicles = relationship("Vehicle", back_populates="organization")
    routes = relationship("Route", back_populates="organization")

    @property
    def service_areas(self):
        return [area.strip() for area in (self.service_areas_text or "").split(";") if area.strip()]


class OrganizationApplication(Base):
    __tablename__ = "organization_applications"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="organization_application_status",
        ),
        Index(
            "uq_pending_organization_application_identity",
            text("lower(organization_name)"),
            text("lower(contact_email)"),
            unique=True,
            sqlite_where=text("status = 'pending'"),
            postgresql_where=text("status = 'pending'"),
        ),
        Index("ix_organization_applications_status_submitted_at", "status", "submitted_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    reference = Column(String(36), nullable=False, unique=True, index=True)
    organization_name = Column(String(200), nullable=False)
    organization_type = Column(Enum(OrganizationType), nullable=False)
    contact_person_name = Column(String(160), nullable=False)
    contact_email = Column(String(320), nullable=False)
    contact_phone = Column(String(32), nullable=False)
    city = Column(String(120), nullable=False)
    address = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(16), nullable=False, default="pending", server_default="pending")
    submitted_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    rejection_reason = Column(Text, nullable=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)

    reviewed_by = relationship("User", foreign_keys=[reviewed_by_id])
    organization = relationship("Organization")
    workflow_state = relationship(
        "OrganizationApplicationWorkflow",
        uselist=False,
        cascade="all, delete-orphan",
        back_populates="application",
    )

    def _ensure_workflow_state(self):
        if self.workflow_state is None:
            self.workflow_state = OrganizationApplicationWorkflow()
        return self.workflow_state

    @property
    def email_verified_at(self):
        return self.workflow_state.email_verified_at if self.workflow_state else None

    @email_verified_at.setter
    def email_verified_at(self, value):
        self._ensure_workflow_state().email_verified_at = value

    @property
    def fleet_manager_id(self):
        return self.workflow_state.fleet_manager_id if self.workflow_state else None

    @fleet_manager_id.setter
    def fleet_manager_id(self, value):
        self._ensure_workflow_state().fleet_manager_id = value

    @property
    def provisioned_at(self):
        return self.workflow_state.provisioned_at if self.workflow_state else None

    @provisioned_at.setter
    def provisioned_at(self, value):
        self._ensure_workflow_state().provisioned_at = value

    @property
    def provisioned_by_id(self):
        return self.workflow_state.provisioned_by_id if self.workflow_state else None

    @provisioned_by_id.setter
    def provisioned_by_id(self, value):
        self._ensure_workflow_state().provisioned_by_id = value


class OrganizationApplicationWorkflow(Base):
    """Optional verification/provisioning state kept additive to the app row."""
    __tablename__ = "organization_application_workflows"
    __table_args__ = (
        Index("ix_organization_application_workflows_fleet_manager_id", "fleet_manager_id", unique=True),
        Index("ix_organization_application_workflows_provisioned_by_id", "provisioned_by_id"),
    )

    application_id = Column(
        Integer,
        ForeignKey("organization_applications.id", ondelete="CASCADE"),
        primary_key=True,
    )
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    fleet_manager_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    provisioned_at = Column(DateTime(timezone=True), nullable=True)
    provisioned_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    application = relationship("OrganizationApplication", back_populates="workflow_state")
    fleet_manager = relationship("User", foreign_keys=[fleet_manager_id])
    provisioned_by = relationship("User", foreign_keys=[provisioned_by_id])


class OrganizationApplicationToken(Base):
    __tablename__ = "organization_application_tokens"
    __table_args__ = (
        CheckConstraint(
            "purpose IN ('email_verification', 'applicant_status', 'fleet_manager_activation')",
            name="organization_application_token_purpose",
        ),
        CheckConstraint(
            "(purpose = 'fleet_manager_activation' AND user_id IS NOT NULL) OR "
            "(purpose != 'fleet_manager_activation' AND user_id IS NULL)",
            name="organization_application_token_target",
        ),
        Index("ix_org_application_tokens_app_purpose", "application_id", "purpose"),
    )

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(
        Integer,
        ForeignKey("organization_applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    purpose = Column(String(32), nullable=False)
    token_hash = Column(String(64), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    application = relationship("OrganizationApplication")
    user = relationship("User")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.passenger)
    is_active = Column(Boolean, nullable=False, default=True)
    is_synthetic = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    license_number = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    license_expiry = Column(Date, nullable=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    organization = relationship("Organization", back_populates="users")
    guardian_links = relationship(
        "GuardianLink",
        foreign_keys="GuardianLink.guardian_id",
        back_populates="guardian",
        cascade="all, delete-orphan",
    )
    passenger_links = relationship(
        "GuardianLink",
        foreign_keys="GuardianLink.passenger_id",
        back_populates="passenger",
        cascade="all, delete-orphan",
    )

    # A driver profile links back to the driver's own vehicle assignment.
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)
    vehicle = relationship("Vehicle", back_populates="driver_user", foreign_keys=[vehicle_id])
    password_reset_tokens = relationship(
        "PasswordResetToken",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    driver_dataset_profile = relationship("DriverDatasetProfile", back_populates="user", uselist=False)


class OrganizationMemberRequest(Base):
    __tablename__ = "organization_member_requests"
    __table_args__ = (
        CheckConstraint("role IN ('driver', 'passenger', 'guardian')", name="org_member_request_role"),
        CheckConstraint("status IN ('pending', 'approved', 'rejected')", name="org_member_request_status"),
        Index(
            "uq_pending_org_member_request_email",
            text("lower(email)"),
            unique=True,
            sqlite_where=text("status = 'pending'"),
            postgresql_where=text("status = 'pending'"),
        ),
        Index("ix_org_member_requests_organization_status", "organization_id", "status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False)
    email = Column(String(320), nullable=False)
    password_hash = Column(String, nullable=True)
    role = Column(String(24), nullable=False)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(16), nullable=False, default="pending", server_default="pending")
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    rejection_reason = Column(Text, nullable=True)

    organization = relationship("Organization")
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_id])


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String, nullable=False, unique=True, index=True)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="password_reset_tokens")


class GuardianLink(Base):
    __tablename__ = "guardian_links"
    __table_args__ = (
        # A guardian should only be linked once to a given passenger.
        UniqueConstraint("guardian_id", "passenger_id", name="uq_guardian_passenger"),
    )

    id = Column(Integer, primary_key=True, index=True)
    guardian_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    passenger_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    relationship_label = Column("relationship", String, nullable=False)
    is_synthetic = Column(Boolean, nullable=False, default=False, server_default=false())

    guardian = relationship("User", foreign_keys=[guardian_id], back_populates="guardian_links")
    passenger = relationship("User", foreign_keys=[passenger_id], back_populates="passenger_links")


class Vehicle(Base):
    __tablename__ = "vehicles"
    __table_args__ = (UniqueConstraint("plate_number", name="uq_vehicles_plate_number"),)

    id = Column(Integer, primary_key=True, index=True)
    plate_number = Column(String, nullable=False)
    model = Column(String, nullable=False)
    vehicle_type = Column(String, nullable=False, default="van")  # van | bus | car | truck
    fuel_type = Column(String, nullable=False, default="petrol")  # petrol | diesel | hybrid | electric
    ownership_type = Column(String, nullable=False, default="internal")  # internal | external
    capacity = Column(Integer, nullable=False, default=12)
    odometer_km = Column(Integer, nullable=False, default=0)
    insurance_expiry = Column(Date, nullable=True)
    fitness_expiry = Column(Date, nullable=True)
    permit_expiry = Column(Date, nullable=True)
    next_service_due = Column(Date, nullable=True)
    status = Column(String, default="active")  # active | inactive
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    owner_user_id = Column(Integer, nullable=True, index=True)
    is_synthetic = Column(Boolean, nullable=False, default=False, server_default=false())
    source_status = Column(String, nullable=True)
    source_available_seats = Column(Integer, nullable=True)
    organization = relationship("Organization", back_populates="vehicles")

    driver_user = relationship("User", back_populates="vehicle", foreign_keys="User.vehicle_id", uselist=False)
    routes = relationship("Route", back_populates="vehicle")
    maintenance_records = relationship("MaintenanceRecord", back_populates="vehicle")

    @staticmethod
    def _as_date(value):
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        try:
            return date.fromisoformat(str(value).split("T")[0])
        except ValueError:
            return None

    @property
    def compliance_status(self) -> str:
        """Fleet-ready status computed from fuel policy and critical dates."""
        today = datetime.now(timezone.utc).date()
        critical_dates = [self.insurance_expiry, self.fitness_expiry, self.permit_expiry]

        if (self.fuel_type or "").lower() == "cng":
            return "blocked"
        if any(d and d < today for d in (self._as_date(v) for v in critical_dates)):
            return "blocked"

        service_due = self._as_date(self.next_service_due)
        if service_due and service_due <= today:
            return "service_due"

        warning_dates = [self._as_date(v) for v in critical_dates]
        if any(d and 0 <= (d - today).days <= 30 for d in warning_dates):
            return "attention"
        if service_due and 0 <= (service_due - today).days <= 14:
            return "attention"

        return "compliant"


class Route(Base):
    __tablename__ = "routes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    stops = relationship("Stop", back_populates="route", order_by="Stop.sequence", cascade="all, delete-orphan")
    pickup_time = Column(String, default="")
    drop_time = Column(String, default="")
    days_of_week = Column(JSON, nullable=False, default=list)
    valid_from = Column(Date, nullable=True)
    valid_to = Column(Date, nullable=True)
    is_synthetic = Column(Boolean, nullable=False, default=False, server_default=false())
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    organization = relationship("Organization", back_populates="routes")

    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)
    vehicle = relationship("Vehicle", back_populates="routes")

    trips = relationship("Trip", back_populates="route")
    bookings = relationship("Booking", back_populates="route")
    dataset_detail = relationship("RouteDatasetDetail", back_populates="route", uselist=False)

class Stop(Base):
    __tablename__ = "stops"

    id = Column(Integer, primary_key=True, index=True)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    name = Column(String, nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    sequence = Column(Integer, nullable=False, default=0)  # order of the stop along the route

    route = relationship("Route", back_populates="stops")
    dataset_detail = relationship("StopDatasetDetail", back_populates="stop", uselist=False)

class Trip(Base):
    __tablename__ = "trips"
    __table_args__ = (Index("ix_trips_service_date_status", "service_date", "status"),)

    id = Column(Integer, primary_key=True, index=True)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    driver_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    # Calendar day for this concrete service run. Set at trip creation when
    # known, or atomically from the first approved booking.
    service_date = Column(Date, nullable=True)
    status = Column(String, default="scheduled")  # scheduled | active | completed
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)

    last_lat = Column(Float, nullable=True)
    last_lng = Column(Float, nullable=True)
    last_accuracy = Column(Float, nullable=True)
    last_location_at = Column(DateTime, nullable=True)
    is_simulated = Column(Boolean, nullable=False, default=False, server_default=false())

    route = relationship("Route", back_populates="trips")
    driver = relationship("User")
    locations = relationship("TripLocation", back_populates="trip", cascade="all, delete-orphan")
    stop_events = relationship("TripStopEvent", back_populates="trip", cascade="all, delete-orphan")
    dataset_detail = relationship("TripDatasetDetail", back_populates="trip", uselist=False)
    label = relationship("TripLabel", back_populates="trip", uselist=False)


class TripLocation(Base):
    __tablename__ = "trip_locations"
    __table_args__ = (Index("ix_trip_locations_trip_recorded_id", "trip_id", "recorded_at", "id"),)

    id = Column(Integer, primary_key=True, index=True)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False, index=True)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    recorded_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    speed_kmh = Column(Float, nullable=True)
    heading = Column(Float, nullable=True)
    road_segment_id = Column(String, nullable=True)
    distance_remaining_km = Column(Float, nullable=True)
    is_simulated = Column(Boolean, nullable=False, default=False, server_default=false())

    trip = relationship("Trip", back_populates="locations")


class TripStopEvent(Base):
    __tablename__ = "trip_stop_events"

    id = Column(Integer, primary_key=True, index=True)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False, index=True)
    stop_id = Column(Integer, ForeignKey("stops.id", ondelete="SET NULL"), nullable=True, index=True)
    arrived_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    departed_at = Column(DateTime, nullable=True)

    trip = relationship("Trip", back_populates="stop_events")
    stop = relationship("Stop")

    @property
    def dwell_seconds(self):
        if self.departed_at is None:
            return None
        return int((self.departed_at - self.arrived_at).total_seconds())

    @property
    def long_stop(self):
        dwell_seconds = self.dwell_seconds
        return dwell_seconds is not None and dwell_seconds > 300


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        Index("ix_bookings_passenger_status", "passenger_id", "status"),
        Index("ix_bookings_route_status", "route_id", "status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    passenger_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    boarding_stop_id = Column(Integer, ForeignKey("stops.id", ondelete="SET NULL"), nullable=True)
    dropoff_stop_id = Column(Integer, ForeignKey("stops.id", ondelete="SET NULL"), nullable=True)
    status = Column(String, default="confirmed")  # confirmed | cancelled
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    requested_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    trip_id = Column(Integer, ForeignKey("trips.id", ondelete="SET NULL"), nullable=True, index=True)
    service_date = Column(Date, nullable=True)
    schedule_time = Column(String, nullable=True)
    requested_pickup = Column(String, nullable=True)
    requested_dropoff = Column(String, nullable=True)
    source_status = Column(String, nullable=True)
    synthetic_fare = Column(Float, nullable=True)
    is_synthetic = Column(Boolean, nullable=False, default=False, server_default=false())
    decision_at = Column(DateTime, nullable=True)
    approved_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    rejection_reason = Column(Text, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    passenger = relationship("User", foreign_keys=[passenger_id])
    requested_by = relationship("User", foreign_keys=[requested_by_user_id])
    approved_by = relationship("User", foreign_keys=[approved_by_user_id])
    trip = relationship("Trip", foreign_keys=[trip_id])
    route = relationship("Route", back_populates="bookings")
    boarding_stop = relationship("Stop", foreign_keys=[boarding_stop_id])
    dropoff_stop = relationship("Stop", foreign_keys=[dropoff_stop_id])


class DatasetImportMap(Base):
    __tablename__ = "dataset_import_map"
    __table_args__ = (UniqueConstraint("source_name", "source_entity", "source_id", name="uq_dataset_source_identity"),)
    id = Column(Integer, primary_key=True)
    source_name = Column(String, nullable=False)
    source_entity = Column(String, nullable=False)
    source_id = Column(String, nullable=False)
    target_table = Column(String, nullable=False)
    target_id = Column(Integer, nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class DatasetSourceRow(Base):
    __tablename__ = "dataset_source_rows"
    id = Column(Integer, primary_key=True)
    source_name = Column(String, nullable=False)
    source_entity = Column(String, nullable=False)
    source_id = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    data_source = Column(String, nullable=False)
    __table_args__ = (UniqueConstraint("source_name", "source_entity", "source_id", name="uq_dataset_raw_source_identity"),)


class School(Base):
    __tablename__ = "schools"
    id = Column(Integer, primary_key=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, unique=True)
    source_id = Column(String, nullable=False, unique=True)
    name = Column(String, nullable=False)
    area = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    data_source = Column(String, nullable=False)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    organization = relationship("Organization")
    student_profiles = relationship("StudentTransportProfile", back_populates="school")


class OrganizationServiceArea(Base):
    __tablename__ = "organization_service_areas"
    id = Column(Integer, primary_key=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    area = Column(String, nullable=False)
    __table_args__ = (UniqueConstraint("organization_id", "area", name="uq_organization_service_area"),)


class ParentTransportProfile(Base):
    __tablename__ = "parent_transport_profiles"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    preferred_pickup_area = Column(String, nullable=False)
    preferred_pickup_lat = Column(Float, nullable=False)
    preferred_pickup_lng = Column(Float, nullable=False)
    preferred_dropoff_area = Column(String, nullable=False)
    preferred_dropoff_lat = Column(Float, nullable=False)
    preferred_dropoff_lng = Column(Float, nullable=False)
    preferred_time = Column(String, nullable=False)
    booking_status = Column(String, nullable=False)
    notification_preference = Column(String, nullable=False)


class StudentTransportProfile(Base):
    __tablename__ = "student_transport_profiles"
    __table_args__ = (Index("ix_student_transport_profiles_operator_user", "assigned_operator_id", "user_id"),)
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    school_id = Column(Integer, ForeignKey("schools.id"), nullable=False, index=True)
    pickup_latitude = Column(Float, nullable=False)
    pickup_longitude = Column(Float, nullable=False)
    pickup_area = Column(String, nullable=False)
    destination_latitude = Column(Float, nullable=False)
    destination_longitude = Column(Float, nullable=False)
    destination_area = Column(String, nullable=False)
    preferred_pickup_time = Column(String, nullable=False)
    preferred_dropoff_time = Column(String, nullable=False)
    student_status = Column(String, nullable=False)
    assigned_operator_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    assigned_vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    assigned_route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    user = relationship("User")
    school = relationship("School", back_populates="student_profiles")
    assigned_operator = relationship("Organization", foreign_keys=[assigned_operator_id])
    assigned_vehicle = relationship("Vehicle", foreign_keys=[assigned_vehicle_id])
    assigned_route = relationship("Route", foreign_keys=[assigned_route_id])


class DriverDatasetProfile(Base):
    __tablename__ = "driver_dataset_profiles"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    license_status = Column(String, nullable=False)
    availability_status = Column(String, nullable=False)
    data_source = Column(String, nullable=False)
    user = relationship("User", back_populates="driver_dataset_profile")


class RouteDatasetDetail(Base):
    __tablename__ = "route_dataset_details"
    id = Column(Integer, primary_key=True)
    route_id = Column(Integer, ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, unique=True)
    source_id = Column(String, nullable=False, unique=True)
    origin_area = Column(String, nullable=False)
    destination_area = Column(String, nullable=False)
    origin_latitude = Column(Float, nullable=False)
    origin_longitude = Column(Float, nullable=False)
    destination_latitude = Column(Float, nullable=False)
    destination_longitude = Column(Float, nullable=False)
    distance_km = Column(Float, nullable=False)
    estimated_duration_minutes = Column(Integer, nullable=False)
    geometry_wkt = Column(Text, nullable=False)
    trip_class = Column(String, nullable=False)
    route_status = Column(String, nullable=False)
    data_source = Column(String, nullable=False)
    route = relationship("Route", back_populates="dataset_detail")


class StopDatasetDetail(Base):
    __tablename__ = "stop_dataset_details"
    id = Column(Integer, primary_key=True)
    stop_id = Column(Integer, ForeignKey("stops.id", ondelete="CASCADE"), nullable=False, unique=True)
    source_id = Column(String, nullable=False, unique=True)
    estimated_arrival_time = Column(String, nullable=False)
    estimated_departure_time = Column(String, nullable=False)
    simulated_boarding_count = Column(Integer, nullable=False)
    simulated_dropoff_count = Column(Integer, nullable=False)
    data_source = Column(String, nullable=False)
    stop = relationship("Stop", back_populates="dataset_detail")


class TripDatasetDetail(Base):
    __tablename__ = "trip_dataset_details"
    id = Column(Integer, primary_key=True)
    trip_id = Column(Integer, ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, unique=True)
    source_id = Column(String, nullable=False, unique=True)
    scheduled_start_at = Column(DateTime, nullable=False)
    simulated_actual_start_at = Column(DateTime, nullable=False)
    simulated_actual_arrival_at = Column(DateTime, nullable=False)
    data_source = Column(String, nullable=False)
    trip = relationship("Trip", back_populates="dataset_detail")


class TripLabel(Base):
    __tablename__ = "trip_labels"
    id = Column(Integer, primary_key=True)
    trip_id = Column(Integer, ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, unique=True)
    scheduled_start_at = Column(DateTime, nullable=False)
    simulated_actual_start_at = Column(DateTime, nullable=False)
    scheduled_arrival_at = Column(DateTime, nullable=False)
    simulated_actual_arrival_at = Column(DateTime, nullable=False)
    duration_minutes = Column(Float, nullable=False)
    route_distance_km = Column(Float, nullable=False)
    delay_minutes = Column(Float, nullable=False)
    peak_period = Column(Boolean, nullable=False)
    day_of_week = Column(String, nullable=False)
    data_source = Column(String, nullable=False)
    trip = relationship("Trip", back_populates="label")


class EmergencyAlert(Base):
    __tablename__ = "emergency_alerts"

    id = Column(Integer, primary_key=True, index=True)
    raised_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    status = Column(String, default="open")  # open | resolved
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    raised_by = relationship("User")
    trip = relationship("Trip")


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (UniqueConstraint("event_key", name="uq_notification_event_key"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    event_type = Column(String, nullable=False)
    trip_id = Column(Integer, ForeignKey("trips.id", ondelete="SET NULL"), nullable=True)
    alert_id = Column(Integer, ForeignKey("emergency_alerts.id", ondelete="SET NULL"), nullable=True)
    # Uniqueness is declared once in __table_args__ above.
    event_key = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    read_at = Column(DateTime, nullable=True)


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    title = Column(String, nullable=False)
    category = Column(String, default="service")  # service | inspection | defect | fuel
    status = Column(String, default="open")  # open | completed
    due_at = Column(Date, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    odometer_km = Column(Integer, nullable=True)
    cost = Column(Float, nullable=True)
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    vehicle = relationship("Vehicle", back_populates="maintenance_records")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String, nullable=False)
    entity_type = Column(String, nullable=False)
    entity_id = Column(Integer, nullable=True)
    details = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    actor = relationship("User")
    organization = relationship("Organization")


class DriverVerificationProfile(Base):
    """Independent driver onboarding state; kept separate from account activity."""
    __tablename__ = "driver_verification_profiles"
    __table_args__ = (CheckConstraint(
        "status IN ('email_pending', 'profile_incomplete', 'pending_review', 'verified', 'rejected', 'suspended')",
        name="driver_profile_status",
    ),)

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    status = Column(String(24), nullable=False, default="email_pending", server_default="email_pending")
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    service_area = Column(String(160), nullable=True)
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    review_reason = Column(Text, nullable=True)
    identity_checked = Column(Boolean, nullable=False, default=False, server_default=false())
    license_checked = Column(Boolean, nullable=False, default=False, server_default=false())
    vehicle_checked = Column(Boolean, nullable=False, default=False, server_default=false())
    user = relationship("User", foreign_keys=[user_id])
    reviewer = relationship("User", foreign_keys=[reviewed_by_id])


class DriverEmailVerificationToken(Base):
    __tablename__ = "driver_email_verification_tokens"
    __table_args__ = (Index("ix_driver_email_verification_tokens_token_hash", "token_hash", unique=True),)
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class OrganizationDriverMembership(Base):
    __tablename__ = "organization_driver_memberships"
    __table_args__ = (
        CheckConstraint("status IN ('invited', 'active', 'rejected', 'revoked')", name="org_driver_membership_status"),
        UniqueConstraint("organization_id", "driver_user_id", name="uq_org_driver_membership"),
        Index("ix_org_driver_membership_org_status", "organization_id", "status"),
    )
    id = Column(Integer, primary_key=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    driver_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    invited_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(16), nullable=False, default="invited", server_default="invited")
    can_view_assigned_work = Column(Boolean, nullable=False, default=False, server_default=false())
    can_manage_vehicles = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    decided_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class ProviderServiceListing(Base):
    __tablename__ = "provider_service_listings"
    __table_args__ = (
        CheckConstraint("(owner_user_id IS NOT NULL AND organization_id IS NULL) OR (owner_user_id IS NULL AND organization_id IS NOT NULL)", name="service_listing_single_owner"),
        CheckConstraint("status IN ('draft', 'active', 'inactive')", name="service_listing_status"),
        CheckConstraint("available_seats > 0", name="service_listing_positive_seats"),
        CheckConstraint("monthly_fare >= 0", name="service_listing_nonnegative_fare"),
        Index("ix_service_listings_org_status", "organization_id", "status"),
        Index("ix_service_listings_user_status", "owner_user_id", "status"),
    )
    id = Column(Integer, primary_key=True)
    owner_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(160), nullable=False)
    pickup_area = Column(String(160), nullable=False)
    destination_area = Column(String(160), nullable=False)
    distance_km = Column(Float, nullable=False)
    available_seats = Column(Integer, nullable=False)
    service_days = Column(String(64), nullable=False)
    departure_time = Column(String(5), nullable=False)
    return_time = Column(String(5), nullable=True)
    monthly_fare = Column(Float, nullable=False)
    status = Column(String(16), nullable=False, default="draft", server_default="draft")
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class TransportArrangement(Base):
    __tablename__ = "transport_arrangements"
    id = Column(Integer, primary_key=True)
    listing_id = Column(Integer, ForeignKey("provider_service_listings.id"), nullable=False, index=True)
    guardian_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    passenger_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    pickup = Column(String(160), nullable=False)
    destination = Column(String(160), nullable=False)
    start_date = Column(Date, nullable=False)
    status = Column(String(16), nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('pending','accepted','rejected','cancelled')", name="arrangement_status"),
        Index("uq_open_arrangement_child", "passenger_id", unique=True,
              sqlite_where=text("status IN ('pending','accepted')"),
              postgresql_where=text("status IN ('pending','accepted')")),
    )
