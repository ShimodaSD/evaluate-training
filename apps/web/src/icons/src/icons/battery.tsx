import { createIcon } from "../create-icon"

/** Body Battery */
export const BatteryIcon = createIcon("BatteryIcon", () => (
  <>
    <rect x="3" y="7.5" width="16" height="9" rx="2.5" fill="none" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" style={{ stroke: "var(--ic-line, currentColor)", strokeOpacity: "var(--ic-line-opacity, 1)" }} />
    <path d="M21 10.5v3" fill="none" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" style={{ stroke: "var(--ic-line, currentColor)", strokeOpacity: "var(--ic-line-opacity, 1)" }} />
    <rect x="5.5" y="10" width="7" height="4" rx="1" stroke="none" style={{ fill: "var(--ic-line, currentColor)", fillOpacity: "var(--ic-line-opacity, 1)" }} />
  </>
))

export default BatteryIcon
