import { createIcon } from "../create-icon"

/** Lento */
export const ArrowDownIcon = createIcon("ArrowDownIcon", () => (
  <>
    <path d="M12 4.5V19" fill="none" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" style={{ stroke: "var(--ic-line, currentColor)", strokeOpacity: "var(--ic-line-opacity, 1)" }} />
    <path d="M6.5 13.5L12 19l5.5-5.5" fill="none" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" style={{ stroke: "var(--ic-line, currentColor)", strokeOpacity: "var(--ic-line-opacity, 1)" }} />
  </>
))

export default ArrowDownIcon
