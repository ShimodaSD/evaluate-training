import type { WeekGoals, WeekSummary } from '../api/types'
import { formatClock, formatKm, formatPace, formatPct, formatPower } from '../lib/format'
import { PaceLabel } from './PaceLabel'

const Z2_HELP = 'Defina BIKE_Z2_MIN_W e BIKE_Z2_MAX_W no arquivo .env para medir o tempo em Z2.'

function Bike({ bike }: { bike: NonNullable<WeekGoals['bike']> }) {
  const total = bike.in_s + bike.above_s + bike.below_s
  const part = (seconds: number) => `: ${formatClock(seconds)} (${formatPct(seconds, total)})`
  return (
    <div>
      <dt>Ciclismo: ficar na Zona 2 ({formatPower(bike.z2_min_w, bike.z2_max_w)})</dt>
      <dd className="pace-list">
        {total > 0 ? (
          <>
            <PaceLabel status="in_range" byPower>
              {part(bike.in_s)}
            </PaceLabel>
            <PaceLabel status="fast" byPower>
              {part(bike.above_s)}
            </PaceLabel>
            <PaceLabel status="slow" byPower>
              {part(bike.below_s)}
            </PaceLabel>
          </>
        ) : null}
        {bike.unmeasured_s > 0 ? (
          <span className="muted">{formatClock(bike.unmeasured_s)} sem potência gravada</span>
        ) : null}
      </dd>
    </div>
  )
}

/** Mede a semana pelo objetivo de cada esporte: Z2 na bike, base e tiros na corrida. */
export function GoalsCard({ week }: { week: WeekSummary }) {
  const { bike, easy_runs: easy, hard_runs: hard } = week.goals
  const rode = week.sports.some((s) => s.sport === 'bike' && s.actual_duration_s > 0)
  if (!rode && !easy && !hard) return null
  return (
    <section className="card" aria-labelledby="goals-title">
      <h2 id="goals-title" className="card__label">
        Objetivos da semana
      </h2>
      <dl className="stats">
        {bike ? (
          <Bike bike={bike} />
        ) : rode ? (
          <div>
            <dt>Ciclismo: ficar na Zona 2</dt>
            <dd className="muted">{Z2_HELP}</dd>
          </div>
        ) : null}
        {easy ? (
          <div>
            <dt>
              Corrida: base aeróbica ({easy.count === 1 ? '1 rodagem' : `${easy.count} rodagens`})
            </dt>
            <dd>
              {formatKm(easy.distance_m)} · {formatPace(easy.pace_s_per_km)}
              {easy.avg_hr != null ? ` · FC ${Math.round(easy.avg_hr)}` : ''}
            </dd>
          </div>
        ) : null}
        {hard ? (
          <div>
            <dt>
              Corrida: tiros e ritmo ({hard.count === 1 ? '1 treino' : `${hard.count} treinos`})
            </dt>
            <dd className="pace-list">
              {hard.reps > 0 ? (
                <>
                  <span>
                    {hard.reps_in_range} de {hard.reps} trechos fortes no alvo ·{' '}
                    {formatPace(hard.rep_pace_s_per_km)}
                  </span>
                  {hard.reps_fast > 0 ? (
                    <PaceLabel status="fast">{`: ${hard.reps_fast}`}</PaceLabel>
                  ) : null}
                  {hard.reps_slow > 0 ? (
                    <PaceLabel status="slow">{`: ${hard.reps_slow}`}</PaceLabel>
                  ) : null}
                </>
              ) : null}
              {hard.unmeasured > 0 ? (
                <span className="muted">
                  {hard.unmeasured === 1 ? '1 treino' : `${hard.unmeasured} treinos`} sem uma volta
                  por trecho para conferir o pace
                </span>
              ) : null}
            </dd>
          </div>
        ) : null}
      </dl>
    </section>
  )
}
