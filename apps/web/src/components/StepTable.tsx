import type { StepComparison } from '../api/types'
import { PACE_LABEL, formatClock, formatKm, formatPace, formatPaceRange } from '../lib/format'

export function StepTable({ steps }: { steps: StepComparison[] }) {
  return (
    <div className="table-wrap" tabIndex={0} role="region" aria-label="Passos do treino">
      <table className="steps">
        <thead>
          <tr>
            <th>Passo</th>
            <th>Planejado</th>
            <th>Alvo</th>
            <th>Realizado</th>
            <th>Pace</th>
          </tr>
        </thead>
        <tbody>
          {steps.map((step) => (
            <tr key={step.index} className={step.is_rest ? 'steps__rest' : undefined}>
              <td>
                {step.name}
                {step.intensity ? <span className="muted"> · {step.intensity}</span> : null}
              </td>
              <td>
                {step.planned_distance_m != null
                  ? formatKm(step.planned_distance_m)
                  : formatClock(step.planned_duration_s ?? 0)}
              </td>
              <td>
                {formatPaceRange(step.target_pace_min_s_per_km, step.target_pace_max_s_per_km)}
              </td>
              <td>
                {formatKm(step.actual_distance_m)} · {formatClock(step.actual_duration_s)}
              </td>
              <td>
                {formatPace(step.actual_pace_s_per_km)}
                {step.pace_status ? (
                  <span className={`pace pace--${step.pace_status}`}>
                    {' '}
                    {PACE_LABEL[step.pace_status]}
                  </span>
                ) : null}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
