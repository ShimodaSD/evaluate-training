import { createIcon } from "../create-icon"

/** Parcial */
export const HalfCircleIcon = createIcon("HalfCircleIcon", () => (
  <>
    <circle cx="12" cy="12" r="9" fill="none" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" style={{ stroke: "var(--ic-line, currentColor)", strokeOpacity: "var(--ic-line-opacity, 1)" }} />
    <path d="M12 5.5a6.5 6.5 0 0 1 0 13z" stroke="none" style={{ fill: "var(--ic-line, currentColor)", fillOpacity: "var(--ic-line-opacity, 1)" }} />
  </>
))

export default HalfCircleIcon
