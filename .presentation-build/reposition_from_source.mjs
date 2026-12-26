import fs from 'node:fs/promises';
import path from 'node:path';
import { FileBlob, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';

const sourcePath='C:/Users/Hanan/Desktop/FYP FALL 2026/working/GoVan_FYP.pptx';
const candidate=path.resolve('.presentation-build/GoVan_Defence_Positions_Candidate.pptx');
const renderDir=path.resolve('.presentation-build/positioned-render');
await fs.mkdir(renderDir,{recursive:true});
const p=await PresentationFile.importPptx(await FileBlob.load(sourcePath));
const original=p.slides.items.slice();
const src={cover:original[0],toc:original[1],intro:original[2],problem:original[3],solution:original[4],research:original[7],team:original[9],roles:original[10],system:original[11],screens:original[12],privacy:original[15],scope:original[16],prototype:original[17],report:original[21],implementation:original[26]};
const diagramSlides=Array.from({length:6},()=>src.screens.duplicate());
const challenges=src.problem.duplicate();

const all=[src.cover,src.team,src.toc,src.intro,src.problem,src.solution,src.scope,src.research,src.roles,diagramSlides[0],src.privacy,src.system,...diagramSlides.slice(1),src.implementation,challenges,src.prototype,src.screens,src.report];
const selectedIds=all.map(s=>s.id);
const currentIds=p.slides.items.map(s=>s.id);
p.slides.reorder([...selectedIds,...currentIds.filter(id=>!selectedIds.includes(id))]);
p.slides.keep(selectedIds);

const BLUE='#0877B0', PALE='#F2FAFC', NAVY='#173752', GOLD='#F2B52B';
function shapes(slide){return slide.shapes.items;}
function value(shape){try{return shape.text?.toString()??'';}catch{return '';}}
function setExact(slide,oldText,newText){
  const hits=shapes(slide).filter(s=>value(s)===oldText);
  if(hits.length!==1) throw new Error(`Expected one text match for ${JSON.stringify(oldText)}, found ${hits.length}`);
  hits[0].text=newText;
  return hits[0];
}
function setFirst(slide,predicate,newText){
  const hits=shapes(slide).filter(s=>predicate(value(s),s));
  if(hits.length!==1) throw new Error(`Expected one matched shape, found ${hits.length}`);
  hits[0].text=newText;
  return hits[0];
}
function section(slide,label){
  const match=shapes(slide).find(s=>/^(SECTION\s+\d{2}|CONTENTS)$/.test(value(s)));
  if(match) match.text=label;
}
function pageNo(slide,num){
  const match=shapes(slide).find(s=>/^\d{2}$/.test(value(s))&&(s.position?.top??0)>670);
  if(match) match.text=String(num).padStart(2,'0');
}
function blankSlide(slide,title,num){
  const items=shapes(slide);
  for(const sh of items){
    const text=value(sh), pos=sh.position??{};
    const top=pos.top??0;
    const name=sh.name??'';
    const keep=(top<120)||(top>675)||name==='Logo card';
    if(!keep) sh.delete();
  }
  for(const im of slide.images.items){
    if(!/logo/i.test(im.name??'')) im.delete();
  }
  const titleShape=shapes(slide).find(s=>value(s)==='Three Connected Capabilities');
  if(!titleShape) throw new Error('Diagram template title was not found');
  titleShape.text=title;
  const kicker=shapes(slide).find(s=>/^SECTION\s+\d{2}$/.test(value(s)));
  if(kicker) kicker.text='';
  pageNo(slide,num);
}

// Cover: keep the GoVan logo at left and move CRIDS to the right; remove Riphah.
const cover=presentationCover(src.cover);
function presentationCover(slide){return slide;}
const cridsCard=p.resolve('sh/5sfepcfe');
const cridsLogo=p.resolve('im/xofe5sve');
cridsCard.position={left:958,top:55,width:282,height:120};
cridsLogo.frame={left:970,top:64,width:258,height:102};
p.resolve('sh/7qp4be9c').delete();
p.resolve('im/ri9kvmxs').delete();

// Team page, using the source deck's four-card composition.
setExact(src.team,'Value Proposition & Objectives','Project Team');
setFirst(src.team,t=>t.startsWith('GoVan connects parents'),'GoVan Final Year Project · Fall 2026');
setExact(src.team,'PROJECT OBJECTIVES','TEAM & SUPERVISION');
for(const [oldText,newText] of [
  ['Discover & arrange transport','Aiman Shahzadi'],
  ['Parents search verified recurring services by area, school, schedule, price and real seat availability — no daily booking.','Student · Roll No. 57228'],
  ['Deliver trusted journey visibility','Alishba Akbar'],
  ['Live location, stop-wise ETA and alerts for authorized parents, with a nominal 10–15 second GPS refresh and clear stale-location states.','Student · Roll No. 58109'],
  ['Coordinate fleets & independent drivers','Supervisor'],
  ['Schools, fleet companies and independent drivers manage vehicles, seats, routes, schedules and trips on one multi-tenant platform.','Dr. Sheheryar Malik'],
  ['Keep every journey safe & auditable','Department'],
  ['SOS, attendance, role-based access and audit logs; AI-assisted planning is prototyped, with humans approving decisions.','Department of Computer Science · Riphah International University'],
]) setExact(src.team,oldText,newText);
section(src.team,'TEAM');

// Table of contents, retaining the original two-column text positions.
setExact(src.toc,'Table of Contents','Table of Contents');
const tocMap=[
 ['01','Introduction'],['02','Problem Statement'],['03','Solution & Scope'],['04','Requirements'],
 ['05','Use Case Diagram'],['06','System Design'],['07','Implementation & Challenges'],['08','Prototype & Report'],
];
const tocItems=shapes(src.toc).filter(s=>/^\d{2}$/.test(value(s))&&(s.position?.top??0)>150&&(s.position?.top??0)<650);
const tocLabels=shapes(src.toc).filter(s=>['Introduction','Problem Statement & Market Need',"Existing System — Today's Reality",'Market Research & Competitor Analysis','Value Proposition & Objectives','Target Audience & Customer Segmentation','Proposed Solution & Marketplace Model','Project Scope & MVP Acceptance','Business Model & Revenue Strategy','Financial Feasibility (Provisional)','Innovation & Commercialization Potential','Sustainable Development Goal Mapping','Implementation Tools & Techniques','Project Plan — WBS','Launch & Pilot Strategy','Project Plan — Gantt Chart'].includes(value(s)));
tocItems.sort((a,b)=>{const ap=a.position??{},bp=b.position??{}; return (ap.left-bp.left)||(ap.top-bp.top);});
tocLabels.sort((a,b)=>{const ap=a.position??{},bp=b.position??{}; return (ap.left-bp.left)||(ap.top-bp.top);});
if(tocItems.length<8||tocLabels.length<8) throw new Error('Could not identify the original two-column table-of-contents rows');
const chosenNums=[tocItems[0],tocItems[1],tocItems[2],tocItems[3],tocItems[9],tocItems[10],tocItems[11],tocItems[12]];
const chosenLabels=[tocLabels[0],tocLabels[1],tocLabels[2],tocLabels[3],tocLabels[9],tocLabels[10],tocLabels[11],tocLabels[12]];
for(let i=0;i<8;i++){chosenNums[i].text=tocMap[i][0];chosenLabels[i].text=tocMap[i][1];}
for(const x of tocItems) if(!chosenNums.includes(x)) x.text='';
for(const x of tocLabels) if(!chosenLabels.includes(x)) x.text='';
section(src.toc,'CONTENTS');

// Main narrative slides retain their matching GoVan layouts and icon/card placements.
setExact(src.problem,'Problem Statement & Market Need','Problem Statement');
section(src.problem,'SECTION 02');
setExact(src.solution,"Existing System — Today's Reality",'Solution');
section(src.solution,'SECTION 03');
setExact(src.scope,'Project Scope — MVP Boundaries','Features and Scope');
section(src.scope,'SECTION 04');

setExact(src.research,'Local Transport Needs — Discovery Leads','Requirements Elicitation');
section(src.research,'SECTION 05');
const researchTable=src.research.tables.items[0];
const researchValues=[
 ['Input','What it provides','Requirements use','Source'],
 ['Google Forms','Survey links are included in the source deck','Capture parent and provider priorities','Project materials'],
 ['Community posts','University and general transport discussions','Discovery leads for route and service needs','Adjacent evidence only'],
 ['SRS v2.2','Stated requirements baseline','Define MVP behavior and acceptance','Project materials'],
 ['Pilot measures','Booking, ETA, pickup and utilization measures','Validate requirements during the pilot','MVP plan'],
];
for(let r=0;r<researchValues.length;r++) for(let c=0;c<researchValues[r].length;c++) researchTable.cells.set(r,c,researchValues[r][c]);
setFirst(src.research,t=>t.startsWith('Adjacent evidence only.'),'Community posts are discovery leads. They do not prove school-van incidents or transport shortages.');
setFirst(src.research,t=>t.includes('Community links open the subreddit'),'Survey and pilot evidence should be reviewed against the approved requirements baseline.');

setExact(src.roles,'Target Audience & Customer Segmentation','Requirements');
section(src.roles,'SECTION 05');
for(const [oldText,newText] of [
  ['Schools & Colleges','Administrators'],
  ['Institutional customers · initial market','Super Admin · Organization Admin · Fleet Manager'],
  ['Own a fleet or coordinate contracted providers; need parent communication, attendance records and visibility across assigned transport.','Verify providers and manage organizations, fleets, trips and reports.'],
  ['Operators & Drivers','Providers & Drivers'],
  ['Supply providers · initial market','Service providers · independent and affiliated drivers'],
  ['Publish verified services, manage vehicles, seats and fares; drivers may also join enterprises under one identity.','Publish services, manage seats and routes, accept work and update trip status.'],
  ['Parents & Guardians','Core Use Cases'],
  ['Fleet Companies & Corporates','Parents & Guardians'],
  ['Future segment · universities, corporate, factories','Verified guardian accounts'],
  ['Serve multiple client organizations; follow once the school-transport model is validated in the pilot.','Discover recurring transport, submit requests, receive updates and track linked trips.'],
  ['Demand-side users · initial market','Across project roles'],
  ['Want suitable ongoing transport and peace of mind: where is the vehicle, and is my child safe and on board?','Verify providers, publish services, request transport, assign trips, track journeys and manage incidents.'],
  ['INITIAL MARKET','USER ROLES'],
]) setExact(src.roles,oldText,newText);

// The use-case and five design slides keep the source header/footer and leave their bodies clear.
const diagramTitles=['Use Case Diagram','Architecture Design','Entity Relationship Diagram','Class Diagram','Sequence / Collaboration Diagram','Activity Diagram'];
for(let i=0;i<diagramSlides.length;i++) blankSlide(diagramSlides[i],diagramTitles[i],i===0?10:12+i);

// Functional and non-functional requirements in the source safety-card layout.
setExact(src.privacy,'Privacy, Safety & Trust','Functional & Non Functional Requirements');
section(src.privacy,'SECTION 06');
setFirst(src.privacy,t=>t.startsWith("A parent sees a child's transport"),'GoVan checks access at the server and records important trip and account actions.');
setExact(src.privacy,'BUILT-IN SAFEGUARDS','REQUIREMENT GROUPS');
for(const [oldText,newText] of [
  ['Server-side authorization','Access Control'],
  ['Every protected API call checks role and organization; cross-tenant access attempts are denied and logged.','Protected API calls check user role and organization; cross-tenant access is denied and logged.'],
  ['Verified guardian links','Guardian Links'],
  ['Guardian–child links are verified, revocable and audited; an unverified link cannot expose live location or trip data.','Guardian links are verified, revocable and audited before a parent can see trip or location data.'],
  ['SOS & incident workflow','SOS Workflow'],
  ['SOS records location and trip context, alerts guardians and admins, and tracks acknowledgement. It does not replace emergency services.','SOS records trip context, alerts guardians and admins, and tracks acknowledgement.'],
  ['Audit, consent & retention','Audit & Retention'],
  ['Key actions are logged with actor and time; consent is recorded and location-retention periods are defined before the pilot.','Key actions record actor and time. Consent and location retention are defined before the pilot.'],
]) setExact(src.privacy,oldText,newText);

// System design keeps the source's two-application architecture composition.
setExact(src.system,'Proposed Solution','System Design');
section(src.system,'SECTION 07');
setFirst(src.system,t=>t.startsWith('Fleet coordination, independent-driver listings'),'Flutter and React clients share a FastAPI backend for transport discovery and fleet coordination.');
for(const [oldText,newText] of [
  ['Mobile Application','Mobile Application'],
  ['Flutter  ·  Parents, Guardians & Drivers','Flutter · Parents, guardians and drivers'],
  ['Search & request recurring transport','Find services and request recurring transport'],
  ['Live GPS tracking, ETA & one-tap SOS','Live GPS, ETA, attendance and SOS'],
  ['Driver portal: independent & enterprise','Independent and enterprise driver portal'],
  ['Notifications & trip history','Notifications and trip history'],
  ['Admin Management Website','Admin Management Website'],
  ['React  ·  Super Admin, Org Admin & Fleet Manager','React · Super Admin, Organization Admin and Fleet Manager'],
  ['Provider verification & fleet map','Provider verification and fleet map'],
  ['Services, seat capacity & bookings','Services, seat capacity and requests'],
  ['Routes, schedules & trip assignment','Routes, schedules and trip assignment'],
  ['Reports, audit & incident oversight','Reports, audit and incident oversight'],
  ['≤ 2.5 sec','FastAPI'],
  ['Dashboard / API response, p95 target','Shared REST API and authorization'],
  ['10–15 sec','SQLAlchemy + SQLite'],
  ['Nominal live GPS update interval','PostgreSQL is planned'],
  ['1','10–15 sec'],
  ['Shared FastAPI backend for both apps','Nominal GPS update interval'],
]) setExact(src.system,oldText,newText);

// Implementation tools retain the original eight-icon grid.
setExact(src.implementation,'Implementation Tools & Techniques','Implementation');
section(src.implementation,'SECTION 08');

// Challenges reuse the problem slide's four-card layout.
setExact(challenges,'Problem Statement & Market Need','Challenges');
section(challenges,'SECTION 09');
for(const [oldText,newText] of [
  ['Uncertain Choice & Pickups','GPS Accuracy & Connectivity'],
  ['Parents cannot easily find suitable ongoing transport and have no live view of pickup times.','Signal gaps can make location and ETA stale. The interface needs a clear last-update time.'],
  ['Zero Visibility for Stakeholders','Privacy & Permissions'],
  ['Operators and guardians cannot see where a vehicle is, who boarded, or whether it is on route.','Child and trip information requires verified guardian links and scoped access.'],
  ['Undetected Route Issues','Seat Concurrency'],
  ['A skipped stop or wrong turn is caught only when someone complains.','Concurrent approvals must reserve available seats without overbooking.'],
  ['No Verifiable Trip Record','Provisional Costs & Scope'],
  ['No digital history of stops, timing, or driver performance to review.','Pricing, SMS and operating costs need pilot validation; route optimization remains future scope.'],
]) setExact(challenges,oldText,newText);
setFirst(challenges,t=>t.startsWith('This is a validated, growing need'),'Pilot evidence is needed to confirm reliability, usage and operating costs.');

// Prototype uses the source deck's numbered end-to-end demo layout.
setExact(src.prototype,'MVP Acceptance — End-to-End Demonstration','Prototype');
section(src.prototype,'SECTION 10');

// Screenshots page uses the source deck's three-panel composition; no mock screenshots are invented.
setExact(src.screens,'Three Connected Capabilities','Screenshots');
section(src.screens,'SECTION 11');
for(const [oldText,newText] of [
  ['Discover & Arrange','Parent App'],
  ['Parents · schools · providers','Discovery and recurring requests'],
  ['Search and filter verified services by area, school, schedule, price and real seat availability; request and manage recurring transport.','Service search, transport requests and authorized live trip tracking.'],
  ['Track & Coordinate','Driver App'],
  ['Parents · drivers · fleet managers','Journey and attendance'],
  ['Live journey visibility, stop-wise ETA, trip progress, alerts, attendance and incident coordination.','Trip assignments, journey updates, attendance and trip history.'],
  ['Manage & Optimize','Admin Website'],
  ['Admins · fleet managers · super admin','Fleet and service management'],
  ['Manage organizations, providers, vehicles, drivers, routes, schedules, seats, bookings and reports, with AI-assisted planning.','Provider verification, fleet overview, routes, requests, trip assignment and reports.'],
  ['Fleet coordination is the operational foundation. Parents seek ongoing transport rather than booking each daily journey.','The supplied project materials describe these screens but do not include captured application screenshots.'],
]) setExact(src.screens,oldText,newText);

// Report page retains the source deck's two-column table layout.
setExact(src.report,'Setup and operating costs','Report');
section(src.report,'SECTION 12');
setExact(src.report,'ONE-TIME SETUP: PKR 306,200','REQUIREMENTS BASELINE');
setExact(src.report,'SHARED MONTHLY BASE: PKR 21,389','FINAL REPORT');
const reportTables=src.report.tables.items;
const left=[['Document','Details'],['SRS','Version 2.2'],['Purpose','MVP requirements baseline'],['Reference','Project materials'],['','']];
const right=[['Submission Item','Status'],['Final report URL','Not included in the supplied material'],['','',''],['',''],['','']];
for(let r=0;r<5;r++)for(let c=0;c<2;c++){reportTables[0].cells.set(r,c,left[r][c]);reportTables[1].cells.set(r,c,right[r][c]);}
setFirst(src.report,t=>t.startsWith('Customer-specific:'),'Add the final report link when it is available.');
setFirst(src.report,t=>t.startsWith('Planning figures.'),'SRS v2.2 is identified as the requirements baseline. The supplied materials do not include a final report URL.');

// Apply the original deck's section/page rhythm to the newly ordered slides.
const finalSections=['','TEAM','CONTENTS','SECTION 01','SECTION 02','SECTION 03','SECTION 04','SECTION 05','SECTION 05','','SECTION 06','SECTION 07','','','','','','SECTION 08','SECTION 09','SECTION 10','SECTION 11','SECTION 12'];
for(let i=1;i<all.length;i++){
  const slide=all[i];
  if(i===9|| (i>=12&&i<=16)) continue;
  const kick=shapes(slide).find(s=>/^(SECTION\s+\d{2}|CONTENTS|TEAM)$/.test(value(s)));
  if(kick&&finalSections[i]) kick.text=finalSections[i];
  pageNo(slide,i+1);
}

if(p.slides.items.length!==22) throw new Error(`Expected 22 slides, got ${p.slides.items.length}`);
for(let i=0;i<all.length;i++){
  const png=await p.export({slide:all[i],format:'png',scale:1});
  await fs.writeFile(path.join(renderDir,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
await (await PresentationFile.exportPptx(p)).save(candidate);
console.log(JSON.stringify({candidate,slides:p.slides.items.length,diagramOnlyTitles:diagramTitles,coverLogos:['GoVan left','CRIDS right']}));
