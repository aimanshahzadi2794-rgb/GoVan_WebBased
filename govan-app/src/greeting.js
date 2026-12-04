export function dashboardGreeting(name, localTime = new Date()) {
  const hour = localTime.getHours();
  const period = hour < 12 ? "morning" : hour < 17 ? "afternoon" : "evening";
  const first = typeof name === "string" ? name.trim().split(/\s+/)[0] : "";
  return first ? `Good ${period}, ${first}` : `Good ${period}`;
}
