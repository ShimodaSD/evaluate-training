import type { Sport, StepComparison } from '../api/types'
import { formatClock, formatKm, formatPace, formatPaceRange, formatPower } from '../lib/format'
import { PaceLabel } from './PaceLabel'

export function StepTable({ steps, sport }: { steps: StepComparison[]; sport: Sport }) {
  const hasPower = steps.some((s) => s.target_power_min_w != null)
  return (
    <div className="table-wrap" tabIndex={0} role="region" aria-label="Passos do treino">
      <table className="steps">
        <thead>
          <tr>
            <th>Passo</th>
            <th>Planejado</th>
            <th>Alvo</th>
            <th>Realizado</th>
            <th>{hasPower ? 'Potência' : sport === 'bike' ? 'Velocidade' : 'Pace'}</th>
          </tr>
        </thead>
        <tbody>
          {steps.map((step) => {
            const byPower = step.target_power_min_w != null
            return (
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
                  {byPower
                    ? formatPower(step.target_power_min_w, step.target_power_max_w)
                    : formatPaceRange(
                        step.target_pace_min_s_per_km,
                        step.target_pace_max_s_per_km,
                        sport,
                      )}
                </td>
                <td>
                  {formatKm(step.actual_distance_m)} · {formatClock(step.actual_duration_s)}
                </td>
                <td>
                  {byPower
                    ? formatPower(step.actual_avg_power_w)
                    : formatPace(step.actual_pace_s_per_km, sport)}
                  {step.pace_status ? (
                    <>
                      {' '}
                      <PaceLabel status={step.pace_status} byPower={byPower} />
                    </>
                  ) : null}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
