import type { PaceStatus } from '../api/types'
import type { Icon } from '../icons/src/create-icon'
import { ArrowDownIcon } from '../icons/src/icons/arrow-down'
import { ArrowUpIcon } from '../icons/src/icons/arrow-up'
import { CheckCircleIcon } from '../icons/src/icons/check-circle'
import { PACE_LABEL } from '../lib/format'

const ICONS: Record<PaceStatus, Icon> = {
  in_range: CheckCircleIcon,
  fast: ArrowUpIcon,
  slow: ArrowDownIcon,
}

/** Status do pace com ícone e texto (a cor vem da classe pace--*). */
export function PaceLabel({ status, children }: { status: PaceStatus; children?: string }) {
  const Icon = ICONS[status]
  return (
    <span className={`pace pace--${status}`}>
      <Icon size={14} /> {PACE_LABEL[status]}
      {children}
    </span>
  )
}
