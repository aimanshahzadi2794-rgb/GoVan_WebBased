import fs from 'node:fs/promises';
import path from 'node:path';
import { FileBlob, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';

const templatePath = 'C:/Users/Hanan/AppData/Local/Packages/5319275A.WhatsAppDesktop_cv1g1gvanyjgm/LocalState/sessions/571DA850E06192C839A924FFEF076BC5ACA18566/transfers/2026-49/Template-06 - Project (Part-1) Defence Presentation(2).pptx';
const draftDir = path.resolve('.presentation-build/final-render');
const outputPath = path.resolve('output/GoVan_Defence_Template.pptx');
await fs.mkdir(draftDir, {recursive:true});
await fs.mkdir(path.dirname(outputPath), {recursive:true});

const presentation = await PresentationFile.importPptx(await FileBlob.load(templatePath));
const edits = new Map([
  ['sh/547294r6', 'Final Year Project:\nGoVan'],
  ['sh/k3yl0zql', 'Smart Transport Coordination, Tracking & Service Discovery Platform\nFall 2026'],
  ['sh/6d07axwf', 'Aiman Shahzadi (57228)\nAlishba Akbar (58109)\nSupervisor: Dr. Sheheryar Malik\nDepartment of Computer Science\nRiphah International University'],
  ['sh/6hcnado7', 'Introduction & Background\nProblem Statement\nSolution\nFeatures and Scope\nRequirements\nSystem Design\nImplementation\nChallenges\nPrototype / Report'],
  ['sh/0ba143al', 'GoVan is a transport coordination platform for schools, operators, drivers and parents.\nThe initial pilot focuses on school transport in Lahore.\nParents can find recurring services and follow authorized trips.\nOperators manage vehicles, routes, seats and trip activity.'],
  ['sh/bmdk72d8', 'Transport coordination often depends on calls, messaging groups and paper registers.\nParents have limited information about pickup times and vehicle progress.\nOperators lack one view of drivers, vehicles and trips.\nMissed stops and route issues may surface only after a complaint.'],
  ['sh/zi98nu94', 'One platform supports service discovery, recurring ride requests and trip coordination.\nParents see live location and ETA for authorized trips.\nDrivers and operators manage vehicles, routes, schedules and attendance.\nSchools can monitor assigned transport and review trip records.'],
  ['sh/dcbud0ra', 'MVP: provider onboarding, verified listings and seat availability.\nMVP: parent discovery and recurring transport requests.\nMVP: independent driver portal, fleet trips, GPS, ETA and attendance.\nMVP: admin monitoring, reports, audit records and SOS workflow.\nFuture: payment gateway, dedicated GPS hardware and ride-hailing.\nPhase 2: route optimization and deviation alerts, subject to validation.'],
  ['sh/g72x4zyd', 'Requirements inputs\nGoogle Forms survey links are included in the source deck.\nPublic transport discussions provided contextual discovery leads.\nCommunity posts are adjacent evidence, not proof of school-van incidents.\nSpecification\nSRS v2.2 is the stated requirements baseline.'],
  ['sh/0b65obm9', 'Users: Super Admin, Organization Admin and Fleet Manager.\nTransport providers and independent or affiliated drivers.\nParents and guardians linked to children.\nCore use cases: verify providers, publish services, request recurring transport, assign trips, track journeys and manage incidents.\nRequirements cover role-based access, privacy, audit history and trip visibility.'],
  ['sh/wbih4b6d', 'Functional: manage providers, vehicles, drivers, routes, schedules and seats.\nFunctional: search services, request recurring transport and assign trips.\nFunctional: share location, ETA, attendance, notifications and SOS.\nNon-functional: server-side role and organization authorization.\nNon-functional: protect child and location data; log key actions.\nTargets: API response p95 under 2.5 seconds; nominal GPS refresh every 10–15 seconds.'],
  ['sh/0f2lgnmp', 'Client applications: Flutter mobile app and React admin website.\nShared service layer: FastAPI REST backend.\nData layer: SQLAlchemy with SQLite; PostgreSQL is planned.\nAccess: JWT authentication with role and organization checks.\nTrip services: GPS updates, ETA, notifications and auditable events.\nAI-assisted planning is a future capability and keeps human approval.'],
  ['sh/hsn2l4bu', 'Flutter mobile app for parents, guardians and drivers.\nReact.js admin website for Super Admin, Organization Admin and Fleet Manager.\nFastAPI and Python provide the shared REST API.\nSQLAlchemy with SQLite; PostgreSQL is planned.\nJWT authentication, role-based access and organization-level authorization.\nHTTPS APIs, maps and routing services selected after quota and cost review.'],
  ['sh/vq9gfqlw', 'GPS interruptions can make location and ETA stale; show update time and connection status.\nSensitive child and trip data require verified guardian links and scoped access.\nConcurrent approvals must not reserve more seats than a service has.\nPricing, SMS and operating costs remain provisional until pilot evidence is available.\nRoute optimization and deviation alerts remain subject to MVP scope and validation.'],
  ['sh/wn6po365', 'MVP demonstration flow\nVerify a provider and driver, then publish a service with seats and schedule.\nSearch by pickup, destination, timing and price; submit a recurring request.\nApprove the request, assign a trip and show live location with freshness status.\nRecord attendance and trip completion, then review the trip history.\nTrigger an SOS and show responder acknowledgement.\nCompare baseline and optimized routes only when the Phase 2 demo is available.'],
  ['sh/0f2lon6p', 'Parent app: service discovery, recurring requests and live trip tracking.\nDriver app: trip assignment, journey updates and attendance.\nAdmin website: provider verification, fleet overview, routes, bookings and reports.\nThe supplied project presentation did not include application screenshots.'],
  ['sh/7a18rydc', 'SRS v2.2 is identified as the MVP requirements baseline.\nThe supplied materials do not include a final report URL.'],
]);

for (const [id, value] of edits) presentation.resolve(id).text = value;

// The template's implementation slide has three preformatted bullet paragraphs.
// Extend that list styling to the additional technology lines.
for (const paragraph of presentation.resolve('sh/hsn2l4bu').text.paragraphs.items) {
  paragraph.paragraphStyle = {bulletCharacter:'•',marginLeft:285750,indent:-152400};
}

// The template's diagram placeholders are intentionally left empty for the student.
const diagramBodyIds = ['sh/cbu58j2h','sh/bq9orito','sh/wbydknq1','sh/k3y5ov21','sh/9kby1g7m','sh/gbedwfmx'];
for (const id of diagramBodyIds) {
  const shape = presentation.resolve(id);
  if (shape.text?.toString().trim()) throw new Error(`Diagram body ${id} is not empty`);
}

for (let i=0;i<presentation.slides.items.length;i++) {
  const slide = presentation.slides.getItem(i);
  const png = await presentation.export({slide,format:'png',scale:1});
  await fs.writeFile(path.join(draftDir,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
const pptx = await PresentationFile.exportPptx(presentation);
const candidatePath = path.resolve('.presentation-build/candidate.pptx');
await pptx.save(candidatePath);
console.log(JSON.stringify({candidatePath,outputPath,slides:presentation.slides.items.length,diagramOnlyHeadings:[10,13,14,15,16,17]}));
