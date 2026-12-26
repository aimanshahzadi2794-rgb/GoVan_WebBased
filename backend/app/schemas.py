from datetime import date, datetime
from typing import List, Literal, Optional
import re
from pydantic import BaseModel, EmailStr, ConfigDict, Field, field_validator, model_validator

from .models import OrganizationType, UserRole


# ---------- Auth / Users ----------

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)
    # Manager roles are created by an authenticated administrator, never through
    # the public registration form.
    role: Literal["super_admin", "passenger", "driver", "guardian"] = "passenger"
    organization_id: Optional[int] = None


class AdminBootstrapCreate(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)
class OrganizationAdminSignup(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    email: EmailStr
    password: str = Field(min_length=8)
    organization_id: int = Field(gt=0)


class OrganizationSignupOptionOut(BaseModel):
    id: int
    name: str
    type: OrganizationType

    model_config = ConfigDict(from_attributes=True)


class OrganizationAdminSignupOut(BaseModel):
    message: str


class OrganizationMemberSignup(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(min_length=8)
    role: Literal["passenger", "guardian", "driver"] = "passenger"
    organization_id: int = Field(gt=0)


class OrganizationMemberRequestOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    organization_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AdminUserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)
    role: UserRole
    organization_id: Optional[int] = None


class UserUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    license_number: Optional[str] = None
    phone: Optional[str] = None
    license_expiry: Optional[date] = None
    organization_id: Optional[int] = None


class DriverProfileUpdate(BaseModel):
    phone: Optional[str] = None
    license_number: Optional[str] = None
    license_expiry: Optional[date] = None


class UserOut(BaseModel):
    id: int
    name: str
    # Read output must also represent non-routable .invalid synthetic identities.
    # Public registration/request schemas still validate real EmailStr inputs.
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime
    vehicle_id: Optional[int] = None
    license_number: Optional[str] = None
    phone: Optional[str] = None
    license_expiry: Optional[date] = None
    organization_id: Optional[int] = None
    is_synthetic: bool = False
    dataset_license_status: Optional[str] = None
    dataset_availability_status: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class GuardianLinkCreate(BaseModel):
    guardian_id: int
    relationship: str


class GuardianLinkOut(BaseModel):
    id: int
    guardian_id: int
    passenger_id: int
    relationship: str = Field(validation_alias="relationship_label")

    model_config = ConfigDict(from_attributes=True)


class GuardianPassengerOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    relationship: str


class SchoolOut(BaseModel):
    id: int
    name: str
    area: str
    latitude: float
    longitude: float
    is_synthetic: bool

    model_config = ConfigDict(from_attributes=True)


class SchoolPageOut(BaseModel):
    items: List[SchoolOut]
    total: int
    limit: int
    offset: int


class StudentTransportProfileOut(BaseModel):
    student_id: int
    student_name: str
    school: SchoolOut
    pickup_latitude: float
    pickup_longitude: float
    pickup_area: str
    destination_latitude: float
    destination_longitude: float
    destination_area: str
    preferred_pickup_time: str
    preferred_dropoff_time: str
    student_status: str
    assigned_operator_id: int
    assigned_operator_name: str
    assigned_vehicle_id: int
    assigned_vehicle_plate: str
    assigned_route_id: int
    assigned_route_name: str
    is_synthetic: bool


class StudentTransportProfilePageOut(BaseModel):
    items: List[StudentTransportProfileOut]
    total: int
    limit: int
    offset: int


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    password: str = Field(min_length=8)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class OrganizationCreate(BaseModel):
    name: str
    type: OrganizationType
    contact_email: Optional[EmailStr] = None


class OrganizationUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[OrganizationType] = None
    contact_email: Optional[EmailStr] = None
    is_active: Optional[bool] = None


class OrganizationOut(BaseModel):
    id: int
    name: str
    type: OrganizationType
    contact_email: Optional[EmailStr]
    is_active: bool
    created_at: datetime
    is_synthetic: bool = False
    verification_status: Optional[str] = None
    service_areas: List[str] = Field(default_factory=list)
    subscription_plan: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class OrganizationApplicationCreate(BaseModel):
    organization_name: str = Field(min_length=2, max_length=200)
    organization_type: OrganizationType
    contact_person_name: str = Field(min_length=2, max_length=160)
    contact_email: EmailStr
    contact_phone: str = Field(min_length=7, max_length=32)
    city: str = Field(min_length=2, max_length=120)
    address: str = Field(min_length=5, max_length=500)
    description: str = Field(min_length=10, max_length=5000)

    @field_validator(
        "organization_name", "contact_person_name", "contact_phone", "city", "address", "description"
    )
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field cannot be empty")
        return cleaned

    @field_validator("contact_phone")
    @classmethod
    def validate_contact_phone(cls, value: str) -> str:
        if not re.fullmatch(r"\+?[0-9][0-9 ()\-.]{5,30}", value):
            raise ValueError("Enter a valid contact phone number")
        if not 7 <= sum(character.isdigit() for character in value) <= 15:
            raise ValueError("Phone number must contain between 7 and 15 digits")
        return value


class OrganizationApplicationSubmissionOut(BaseModel):
    message: str
    email_delivery_configured: bool

    model_config = ConfigDict(from_attributes=True)


class OrganizationApplicationOut(BaseModel):
    id: int
    reference: str
    organization_name: str
    organization_type: OrganizationType
    contact_person_name: str
    contact_email: EmailStr
    contact_phone: str
    city: str
    address: str
    description: str
    status: Literal["pending", "approved", "rejected"]
    submitted_at: datetime
    email_verified_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    reviewed_by_id: Optional[int] = None
    rejection_reason: Optional[str] = None
    organization_id: Optional[int] = None
    fleet_manager_id: Optional[int] = None
    provisioned_at: Optional[datetime] = None
    provisioned_by_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class OrganizationApplicationReject(BaseModel):
    rejection_reason: str = Field(min_length=3, max_length=2000)

    @field_validator("rejection_reason")
    @classmethod
    def strip_rejection_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("A rejection reason is required")
        return cleaned


class ApplicantVerificationRequest(BaseModel):
    token: str = Field(min_length=40, max_length=128)


class ApplicantVerificationResendRequest(BaseModel):
    reference: str = Field(min_length=36, max_length=36)
    email: EmailStr


class PublicOrganizationApplicationStatus(BaseModel):
    reference: str
    status: Literal["pending", "approved", "rejected"]
    submitted_at: datetime
    last_status_update: datetime


class ApplicantVerificationOut(BaseModel):
    status_access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime
    application: PublicOrganizationApplicationStatus


class FleetManagerProvisionOut(BaseModel):
    application_reference: str
    user_id: int
    email: EmailStr
    role: Literal["fleet_manager"]
    organization_id: int
    is_active: bool
    activation_email_status: Literal["sent", "not_configured", "failed", "already_active"]


class FleetManagerActivationRequest(BaseModel):
    token: str = Field(min_length=40, max_length=128)
    password: str = Field(min_length=8, max_length=128)


class ActivityLogOut(BaseModel):
    id: int
    actor_id: Optional[int]
    organization_id: Optional[int]
    action: str
    entity_type: str
    entity_id: Optional[int]
    details: dict
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- Vehicles ----------

class VehicleCreate(BaseModel):
    plate_number: str
    model: str
    vehicle_type: str = "van"
    fuel_type: str = "petrol"
    ownership_type: str = "internal"
    capacity: int = 12
    odometer_km: int = 0
    insurance_expiry: Optional[date] = None
    fitness_expiry: Optional[date] = None
    permit_expiry: Optional[date] = None
    next_service_due: Optional[date] = None
    organization_id: Optional[int] = None


class VehicleUpdate(BaseModel):
    plate_number: Optional[str] = None
    model: Optional[str] = None
    capacity: Optional[int] = Field(default=None, ge=1)
    ownership_type: Optional[Literal["internal", "external"]] = None
    organization_id: Optional[int] = None


class VehicleOut(BaseModel):
    id: int
    plate_number: str
    model: str
    vehicle_type: str
    fuel_type: str
    ownership_type: str
    capacity: int
    odometer_km: int
    insurance_expiry: Optional[date]
    fitness_expiry: Optional[date]
    permit_expiry: Optional[date]
    next_service_due: Optional[date]
    status: str
    compliance_status: str
    on_route: bool = False
    occupied_capacity: int = 0
    available_capacity: int = 0
    organization_id: Optional[int] = None
    is_synthetic: bool = False
    source_status: Optional[str] = None
    source_available_seats: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class FleetSummary(BaseModel):
    total_vehicles: int
    active_vehicles: int
    internal_vehicles: int
    external_vehicles: int
    blocked_vehicles: int
    attention_vehicles: int
    total_capacity: int
    on_route: int
    idle: int
    maintenance: int
    offline: int
    utilization_pct: float
    average_occupancy_pct: float
    occupied_capacity: int
    available_capacity: int


# ---------- Drivers (a User with role=driver, optionally linked to a vehicle) ----------

class DriverAssign(BaseModel):
    vehicle_id: Optional[int] = None

# ---------- Stops ----------

class StopCreate(BaseModel):
    name: str
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    sequence: int = 0


class StopOut(BaseModel):
    id: int
    name: str
    lat: float
    lng: float
    sequence: int
    estimated_arrival_time: Optional[str] = None
    estimated_departure_time: Optional[str] = None
    is_simulated: bool = False
    simulated_boarding_count: Optional[int] = None
    simulated_dropoff_count: Optional[int] = None
    data_source: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

# ---------- Routes ----------

class RouteCreate(BaseModel):
    name: str
    stops: List[StopCreate] = []
    pickup_time: str = ""
    drop_time: str = ""
    vehicle_id: Optional[int] = None
    days_of_week: List[int] = Field(default_factory=list)
    valid_from: Optional[date] = None
    valid_to: Optional[date] = None
    organization_id: Optional[int] = None

    @model_validator(mode="after")
    def validate_schedule_dates(self):
        if self.valid_from and self.valid_to and self.valid_from > self.valid_to:
            raise ValueError("valid_from must be on or before valid_to")
        if any(day not in range(7) for day in self.days_of_week):
            raise ValueError("days_of_week values must be between 0 (Monday) and 6 (Sunday)")
        return self


class RouteUpdate(BaseModel):
    name: Optional[str] = None
    stops: Optional[List[StopCreate]] = None
    pickup_time: Optional[str] = None
    drop_time: Optional[str] = None
    vehicle_id: Optional[int] = None
    days_of_week: Optional[List[int]] = None
    valid_from: Optional[date] = None
    valid_to: Optional[date] = None
    organization_id: Optional[int] = None

    @model_validator(mode="after")
    def validate_schedule_dates(self):
        if self.valid_from and self.valid_to and self.valid_from > self.valid_to:
            raise ValueError("valid_from must be on or before valid_to")
        if self.days_of_week is not None and any(day not in range(7) for day in self.days_of_week):
            raise ValueError("days_of_week values must be between 0 (Monday) and 6 (Sunday)")
        return self


class Wgs84CoordinateOut(BaseModel):
    """Structured WGS84 point; longitude/latitude order follows RFC 7946."""
    longitude: float
    latitude: float


class RouteOut(BaseModel):
    id: int
    name: str
    stops: List[StopOut] = []
    pickup_time: str
    drop_time: str
    vehicle_id: Optional[int]
    days_of_week: List[int] = Field(default_factory=list)
    valid_from: Optional[date]
    valid_to: Optional[date]
    organization_id: Optional[int] = None
    vehicle_capacity: Optional[int] = None
    confirmed_bookings: int = 0
    seats_left: Optional[int] = None
    distance_km: Optional[float] = None
    estimated_duration_min: Optional[int] = None
    geometry: List[List[float]] = Field(default_factory=list)
    routing_source: str = "straight_line"
    routing_duration_min: Optional[int] = None
    traffic_scenario: Optional[str] = None
    route_geometry_wgs84: List["Wgs84CoordinateOut"] = Field(default_factory=list)
    route_geometry_source: Optional[str] = None
    route_geometry_crs: str = "EPSG:4326"
    route_status: Optional[str] = None
    trip_class: Optional[str] = None
    route_data_source: Optional[str] = None
    is_synthetic: bool = False
    model_config = ConfigDict(from_attributes=True)


# ---------- Trips ----------

class TripCreate(BaseModel):
    route_id: int
    driver_id: int
    service_date: Optional[date] = None


class LocationUpdate(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    accuracy: Optional[float] = None


class TripOut(BaseModel):
    id: int
    route_id: int
    driver_id: int
    service_date: Optional[date] = None
    status: str
    created_at: Optional[datetime] = None
    started_at: Optional[datetime]
    ended_at: Optional[datetime]
    last_lat: Optional[float]
    last_lng: Optional[float]
    last_accuracy: Optional[float] = None
    last_location_at: Optional[datetime]
    is_simulated: bool = False
    scheduled_start_at: Optional[datetime] = None
    simulated_actual_start_at: Optional[datetime] = None
    simulated_actual_arrival_at: Optional[datetime] = None
    simulation_data_source: Optional[str] = None
    label_duration_minutes: Optional[float] = None
    label_delay_minutes: Optional[float] = None
    label_route_distance_km: Optional[float] = None
    label_peak_period: Optional[bool] = None
    label_day_of_week: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ReportTripsPerDay(BaseModel):
    date: date
    trips: int


class ReportBookingsPerRoute(BaseModel):
    route_id: int
    route_name: str
    passengers_booked: int


class ReportTripHistoryItem(BaseModel):
    trip_id: int
    route_id: int
    route_name: str
    vehicle_id: Optional[int]
    vehicle_plate: Optional[str]
    driver_id: int
    driver_name: str
    status: str
    created_at: Optional[datetime]
    started_at: Optional[datetime]
    ended_at: Optional[datetime]
    duration_minutes: Optional[float]
    delay_minutes: Optional[float]
    passengers_booked: int


class ReportSummaryOut(BaseModel):
    trips_per_day: List[ReportTripsPerDay]
    completed_vs_cancelled: dict[str, int]
    on_time_vs_delayed: dict[str, int]
    average_duration_minutes: Optional[float]
    average_delay_minutes: Optional[float]
    passengers_booked_per_route: List[ReportBookingsPerRoute]
    sos_count: int
    trip_history: List[ReportTripHistoryItem]


class TripLocationOut(BaseModel):
    id: int
    trip_id: int
    lat: float
    lng: float
    recorded_at: datetime
    speed_kmh: Optional[float] = None
    heading: Optional[float] = None
    road_segment_id: Optional[str] = None
    distance_remaining_km: Optional[float] = None
    is_simulated: bool = False
    operational_started_at: Optional[datetime] = None
    operational_ended_at: Optional[datetime] = None
    scheduled_start_at: Optional[datetime] = None
    simulated_actual_start_at: Optional[datetime] = None
    simulated_actual_arrival_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class TripStopEventOut(BaseModel):
    id: int
    trip_id: int
    stop_id: Optional[int]
    arrived_at: datetime
    departed_at: Optional[datetime]
    stop_name: Optional[str] = None
    dwell_seconds: Optional[int]
    long_stop: bool

    model_config = ConfigDict(from_attributes=True)


# ---------- Bookings ----------

class BookingCreate(BaseModel):
    route_id: int
    boarding_stop_id: Optional[int] = None
    dropoff_stop_id: Optional[int] = None


class BookingRequestCreate(BaseModel):
    # Guardians must submit the linked student's ID. Passenger requests are
    # always bound to the authenticated user and may omit student_id.
    student_id: Optional[int] = None
    route_id: int
    service_date: date
    boarding_stop_id: int
    dropoff_stop_id: int


class BookingDecision(BaseModel):
    trip_id: Optional[int] = None
    service_date: Optional[date] = None
    rejection_reason: Optional[str] = None


class DriverBookingOut(BaseModel):
    booking_id: int
    trip_id: int
    student_id: int
    student_name: str
    boarding_stop_id: Optional[int]
    boarding_stop_name: Optional[str]
    dropoff_stop_id: Optional[int]
    dropoff_stop_name: Optional[str]
    status: str


class BookingOut(BaseModel):
    id: int
    passenger_id: int
    route_id: int
    route_name: Optional[str] = None
    boarding_stop_id: Optional[int] = None
    boarding_stop_name: Optional[str] = None
    dropoff_stop_id: Optional[int] = None
    dropoff_stop_name: Optional[str] = None
    status: str
    created_at: Optional[datetime]
    requested_by_user_id: Optional[int] = None
    trip_id: Optional[int] = None
    service_date: Optional[date] = None
    schedule_time: Optional[str] = None
    requested_pickup: Optional[str] = None
    requested_dropoff: Optional[str] = None
    source_status: Optional[str] = None
    is_synthetic: bool = False
    decision_at: Optional[datetime] = None
    approved_by_user_id: Optional[int] = None
    rejection_reason: Optional[str] = None
    completed_at: Optional[datetime] = None
    allocation_state: Literal["unallocated", "partially_allocated", "scheduled", "legacy_route"] = "unallocated"

    model_config = ConfigDict(from_attributes=True)


class ActiveTripForPassengerOut(BaseModel):
    id: int
    route_id: int
    service_date: Optional[date] = None
    route_name: str
    driver_id: int
    driver_name: str
    vehicle_plate: Optional[str]
    passenger_id: int
    passenger_name: str
    status: str
    last_lat: Optional[float]
    last_lng: Optional[float]
    last_location_at: Optional[datetime]
    boarding_stop_id: Optional[int]
    boarding_stop_name: Optional[str]
    next_stop_name: Optional[str]
    eta_minutes: Optional[int]
    eta_method: Optional[str] = None
    is_simulated: bool = False
    stops: List[StopOut]

    model_config = ConfigDict(from_attributes=True)


# ---------- Emergency alerts ----------

class AlertCreate(BaseModel):
    trip_id: Optional[int] = None
    lat: Optional[float] = None
    lng: Optional[float] = None


class AlertOut(BaseModel):
    id: int
    raised_by_id: int
    trip_id: Optional[int]
    lat: Optional[float]
    lng: Optional[float]
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NotificationOut(BaseModel):
    id: int
    title: str
    message: str
    event_type: str
    trip_id: Optional[int]
    alert_id: Optional[int]
    created_at: datetime
    read_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


# ---------- Maintenance ----------

class MaintenanceRecordCreate(BaseModel):
    vehicle_id: int
    title: str
    category: str = "service"
    due_at: Optional[date] = None
    odometer_km: Optional[int] = None
    cost: Optional[float] = None
    notes: str = ""


class MaintenanceComplete(BaseModel):
    notes: str = ""


class MaintenanceRecordOut(BaseModel):
    id: int
    vehicle_id: int
    title: str
    category: str
    status: str
    due_at: Optional[date]
    completed_at: Optional[datetime]
    odometer_km: Optional[int]
    cost: Optional[float]
    notes: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
