import { createIcon } from "../create-icon"

/** Rápido */
export const ArrowUpIcon = createIcon("ArrowUpIcon", () => (
  <>
    <path d="M12 19.5V5" fill="none" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" style={{ stroke: "var(--ic-line, currentColor)", strokeOpacity: "var(--ic-line-opacity, 1)" }} />
    <path d="M6.5 10.5L12 5l5.5 5.5" fill="none" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" style={{ stroke: "var(--ic-line, currentColor)", strokeOpacity: "var(--ic-line-opacity, 1)" }} />
  </>
))

export default ArrowUpIcon
