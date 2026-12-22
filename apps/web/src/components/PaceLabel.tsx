import type { PaceStatus } from '../api/types'
import type { Icon } from '../icons/src/create-icon'
import { ArrowDownIcon } from '../icons/src/icons/arrow-down'
import { ArrowUpIcon } from '../icons/src/icons/arrow-up'
import { CheckCircleIcon } from '../icons/src/icons/check-circle'
import { PACE_LABEL, POWER_LABEL } from '../lib/format'

const ICONS: Record<PaceStatus, Icon> = {
  in_range: CheckCircleIcon,
  fast: ArrowUpIcon,
  slow: ArrowDownIcon,
}

interface Props {
  status: PaceStatus
  byPower?: boolean
  children?: string
}

/** Status do pace ou da potência com ícone e texto (a cor vem da classe pace--*). */
export function PaceLabel({ status, byPower = false, children }: Props) {
  const Icon = ICONS[status]
  return (
    <span className={`pace pace--${status}`}>
      <Icon size={14} /> {(byPower ? POWER_LABEL : PACE_LABEL)[status]}
      {children}
    </span>
  )
}
