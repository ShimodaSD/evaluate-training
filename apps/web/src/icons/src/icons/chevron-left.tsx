import { createIcon } from "../create-icon"

/** Semana anterior */
export const ChevronLeftIcon = createIcon("ChevronLeftIcon", () => (
  <>
    <path d="M14.5 5.5L8 12l6.5 6.5" fill="none" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" style={{ stroke: "var(--ic-line, currentColor)", strokeOpacity: "var(--ic-line-opacity, 1)" }} />
  </>
))

export default ChevronLeftIcon
