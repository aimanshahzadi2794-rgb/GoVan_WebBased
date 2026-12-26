from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
import json, shutil, sys

src=Path(r"C:\Users\Hanan\Desktop\FYP FALL 2026\Template-07 - Final Project Report-Entereprennural Ctaegory -v1.0.docx")
dst=Path(r"C:\Users\Hanan\Desktop\GoVan_WebBased\output\GoVan_Final_Report_SRS_Aligned.docx")
dst.parent.mkdir(parents=True,exist_ok=True)
shutil.copy2(src,dst)
doc=Document(dst)
changed=[]

def set_para(i,text,keep_label=True):
    p=doc.paragraphs[i]
    runs=[r for r in p.runs]
    if not runs:
        p.add_run(text); changed.append(f"P{i}"); return
    label_idx=None
    if keep_label and runs[0].bold and runs[0].text.strip() and len(runs)>1:
        label_idx=0
    target=next((j for j,r in enumerate(runs) if r.text.strip() and j!=(label_idx if label_idx is not None else -1)),None)
    if target is None:
        target=len(runs)-1
    if label_idx is not None:
        runs[target].text=(" " if text and not text[0].isspace() else "")+text
        for j,r in enumerate(runs):
            if j not in (label_idx,target): r.text=""
    else:
        runs[target].text=text
        for j,r in enumerate(runs):
            if j!=target: r.text=""
    changed.append(f"P{i}")

def set_cell(ti,ri,ci,text):
    cell=doc.tables[ti].cell(ri,ci)
    # Preserve every paragraph and run's existing properties; use the first textual run.
    allruns=[r for p in cell.paragraphs for r in p.runs]
    target=next((r for r in allruns if r.text.strip()),None)
    if target is None:
        cell.paragraphs[0].add_run(text)
    else:
        target.text=text
        for r in allruns:
            if r is not target: r.text=""
    changed.append(f"T{ti}R{ri}C{ci}")

# Executive summary: retain its bold lead-ins and report typography.
set_para(100,"Passengers, parents and transport providers in Pakistan’s school-transport market often coordinate through calls, messaging groups and paper records. The SRS v2.2 sets a Lahore school-transport pilot as the initial market; it does not establish validated TAM, SAM or SOM figures.")
set_para(101,"Three team surveys gathered 68 responses: 54 commuters and students, 12 parents and 2 transport owners. The commuter sample is a convenience sample dominated by university students; the parent sample is small, and the owner sample is only two. These responses indicate reported needs and interest, not validated market demand or willingness to pay.")
set_para(102,"GoVan is specified as a transport coordination, tracking and service-discovery platform. The current FYP scope centers on verified provider listings, recurring transport arrangements, authorized trip visibility, attendance, notifications, SOS and operational records. Payment gateways and automated settlement are not part of the current MVP.")
set_para(103,"The SRS describes a hybrid B2B/B2C model, with institutional subscriptions as the primary revenue hypothesis. Optional marketplace commissions and parent-premium services require validation. Pricing, setup and operating costs, CAC, LTV and break-even figures remain provisional; they are not confirmed results or approved prices in SRS v2.2.")
set_para(104,"The reported implementation baseline is a FastAPI backend with JWT authentication, SQLAlchemy and SQLite for local development, a React admin dashboard and a Flutter project whose transport-workflow integration requires verification. PostgreSQL is a future managed-deployment option. A map/routing provider and push-notification provider remain subject to selection; the SRS does not assume Firebase or a live-traffic ETA service.")
set_para(105,"The initial pilot is school transport in Lahore with a school and/or a small number of independent school-transport operators. The partner, dates, paid uptake and expansion schedule are not confirmed in SRS v2.2; broader segments follow only after the school-transport model is validated.")

# Chapter 1: align market, solution and pivot language with the revised baseline.
set_para(203,"Challenges. (1) GPS quality, phone permissions and mobile-data reliability. (2) SMS and external-service costs require current provider quotes. (3) Small operators may need assisted onboarding. (4) The FYP timeline requires a focused MVP: production payment processing, RFID hardware and broad commercial expansion are deferred; AI/optimization is evaluated as a prototype using available or simulated data.")
set_para(215,"Fieldwork comprised three surveys totaling 68 responses: 54 commuters/students, 12 parents and 2 transport owners. The commuter responses are a convenience sample dominated by university students; the parent sample is small, and the owner sample is only two. Treat these as reported needs and feature interest, not representative market demand or validated pricing; further school-admin, provider and driver research is needed.",False)
set_para(245,"“We help schools and school-transport providers coordinate recurring transport and provide authorized journey visibility, safety support and operational records through a phone-based platform, with a multi-tenant foundation for broader organized transport after the Lahore pilot is validated.”",False)
set_para(247,"The specified clients are a Flutter mobile application for parent/guardian and driver workflows and a React admin dashboard, connected to one FastAPI REST backend. The MVP covers authentication and role/resource authorization, provider and service discovery, recurring transport requests, trip assignment, GPS/ETA estimates, attendance, notifications, SOS and reports. Payment status may be recorded manually; automated gateway payments are future work.",False)
set_para(250,"After supervisor review, the project moved from a university-only tracker to a multi-tenant platform. The initial pilot remains Lahore school transport. SRS v2.2 adds independent-driver listings and accepted enterprise affiliations, verified guardian-child links, recurring arrangements, server-side tenant authorization and explicit MVP boundaries. Pricing and unit economics remain hypotheses requiring pilot evidence.")

# Chapter 2 is the older embedded SRS; revise its baseline statements.
set_para(289,"This chapter summarizes GoVan SRS v2.2, dated 4 December 2026. GoVan is a transport coordination, tracking and service-discovery platform for an initial Lahore school-transport pilot, with broader organized-transport segments deferred until the pilot is validated.",False)
set_para(292,"SRS v2.2 uses FR identifiers for functional requirements and AI identifiers for intelligent-transport requirements. Priorities are Must, Should and Could. “Shall” identifies mandatory requirements; assumptions, open decisions and future work are not claims of implemented functionality.",False)
set_para(302,"Map and routing provider documentation; provider selection is subject to coverage, licensing and cost.",False)
set_para(303,"GoVan Software Requirements Specification, version 2.2, revised 4 December 2026.",False)
set_para(304,"Flutter, React, FastAPI, SQLAlchemy, SQLite and PostgreSQL documentation, as applicable to the reported implementation and planned deployment.",False)
set_para(297,"GoVan supports verified provider discovery, recurring school-transport arrangements, role- and organization-aware access, provider/vehicle/driver management, routes and schedules, trip operations, GPS visibility with stale-location handling, attendance, notifications, SOS and operational reporting. Payment status may be recorded manually; production payment custody, automated settlements, RFID hardware, unrestricted ride-hailing and daily parent booking are outside the current MVP. AI/optimization is a prototype area and must state its data source and limitations.",False)
set_para(310,"The reported baseline is a FastAPI REST backend with existing JWT authentication, a SQLAlchemy relational layer and SQLite for local development. The React admin dashboard and a legacy/reference React PWA contain web workflows; transport workflows in the Flutter project require API-integration verification. PostgreSQL is a planned managed database. Mapping, routing and notification services are provider integrations to be selected; no Firebase, Supabase Auth or live-traffic ETA implementation is assumed. The Chapter 4 architecture diagram should be updated to match this baseline.")
set_para(311,"The model separates vehicle ownership from the organization or service it serves. Independent drivers may publish services and accept explicitly authorized enterprise work using one identity. Membership, resource, action and effective period define enterprise permissions; conflicting driver or vehicle assignments are rejected. Organization administrators manage their organization’s services and trips, while provider/fleet managers manage provider-owned resources and contracted work.")
set_para(319,"The system should flag route deviation or unexpected stops when enabled and when GPS quality is sufficient; alerts provide evidence and uncertainty for human review.",False)
set_para(320,"Vehicle and driver assignment to services/trips; recurring transport arrangements and capacity reservation for defined service periods.",False)
set_para(322,"In-app/push notifications and notification history where available; the delivery provider remains to be selected.",False)
set_para(323,"Fare and booking/payment status may be displayed or recorded manually; trip history, reports and audit records support operations. Production gateway payments, automated invoicing, escrow and settlements are future work.",False)
set_para(324,"Future or prototype work includes geographical clustering, route optimization, ETA calibration and service matching using available or simulated data, with human approval. Dedicated GPS hardware, RFID/NFC attendance and broader rental or ride-sharing workflows are not current MVP dependencies.",False)
set_para(332,"The target clients are Android/iOS phones with GPS and internet, and a modern browser for the React admin dashboard. The reported backend baseline is FastAPI with JWT authentication, SQLAlchemy and SQLite locally; PostgreSQL is planned for a managed deployment. Map/routing and push/in-app notification providers remain selection and integration decisions.")
set_para(334,"The implementation baseline is reported as FastAPI/JWT, SQLAlchemy and SQLite for local development, with a React admin dashboard and a Flutter project whose transport workflows require verification. Do not describe Firebase, a fixed map provider or a payment gateway as implemented. The pilot must define external-service costs, data retention, backup and deployment arrangements.",False)
set_para(338,"Drivers need a smartphone with location permission and network access during trips; GPS loss and weak connectivity must be shown rather than hidden. AI demonstrations may use synthetic, simulated or OpenStreetMap-derived data and must disclose limitations. Pilot partner data, service terms, consent, map/routing services, notification delivery and backup arrangements remain dependencies or decisions.",False)
set_para(342,"Mobile workflows cover parent/guardian and driver tasks; admin workflows cover Super Admin, Organization Admin and Fleet Manager/Provider Admin tasks. Protected actions are enforced by role and organization/provider scope. Parents see child and trip information only after a verified guardian link and active booking or assignment. ETA is an estimate with location freshness shown.",False)
set_para(344,"The current MVP relies on a driver’s smartphone GPS. Dedicated vehicle GPS hardware and RFID/NFC attendance readers are future integrations and are not required for the FYP pilot.",False)
set_para(348,"Clients communicate with the FastAPI REST API over HTTPS. Business rules and authorization are enforced server-side; clients do not connect directly to the database. Push/in-app notification delivery is provider-dependent, and notification records should remain available when push delivery fails.",False)
set_para(351,"Traceability follows the FR and AI identifiers in SRS v2.2. Requirement priorities are Must, Should or Could; route alerts, analytics and AI prototypes must not be described as validated production features unless implementation and acceptance evidence are available.",False)
set_para(356,"Driver starts an assigned trip; the system records the active trip and receives GPS observations at a configurable interval (nominal pilot target: 10–15 seconds). Authorized guardians and managers see the vehicle, last-update time and an estimated ETA where data is sufficient. ETA is not represented as live-traffic prediction without a validated traffic source. Driver ends the trip and its history is retained.",False)
set_para(357,"When GPS is stale or unavailable, the interface identifies the old or missing location and its timestamp; it must not present a stale point as current. Temporary network loss may queue captured updates with their original capture times for safe retry.",False)
set_para(360,"Priority: Should. Where enabled and GPS quality is sufficient, route deviation or unexpected-stop indicators support operational review; alerts are not guaranteed detection of every incident.",False)
set_para(361,"During an active trip, the system may compare GPS observations with the assigned route. A possible deviation or delay is recorded with trip context, evidence and uncertainty, then reviewed by an authorized manager.",False)
set_para(362,"Thresholds and alert handling must be configurable and reviewed with the pilot partner; alerts require human review and do not block or autonomously change a trip.",False)
set_para(364,"Priority: Must for the agreed MVP workflow; SOS can be raised by a driver or authorized passenger/guardian from an appropriate interface.",False)
set_para(365,"The SOS record includes reporter, trip, time and last-known location when available. It alerts the relevant authorized responders, tracks acknowledgement and does not replace emergency services.",False)
set_para(366,"An authorized responder reviews and acknowledges the incident; access to the record is role-scoped and the action is audited.",False)
set_para(371,"SOS must be accessible during an active trip and include the last-known location when available; GPS is not guaranteed. Show stale/unavailable state. Guardian-child verification and active booking/assignment control access to child and trip information. SOS is not a substitute for emergency services.",False)
set_para(373,"Protected API requests use the existing FastAPI authentication mechanism and server-side role/resource authorization. Passwords must never be stored in plaintext; all client/API traffic uses HTTPS. No raw payment credentials are stored, and a production payment gateway is not assumed in the MVP.",False)
set_para(376,"A user may have multiple explicit organization/provider memberships and driver contexts; one driver identity is linked rather than duplicated.",False)
set_para(377,"Vehicle ownership is stored separately from client/service assignment; the owner and currently authorized client can be reported independently.",False)
set_para(378,"Only verified linked guardians and authorized staff can access child/trip data; precise home or pickup locations are not exposed in public listings.",False)
set_para(379,"Managers may edit only resources within their approved role, organization/provider and effective permissions; default access is denied.",False)
set_para(380,"Capacity is checked against verified safe/legal vehicle capacity and active arrangements for the relevant recurring service period and scheduled runs; concurrent approvals must not overbook.",False)
set_para(381,"Institutional subscriptions are the primary revenue hypothesis; price, free-tier limits, SMS rates and unit costs require validation. Fare and payment status may be recorded manually. Production gateway payments, custody and settlement are outside the current MVP.",False)
set_para(384,"Open decisions in SRS v2.2 include pilot partner and consent process, service-period/fare/cancellation terms, location and incident retention, notification and map/routing providers, backup/restore ownership, offline behavior and any future payment collection model.",False)

# Current implementation and commercial status, without presenting a plan as achieved traction.
set_para(565,"The intended flow is a verified provider publishing a scheduled service, a parent requesting recurring transport for a verified linked child, a provider approving the arrangement, and authorized users viewing active trips with location freshness and estimated arrival. SOS and attendance are recorded against trip context. This is the SRS target flow, not a claim that every workflow is already integrated.",False)
set_para(573,"No public launch, beta usage or paid-pilot traction is established in the supplied SRS. The evidence currently described is three surveys totaling 68 responses (54 commuters/students, 12 parents and 2 transport owners), with sample limitations. The SRS proposes a controlled Lahore school-transport pilot; partner, timing, sign-ups, installs and active-user metrics remain unconfirmed.",False)
set_para(600,"No production hosting, managed database, app-store distribution or staged Firebase environment is established in SRS v2.2. The reported local baseline uses SQLite; PostgreSQL is planned for a managed deployment. Hosting, backups, release distribution and operational ownership must be defined before a live pilot.",False)
set_para(674,"Git and GitHub; VS Code and Android Studio; Figma for wireframes; draw.io for diagrams; Postman for API tests; Google Forms for surveys. Map/routing and notification provider consoles depend on the services selected for the pilot.",False)
set_para(707,"Model: hybrid B2B/B2C, with B2B2C delivery where a provider serves families. Institutional subscriptions are the primary revenue hypothesis; optional marketplace commissions and parent-premium services require validation. Basic safety and tracking should not be charged twice.",False)
set_para(708,"No price is approved by SRS v2.2. Subscription, commission and premium-service figures in this report are hypotheses only; validate them through provider/admin interviews and pilot evidence before presenting a price or revenue forecast as established.",False)
set_para(764,"The SRS v2.2 does not establish a defensible TAM, SAM or SOM. Earlier figures are illustrative assumptions only and should not be presented as market research; define a supported Lahore school-transport market estimate from verified provider, vehicle and payer counts before using them as a forecast.",False)
set_para(778,"The COCOMO size and effort are assumptions, not measured code size or a validated project estimate. Report the actual estimation inputs and limitations before using the result for investment or delivery claims.",False)
set_para(779,"Any cost estimate for future commercial features (including RFID, rental, ride-sharing or full AI training) is outside the SRS v2.2 MVP baseline. Keep those costs separate from actual FYP expenditure and label all assumed rates and effort explicitly.",False)
set_para(782,"This is an illustrative scenario, not an SRS-approved forecast: operator count, vehicle count, subscription price, driver-data costs, shared costs, setup costs and growth timing all require evidence. SRS v2.2 specifically requires customer count, booking/fare/take-rate assumptions and variable costs to be disclosed.",False)
set_para(783,"The resulting funding need, burn and recovery timing are projections based on unvalidated assumptions, not results. Recalculate only after obtaining provider quotes and pilot evidence; salaries, support, marketing, tax and transaction costs are not included in the supplied scenario.",False)
set_para(790,"This break-even calculation is an illustrative scenario, not a validated result or approved SRS price. Recalculate using confirmed institutional pricing, variable costs and contribution margin; the SRS v2.2 explicitly treats prior hosting, communication and unit-economics figures as provisional.",False)

# Update current-state technology and metric tables that conflict directly with SRS v2.2.
table_text={
 (24,1,1):"SQLAlchemy relational persistence; SQLite locally; PostgreSQL planned",
 (24,2,1):"Existing FastAPI authentication and JWT authorization",
 (24,3,0):"Push/in-app notification provider (to be selected)",
 (24,3,1):"Event/recipient status; retain notification record if push fails",
 (24,4,0):"Map/routing provider (to be selected)",
 (24,4,1):"Device GPS, route display and estimated arrival; no live-traffic guarantee",
 (24,6,1):"Fare/payment status may be recorded manually; no production gateway assumed",
 (26,1,2):"Configurable; nominal pilot target 10–15 seconds",
 (26,2,1):"Common dashboard/API operations",
 (26,2,2):"≤2.5 seconds at p95 under normal pilot network, excluding external map latency",
 (26,3,1):"Not specified as a fixed target in SRS v2.2",
 (26,3,2):"Set and measure with representative pilot flows",
 (27,1,1):"Do not fabricate current location during outages; preserve capture time and retry queued events",
 (27,4,1):"ETA is an estimate; show GPS timestamp and stale/unavailable state",
 (29,2,1):"FastAPI authentication/JWT",
 (29,4,1):"The existing FastAPI authentication mechanism validates credentials and returns an authorized session/token.",
 (29,5,1):"A1: Invalid credentials are rejected. A2: Time-limited reset flow where enabled. A3: Missing organization/provider authorization blocks protected actions.",
 (30,4,1):"Location updates follow a configurable interval (nominal pilot target 10–15 seconds). ETA is estimated and shows location freshness.",
 (30,5,1):"A1: No active trip → show scheduled/last-known status. A2: GPS stale/lost → show timestamp and stale/unavailable state. A3: Network loss → never present old coordinates as current.",
 (39,4,1):"Location updates follow a configurable interval (nominal pilot target 10–15 seconds); the backend retains capture and receipt times.",
 (41,2,1):"FastAPI authentication/JWT",
 (41,4,1):"The existing FastAPI authentication mechanism validates credentials; protected requests are authorized server-side by role and organization/provider scope.",
 (52,0,1):"UC-24: Record Fare / Payment Status (Manual)",
 (52,2,1):"No external payment gateway is assumed in the MVP",
 (52,3,1):"Authorized user; agreed fare/service terms available where applicable",
 (52,4,1):"Authorized user records the agreed fare and paid/unpaid/waived/unknown status; actor and time are retained.",
 (52,5,1):"Unknown remains unknown; no gateway transaction is attempted in the current MVP.",
 (52,6,1):"Status is auditable; no raw payment credentials are stored. Production gateway settlement is future work.",
 (53,4,1):"System shows trip, vehicle, delay and operational activity information; financial settlement analytics are out of MVP scope.",
 (59,2,2):"Location retained with capture/receipt time; stale state and optional route flag evaluated",
 (59,3,2):"Recurring arrangement/status and period capacity update; no daily parent booking",
 (59,4,2):"Incident record includes reporter, trip, time and last-known location if available; authorized responders are notified",
 (59,5,2):"Fare/payment status may be recorded manually; no automated invoice or gateway settlement",
 (63,1,1):"Recurring transport requests, verified providers, authorized trip visibility and operational records",
 (63,2,1):"Phone-based GPS; estimated ETA with freshness; provider/service verification; recurring arrangements; SOS and audit records",
 (63,3,1):"Better coordination and visibility are product goals to evaluate in the pilot, not measured outcomes yet",
 (65,7,1):"Fare/payment status may be recorded manually; no gateway or automated invoices",
 (67,0,1):"One school and/or a small number of independent school-transport operators in Lahore; partner and timing TBD",
 (67,2,1):"What prevents recurring transport requests from being approved? Are route, capacity and fare terms clear? Is location freshness/ETA understood?",
 (68,1,1):"Further provider/admin/driver interviews required; SRS v2.2 sets no count",
 (68,2,1):"Controlled Lahore school-transport pilot; paid uptake not assumed",
 (68,4,1):"GPS interval configurable; nominal target 10–15 s / API-dashboard target ≤2.5 s p95",
 (68,5,1):"Usability score only after a documented test; no prior SUS result established",
 (72,0,1):"Survey responses indicate reported interest, not validated demand: 65% of commuter respondents said they would use the app and 94% would pay or maybe pay; all 12 parents would pay or maybe pay. The small/convenience samples and two owner responses limit generalization. SRS v2.2 still requires pilot validation of pricing and operational outcomes.",
 (72,1,1):"No product beta results or usage metrics are established in SRS v2.2. Evaluate recurring-arrangement completion, provider response, GPS freshness, on-time pickup, utilization and cost per active child during a controlled pilot.",
 (72,2,1):"Recruit school/provider admins and drivers, test recurring service terms and workflow, obtain quotes, and document pilot sample, consent and measured outcomes before making price or usability claims.",
 (74,1,1):"Location may be stale/unavailable; show timestamp and preserve capture time; do not imply a current point",
 (74,2,0):"Database, hosting or external-service quota/cost changes",
 (74,2,1):"Unexpected operating cost or service interruption",
 (74,2,2):"Select providers and set quotas, cost controls and backup/restore arrangements before pilot",
 (79,4,1):"SQLAlchemy; SQLite local development; PostgreSQL planned",
 (79,5,1):"FastAPI authentication/JWT; server-side authorization",
 (79,6,1):"Backend-triggered push/in-app provider (to be selected)",
 (79,7,1):"Device GPS and map/routing provider (selection subject to coverage, licensing and cost)",
 (79,8,1):"FastAPI REST over HTTPS; no Firestore listeners assumed",
 (79,9,1):"Manual fare/payment status only in current MVP; no production gateway assumed",
 (81,8,1):"Hosting, database, communications, support and marketing costs are provisional and require current supplier quotes",
 (81,9,1):"Institutional subscription is the primary hypothesis; marketplace commission and parent-premium are optional hypotheses; no approved price",
 (102,1,1):"No validated market denominator in SRS v2.2",
 (102,1,2):"Research required",
 (102,1,3):"Not established",
 (102,2,1):"No validated market denominator in SRS v2.2",
 (102,2,2):"Research required",
 (102,2,3):"Not established",
 (102,3,1):"No validated obtainable-share evidence in SRS v2.2",
 (102,3,2):"Research required",
 (102,3,3):"Not established; research required",
 (103,1,1):"Flutter/React service for recurring transport, authorized tracking and safety; integrations require verification",
 (103,2,1):"No approved prices, free-tier limits or setup fee in SRS v2.2; test with providers and institutions",
 (104,0,2):"PKR (provisional)",
 (75,1,1):"Survey responses report transport concerns; small/convenience samples limit generalization.",
 (75,2,1):"Willingness to pay, subscription price, CAC, retention and variable costs remain unvalidated.",
}
for (ti,ri,ci),text in table_text.items(): set_cell(ti,ri,ci,text)

# Correct core requirement-matrix entries that directly contradict v2.2.
req=doc.tables[25]
def set_req(r,c,text): set_cell(25,r,c,text)
set_req(2,2,"Authorized users log in using the existing FastAPI authentication mechanism.")
set_req(10,2,"Vehicle ownership is stored separately from client/service assignment; users may hold multiple scoped memberships.")
set_req(15,2,"One driver identity may work independently and accept verified enterprise memberships; do not duplicate accounts.")
set_req(17,2,"Guardian-child links are verified, revocable and audited; only verified links expose trip/location data.")
set_req(18,2,"Cross-organization work is available only through explicit accepted membership and resource-scoped permission.")
set_req(26,1,"Recurring transport request")
set_req(26,2,"A parent requests a service period for a verified linked child; one approved arrangement generates repeated scheduled journeys without daily booking.")
set_req(27,2,"Capacity is checked for the recurring service period and scheduled runs; concurrent approvals cannot overbook.")
set_req(29,2,"Driver device sends location during active trips at a configurable interval; the nominal pilot target is 10–15 seconds.")
set_req(30,2,"A guardian views location only for a verified linked child with an active confirmed arrangement/assignment.")
set_req(32,2,"ETA is shown as an estimate with freshness context; do not claim live-traffic prediction without a validated traffic source.")
set_req(37,2,"Attach last-known location when available; GPS loss must be shown as unavailable/stale.")
set_req(39,2,"Display agreed fare and manually recorded paid/unpaid/waived/unknown status; no gateway processing assumed.")
set_req(40,1,"Manual status")
set_req(40,2,"Do not generate automated bills from completed trips in the current MVP.")
set_req(42,1,"Payment status")
set_req(42,2,"Production payment custody, gateway settlement and raw payment credentials are outside the MVP.")
set_req(46,1,"Future / out of MVP")
set_req(46,2,"RFID/NFC hardware is future integration; rental and unrestricted ride-sharing are outside the current MVP.")
set_req(47,2,"AI requirements are prototype-level; disclose dataset, baseline, metrics and limitations; human approval remains required.")

# Replace the earlier REQ-SF identifier and priority conventions with the SRS v2.2 scheme.
new_ids=["FR-001","FR-001","FR-002","FR-005","FR-003","FR-010","FR-013","FR-030","FR-013","FR-053","FR-050","FR-050","FR-053","FR-051","FR-052","FR-021","FR-022/023","FR-056/057","FR-060","FR-061","FR-103","FR-104","FR-103","FR-103","FR-052","FR-040","FR-043","FR-071","FR-072","FR-073","FR-074","FR-076","FR-090","FR-091","FR-093","FR-100","FR-100","FR-100","FR-120","Out of MVP","FR-120","FR-121","FR-110","FR-111","FR-113","MVP boundary","AI-001–006"]
priorities=["Must","Must","Must","Should","Must","Must","Should","Must","Should","Should","Must","Must","Should","Must","Must","Must","Must","Must","Must","Must","Should","Must","Should","Should","Must","Must","Must","Must","Must","Must","Must","Must","Must","Must","Should","Must","Must","Must","Should","Out of MVP","Should","Must","Must","Must","Should","Scope","Should"]
for row,value in enumerate(new_ids,1): set_req(row,0,value)
for row,value in enumerate(priorities,1): set_req(row,3,value)
set_cell(25,0,0,"SRS v2.2 Ref")
set_cell(25,0,2,"Current requirement summary")

# Remaining data dictionaries and business-model tables are kept explicitly conceptual.
set_cell(55,1,5,"API-managed identity; do not assume Firebase Auth")
set_cell(54,2,3,"Website, FastAPI authentication")
set_cell(80,1,3,"Flutter app (parent/guardian and driver workflows), React admin dashboard; recurring transport, authorized trip visibility and operational records. Institutional subscription is only a hypothesis; no approved free/pro limits or rates.")
set_cell(80,2,3,"Phone-based coordination; show location freshness; route/stop alerts only where enabled and reviewed. Provider terms and operating costs require pilot validation.")
set_cell(80,3,3,"Operational visibility and safety support are goals to evaluate in a controlled pilot; no measured outcomes are established yet.")
set_cell(81,8,1,"Hosting, database, communication, support and marketing costs are provisional and require current supplier quotes")
set_cell(82,4,1,"Selected map/routing and notification providers are subject to coverage, licensing, quota and cost review; GPS quality is a known limit")
set_cell(92,2,0,"Map/routing provider")
set_cell(92,2,1,"Coverage, licensing and cost affect operations")
set_cell(92,3,0,"Notification provider")
set_cell(92,3,1,"Delivery capability, quota and price require review")
set_cell(100,3,1,"External map/routing or notification provider quota/cost changes")

# Align the remaining pilot, roadmap and model tables with the revised SRS.
set_cell(8,2,1,"Configurable GPS interval; nominal pilot target 10–15 seconds; ETA is an estimate")
set_cell(8,3,1,"Optional route/stop flags for human review when GPS quality permits")
set_cell(8,4,1,"Trip history, attendance and operational reports; payment status may be recorded manually")
set_cell(8,5,1,"Controlled Lahore school-transport pilot; partner, dates and paid uptake remain unconfirmed")
set_cell(19,1,1,"Multi-tenant transport coordination platform; Lahore school-transport pilot first (SRS v2.2)")
set_cell(19,5,1,"Recurring transport, manual payment status and operational reporting; prices and revenue models remain hypotheses")
set_cell(20,1,3,"Proposal, SRS v2.2, supervisor approval, use-case, ER and architecture design")
set_cell(20,2,3,"FastAPI/JWT, SQLAlchemy/SQLite baseline; Flutter/React projects and API integration verification; no Firebase assumption")
set_cell(20,3,3,"Organization/provider records, ownership and client assignment, vehicles, drivers and accepted memberships")
set_cell(20,3,4,"FR-010–014, FR-050–059")
set_cell(20,4,3,"Routes, ordered stops, schedules and optional route/stop flags for human review")
set_cell(20,4,4,"FR-060–064, FR-103")
set_cell(20,5,3,"Trip start/end, configurable GPS updates, freshness/estimated ETA, SOS and notification records")
set_cell(20,5,4,"FR-070–076, FR-090–104")
set_cell(20,6,1,"Recurring arrangements, manual status and operational reports")
set_cell(20,6,3,"Recurring transport requests, provider approval, capacity controls, manual status and reports")
set_cell(20,6,4,"FR-040–048, FR-110–122")
set_cell(20,7,3,"Controlled Lahore school-transport pilot, verification against approved requirements and final documentation")
set_cell(21,6,0,"M6 Recurring arrangements, manual status & reports")
set_cell(38,6,1,"Trip completed and retained for history/audit; fare/payment status is not automatically generated")
set_cell(54,2,1,"Assisted setup; pilot participation subject to partner agreement (no Free-plan assumption)")
set_cell(54,2,2,"Installs/logs in where available; verified guardian-child link is required")
set_cell(54,4,1,"Provider responds to recurring arrangement requests; operations review trip records/alerts")
set_cell(54,4,2,"Authorized user sees active trip, last-update time and estimated arrival where available")
set_cell(54,4,3,"Admin dashboard, mobile workflow, in-app/push provider TBD")
set_cell(54,6,1,"Operational records support review; no free-to-paid upgrade assumed")
set_cell(54,6,3,"Reports and pilot feedback")
set_cell(54,7,1,"Referral only after pilot evidence; no paid plan assumed")
set_cell(54,7,2,"Share feedback after authorized transport use")
set_cell(54,7,3,"Pilot review")
set_cell(64,0,1,"MVP: Flutter parent/guardian and driver workflows plus React admin dashboard on FastAPI; recurring transport, provider discovery, GPS/estimated ETA, attendance, notifications, SOS and operational reports. Manual payment status only; integrations require verification.")
set_cell(64,0,2,"MVP: Flutter parent/guardian and driver workflows plus React admin dashboard on FastAPI; recurring transport, provider discovery, GPS/estimated ETA, attendance, notifications, SOS and operational reports. Manual payment status only; integrations require verification.")
set_cell(64,1,1,"☐ Landing Page\n☐ Clickable Prototype\n☐ Mobile App (basic)")
set_cell(64,1,2,"☐ Concierge MVP\n☐ Wizard of Oz MVP\n☐ Video Demo")
set_cell(65,7,1,"Recurring transport arrangement and trip history")
set_cell(65,7,2,"Must")
set_cell(65,8,1,"Manual fare/payment status and operational reports; no gateway processing")
set_cell(65,8,2,"Should")
set_cell(80,3,1,"Track trips, confirm arrangements and understand service performance")
set_cell(81,7,1,"Lahore school transport pilot: a school and/or a small number of independent operators; broader segments after validation")
set_cell(81,1,1,"Partner schools/providers; map/routing and notification services to be selected; payment provider only if future collection is approved")
set_cell(90,2,1,"Pricing sensitivity; subscription levels require evidence")
set_cell(16,1,1,"Lahore school-transport provider (size to be confirmed) and institutional transport admin")
set_cell(16,2,1,"Working persona assumption; confirm through interviews")
set_cell(98,2,1,"Unit economics depend on unvalidated price and cost assumptions")
set_cell(100,4,1,"SMS and notification costs may vary; obtain current provider quotes before pilot budgeting")
set_cell(7,2,1,"Phone-based GPS, provider discovery, recurring transport arrangements, authorized journey visibility, attendance, SOS and operational records share one FastAPI backend; payment gateways are future work")
set_cell(7,6,1,"No hardware purchase; recurring transport and manual payment status in the MVP. Pricing and subscription tiers require validation.")
set_cell(9,6,2,"Phone-based tracking; any subscription or Free-tier offer is a hypothesis pending pilot validation")
set_cell(16,6,1,"Visibility of assigned vehicles, fewer coordination calls, verified records and parent communication")
set_cell(18,3,1,"Manual fare/payment status and operational records for providers and fleet organizations")
set_cell(20,1,4,"Approved SRS v2.2 requirements")
set_cell(20,2,4,"FR-001–005")
set_cell(20,7,4,"SRS v2.2 acceptance criteria and pilot measures")
set_cell(24,1,0,"Relational database")
set_cell(24,2,0,"Authentication and authorization")
set_cell(24,6,0,"Manual payment status")
set_cell(30,2,1,"Selected map/routing provider (TBD); driver device GPS")
set_cell(31,2,1,"Selected map/routing provider (TBD)")
set_cell(34,5,1,"A1: No trip history → empty state. A2: Retention period is set with the pilot; no seven-day limit is assumed.")
set_cell(39,2,1,"Selected map/routing provider (TBD)")
set_cell(48,0,1,"UC-20: Manage Recurring Transport Arrangements")
set_cell(48,1,1,"Parent/Guardian; Provider Manager")
set_cell(48,2,1,"Driver and authorized organization/provider users")
set_cell(48,3,1,"Verified guardian-child link; active provider listing; service period and capacity available")
set_cell(48,4,1,"1. Parent requests recurring service for a linked child with pickup/drop, start date and period. 2. Provider approves or rejects. 3. Approval reserves capacity for the period and generates scheduled manifests; no daily parent request is needed.")
set_cell(48,5,1,"A1: Full service → request is not confirmed. A2: Provider rejects or parent cancels under the published policy. A3: Invalid guardian link or stop → reject request.")
set_cell(48,6,1,"Arrangement status and period capacity are retained; scheduled runs inherit eligible passengers.")
set_cell(92,1,0,"Map/routing provider")
set_cell(92,1,1,"Selection, licensing, coverage and cost affect operations")
set_cell(97,3,1,"Phone-based GPS and recurring transport; no approved monthly price or Free plan")
set_cell(109,1,2,"Provider unwilling to accept a proposed price (price not yet approved)")
set_cell(109,1,5,"Test institutional subscription hypotheses with providers and pilot partners; revise from evidence")
set_cell(109,3,2,"Unvalidated cost assumptions exceed available funding")
set_cell(109,3,5,"Obtain current quotes; separate fixed and variable costs; recalculate with pilot data")
set_cell(109,4,2,"Selected external-service provider changes pricing, quota or availability")
set_cell(109,4,5,"Review provider terms, costs, backups and alternatives before pilot")

doc.save(dst)
print(json.dumps({"output":str(dst),"updated":changed,"count":len(changed)}))
