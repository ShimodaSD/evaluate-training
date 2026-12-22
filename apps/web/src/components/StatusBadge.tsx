import type { WorkoutStatus } from '../api/types'
import type { Icon } from '../icons/src/create-icon'
import { CheckCircleIcon } from '../icons/src/icons/check-circle'
import { CircleDashedIcon } from '../icons/src/icons/circle-dashed'
import { GaugeIcon } from '../icons/src/icons/gauge'
import { HalfCircleIcon } from '../icons/src/icons/half-circle'
import { XCircleIcon } from '../icons/src/icons/x-circle'

const LABELS: Record<WorkoutStatus, { Icon: Icon; label: string }> = {
  done: { Icon: CheckCircleIcon, label: 'Cumprido' },
  partial: { Icon: HalfCircleIcon, label: 'Parcial' },
  unrated: { Icon: GaugeIcon, label: 'Intensidade não avaliada' },
  missed: { Icon: XCircleIcon, label: 'Não feito' },
  planned: { Icon: CircleDashedIcon, label: 'Planejado' },
}

export function StatusBadge({ status }: { status: WorkoutStatus }) {
  const { Icon, label } = LABELS[status]
  return (
    <span className={`badge badge--${status}`}>
      <Icon size={14} /> {label}
    </span>
  )
}
