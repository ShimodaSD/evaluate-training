import { createIcon } from "../create-icon"

/** Cumprido */
export const CheckCircleIcon = createIcon("CheckCircleIcon", () => (
  <>
    <circle cx="12" cy="12" r="9" fill="none" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" style={{ stroke: "var(--ic-line, currentColor)", strokeOpacity: "var(--ic-line-opacity, 1)" }} />
    <path d="M8 12.4l2.7 2.7L16 9.8" fill="none" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" style={{ stroke: "var(--ic-line, currentColor)", strokeOpacity: "var(--ic-line-opacity, 1)" }} />
  </>
))

export default CheckCircleIcon
