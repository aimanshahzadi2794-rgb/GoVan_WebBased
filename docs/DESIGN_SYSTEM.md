# GoVan Shared Design System

> **Status:** Target product design system for the React dashboard and Flutter app. Documentation only. Existing React CSS is a useful starting point; it is not proof that every target token or component is implemented.
> **Companion docs:** [AI workflows](./AI_FRONTEND_WORKFLOWS.md) · [Mobile app](./MOBILE_APP_ARCHITECTURE.md) · [Web dashboard](./WEB_DASHBOARD_ARCHITECTURE.md)

## 1. Design intent

GoVan should feel like a **Premium SaaS operations platform** on the web and a **clear, dependable transport companion** on mobile. Both use one visual identity, status vocabulary, icon meaning and data-source language. The web favors operational density and comparison; Flutter favors one-handed, focused tasks and readable map/trip states.

The current `admin-web/src/styles.css` and `govan-app/src/styles.css` already define GoVan blue/teal, navy, neutral surfaces, semantic states and an 8 px radius. The supplied Flutter theme currently uses Material 3, a blue seed color and Poppins. Converge Flutter and React on the tokens below when implementation begins; do not make the apps visually unrelated.

## 2. Core visual tokens

| Token | Target | Use |
|---|---|---|
| Brand blue | `#0093E0` | Primary action, selected navigation, links, map selection. |
| Brand teal | `#00C2C9` | Secondary accent and restrained brand-gradient endpoint. |
| Brand gradient | `linear-gradient(135deg, #0093E0 0%, #00C2C9 100%)` | Brand moments: web top bar, sign-in header, small highlight. Do not fill every card with gradients. |
| Deep navy | `#14283F` | Strong headings, dark navigation, map labels. |
| Amber | `#F7C41A` | Brand accent only; semantic warning uses a separate darker accessible color. |
| App background | `#F4F7FA` | Main page/canvas background. |
| Surface | `#FFFFFF` | Cards, menus, dialogs, mobile sheets. |
| Soft surface | `#F8FAFC` | Subtle table rows, input groups and secondary panels. |
| Border | `#E5EAF0` | Dividers and input/card edges. |
| Primary text | `#142433` | Body and headings on light surfaces. |
| Muted text | `#6B7C8F` | Secondary labels; preserve legibility for small text. |
| Success | `#0FAE7A` / soft `#E5F9F1` | Confirmed, completed, healthy telemetry. |
| Warning | `#8A6500` / soft `#FDF3D9` | Pending approval, stale GPS, capacity/ETA caution. |
| Danger | `#E2483F` / soft `#FDECEA` | SOS, failed sync, rejected or critical safety alert. |

Never rely on color alone: pair status color with icon/text. Validate text and control contrast in the implemented themes.

## 3. Type, spacing, shape and elevation

- **Typeface:** Inter is the target family because the current React CSS already uses it. Flutter currently uses Poppins; the mobile implementation should use Inter or an explicitly approved compatible family with matching weights/line heights. Do not mix ad hoc fonts per feature.
- **Hierarchy:** page title 24–30 px web / 22–26 sp mobile; section title 18–20; body 14–16 web / 14–16 sp mobile; metadata 12–13 with sufficient contrast. Use tabular numerals for time, counts and percentages.
- **Weights:** 400 body, 500 labels, 600 actions/table headers, 700 page/metric emphasis. Reserve uppercase for short overline labels.
- **Spacing scale:** 4, 8, 12, 16, 24, 32, 40, 48 px (Flutter uses corresponding logical dp). Use 8 px as the common rhythm; do not use one-off arbitrary margins for each screen.
- **Shape:** 8 px default card/input/button radius; 12 px for mobile sheets/large containers; 999 px for compact badges/chips. Keep control heights consistent.
- **Elevation:** low, restrained shadows (`0 1px 2px rgba(20,40,63,.05)` and `0 6px 20px rgba(20,40,63,.08)` web equivalents); use border before strong shadow. Flutter uses Material 3 elevation with the same quiet visual weight.
- **Motion:** 150–200 ms for hover/selection; respect reduced-motion preference. Do not animate a safety state in a way that obscures its severity.

## 4. React web dashboard patterns

- **Shell:** persistent brand/nav frame, organization context always visible to Fleet Manager, user/role menu, global notification/alert entry, main content canvas. Keep Super Admin platform navigation in a separate group from Fleet Manager operations.
- **Density:** use wide tables with sticky headers, sort/filter/search, pagination/virtualization for large lists, row-level actions, and detail drawers for secondary context. Keep core actions above long supporting data.
- **Overview:** concise metric cards (metric, period, source, trend) above operational queues and map. Label every denominator and date range; platform metrics are separate from tenant operational counts.
- **AI Route Planner:** stepper for cohort → clusters → optimized proposal → compare → approve/reject. Preserve original route styling, candidate route styling, data source/solver version, constraints and approval identity. Disable approval while stale/infeasible or when backend has not validated capacity/conflicts.
- **Alerts:** severity and state are both visible, with timestamp/age and evidence. SOS is a different alert category from proposed model-generated safety events.
- **Forms:** visible labels, inline constraints, field-level errors, submit loading state, destructive confirmation, and success/error toast plus persistent record state.
- **Responsive behavior:** desktop is the primary operational canvas; at tablet widths collapse secondary columns/filter rows into drawers. At narrow widths preserve critical status/actions and use stacked cards rather than clipped data tables.

## 5. Flutter mobile patterns

- **One-hand layout:** bottom navigation with 4–5 destinations per role; keep primary trip/book action reachable. Role-specific home content, not one mixed Owner/Customer dashboard.
- **Touch:** aim for at least 48 logical dp on primary tap targets, clear spacing between destructive/emergency actions, and stable hit areas around map controls.
- **Focus:** Parent prioritizes child, booking state, next trip and safe tracking. Driver prioritizes current assignment, active trip state, next stop, GPS/sync health and attendance.
- **Map:** map is contextual, not the only way to understand route status. Provide a parallel ordered stop list, text ETA/freshness, and controls with accessible labels.
- **Background tasks:** show location permission, active sharing, last fix, last upload and queued count. A queued point is “pending sync,” never “live.”
- **Offline:** persistent offline banner or compact sync indicator; distinguish cached, pending, failed and server-confirmed states. Dangerous actions such as SOS and booking must clearly report delivery/acknowledgement.
- **Sheets/dialogs:** bottom sheets for stop/route detail and confirmation; full-screen route/trip maps when space matters. Preserve back navigation and active trip context.

## 6. Shared component and status language

| Component | Required states |
|---|---|
| `StatusBadge` | Scheduled, Active, Completed, Requested, Confirmed, Cancelled, Rejected, Stale, Offline; text + icon + semantic color. Only show backend-supported states as current. |
| `FreshnessLabel` | “Updated just now”, age, “Stale”, “No location yet”; always show time/source where location matters. |
| `CapacityIndicator` | Reserved/available/capacity with service/run context and data timestamp; never compute from partial client cache. |
| `ApprovalPanel` | Proposal version, authoring system, constraints, warnings, human approver, explicit approve/reject and note. |
| `MapLegend` | Published route, proposed route, vehicle, stop, school, GPS-stale marker, SOS/AI safety alert. Do not imply all layers are verified. |
| `EmptyState` | Specific reason and next safe action (e.g., no linked child → contact organization; no trips assigned → contact dispatcher). |
| `OfflineState` | Last sync, queued/pending action count, retry action, and which actions cannot proceed offline. |
| `AIProvenance` | Model/algorithm or baseline, source dataset class, generated-at time, limitations and whether a human approved. |

## 7. Charts, maps and data trust

- Use a restrained palette and consistent series colors; reserve red for danger, not an arbitrary chart series.
- Charts include title, unit, date window, source and empty/error state. Distinguish observed, synthetic, demo and model-predicted values in labels/legend.
- Maps show source and last update. A road-node/OSM anchor is not a verified safe stop or school entrance. Never expose precise child pickup coordinates to platform-wide views.
- Show ETA as a range only if the backend supplies a calibrated range; otherwise show a plainly labeled estimate and freshness. Do not manufacture precision.
- Respect map keyboard alternatives: route stop list, focused marker controls and text descriptions.

## 8. Accessibility and localization

- Full keyboard navigation on web; visible focus indicator; logical tab order; dialogs trap/restore focus; map actions have non-map alternatives.
- Flutter controls expose semantics and state changes to screen readers; do not encode meaning in icons without labels.
- Support text scaling without clipped labels and use right-sized tap targets. Test long Urdu/English names, localized dates/times and PKR amounts.
- Use explicit 12/24-hour and timezone presentation based on user/organization locale. Avoid hard-coding currency glyphs from the legacy demo.
- Confirm destructive actions and SOS separately; provide an undo/cancel window only when the backend state supports it.

## 9. Token implementation handoff

When implementation is approved, define these tokens once per frontend (`:root` CSS variables and Flutter `ThemeExtension`/`ColorScheme`) with equivalent names. Keep status mappings and component behavior in shared design documentation; code remains separate by platform. Current CSS values are the parity reference, while mobile spacing, touch, navigation and map behavior are intentionally optimized for Flutter.

Dark mode, custom themes and user-selected density are future enhancements, not requirements for the target first release.
