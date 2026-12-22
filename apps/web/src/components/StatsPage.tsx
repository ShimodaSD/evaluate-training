import useSWR from 'swr'
import { fetcher, statsKey } from '../api/client'
import type { TrainingStats } from '../api/types'
import {
  SPORT_LABEL,
  formatClock,
  formatKm,
  formatPace,
  formatPct,
  formatPlanned,
  formatShortDate,
} from '../lib/format'
import { PaceLabel } from './PaceLabel'
import { EmptyWeek } from './EmptyWeek'
import { StatusBadge } from './StatusBadge'

const pct = (part: number, total: number) => (total ? Math.round((100 * part) / total) : 0)

/** O maior ponto fraco do histórico vira uma orientação única. */
function advice(stats: TrainingStats): string {
  const paceTotal = stats.pace.in_range + stats.pace.fast + stats.pace.slow
  if (stats.planned_workouts === 0)
    return 'Cole os treinos do TrainingPeaks para comparar o plano com o que você fez.'
  if (pct(stats.missed, stats.planned_workouts) >= 25)
    return `Você deixou de fazer ${stats.missed} de ${stats.planned_workouts} treinos. Consistência vem antes de precisão: encaixe os treinos da semana primeiro.`
  if (pct(stats.pace.fast, paceTotal) >= 30)
    return `Você passou do alvo em ${pct(stats.pace.fast, paceTotal)}% dos trechos. Segure o ritmo, principalmente nos treinos leves.`
  if (pct(stats.pace.slow, paceTotal) >= 30)
    return `Você ficou abaixo do alvo em ${pct(stats.pace.slow, paceTotal)}% dos trechos. Confira se o alvo está realista ou se falta recuperação.`
  if ((stats.distance_error_pct ?? 0) > 10)
    return `Sua distância desvia em média ${Math.round(stats.distance_error_pct ?? 0)}% do planejado. Siga a distância prescrita.`
  return 'Você está executando o plano com precisão. Continue assim.'
}

export function StatsPage({ onAddPlan }: { onAddPlan: () => void }) {
  const { data: stats, error, isLoading } = useSWR<TrainingStats, Error>(statsKey, fetcher)

  if (error)
    return (
      <p className="alert alert--error" role="alert">
        Não foi possível carregar as estatísticas: {error.message}
      </p>
    )
  if (isLoading || !stats) return <p role="status">Carregando...</p>
  if (stats.weeks.length === 0) return <EmptyWeek onAddPlan={onAddPlan} />

  const paceTotal = stats.pace.in_range + stats.pace.fast + stats.pace.slow
  const weeks = stats.weeks.filter((w) => w.planned_workouts > 0 || w.actual_duration_s > 0)
  const history = stats.weeks
    .flatMap((w) => w.days)
    .flatMap((d) => d.workouts.map((item) => ({ date: d.date, item })))
    .filter(({ item }) => item.status !== 'planned')
    .toSorted((a, b) => b.date.localeCompare(a.date))

  return (
    <div className="grid">
      <section className="card hero" aria-labelledby="stats-hero-title">
        <h2 id="stats-hero-title" className="card__label">
          Aderência geral
        </h2>
        <p className="hero__value">
          {stats.adherence_pct == null ? '—' : `${Math.round(stats.adherence_pct)}%`}
        </p>
        <p className="hero__context">
          {stats.done + stats.partial + stats.unrated} de {stats.planned_workouts} treinos feitos ·{' '}
          {formatClock(stats.actual_duration_s)} de treino
        </p>
      </section>

      <section className="card" aria-labelledby="advice-title">
        <h2 id="advice-title" className="card__label">
          O que ajustar
        </h2>
        <p>{advice(stats)}</p>
      </section>

      <section className="card" aria-labelledby="precision-title">
        <h2 id="precision-title" className="card__label">
          Precisão em relação ao plano
        </h2>
        <dl className="stats">
          <div>
            <dt>Status dos treinos</dt>
            <dd>
              <StatusBadge status="done" /> {stats.done} · <StatusBadge status="partial" />{' '}
              {stats.partial} · <StatusBadge status="missed" /> {stats.missed}
              {stats.unrated > 0 ? (
                <>
                  {' '}
                  · <StatusBadge status="unrated" /> {stats.unrated}
                </>
              ) : null}
            </dd>
          </div>
          <div>
            <dt>Desvio médio de distância</dt>
            <dd>
              {stats.distance_error_pct == null
                ? '—'
                : `± ${stats.distance_error_pct.toLocaleString('pt-BR')}% do planejado`}
            </dd>
          </div>
          <div>
            <dt>Trechos com alvo avaliado</dt>
            <dd className="pace-list">
              {paceTotal === 0
                ? 'Nenhum treino com alvo'
                : (['in_range', 'fast', 'slow'] as const).map((status) => (
                    <PaceLabel key={status} status={status} byPower>
                      {`: ${stats.pace[status]} (${pct(stats.pace[status], paceTotal)}%)`}
                    </PaceLabel>
                  ))}
            </dd>
          </div>
        </dl>
      </section>

      <section className="card" aria-labelledby="weeks-title">
        <h2 id="weeks-title" className="card__label">
          Semana a semana
        </h2>
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Tabela semana a semana">
          <table className="steps">
            <thead>
              <tr>
                <th>Semana</th>
                <th>Treinos feitos</th>
                <th>Tempo</th>
                <th>Aderência</th>
              </tr>
            </thead>
            <tbody>
              {weeks.map((w) => (
                <tr key={w.week_start}>
                  <td>
                    {formatShortDate(w.week_start)} – {formatShortDate(w.week_end)}
                  </td>
                  <td>
                    {w.completed_workouts} de {w.planned_workouts}
                  </td>
                  <td>{formatClock(w.actual_duration_s)}</td>
                  <td>{w.adherence_pct == null ? '—' : `${Math.round(w.adherence_pct)}%`}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="card" aria-labelledby="goals-title">
        <h2 id="goals-title" className="card__label">
          Evolução por objetivo
        </h2>
        <div
          className="table-wrap"
          tabIndex={0}
          role="region"
          aria-label="Tabela de evolução por objetivo"
        >
          <table className="steps">
            <thead>
              <tr>
                <th>Semana</th>
                <th>Bike em Z2</th>
                <th>Bike acima da Z2</th>
                <th>Rodagens</th>
                <th>Tiros no alvo</th>
              </tr>
            </thead>
            <tbody>
              {weeks.map(({ week_start, goals: { bike, easy_runs: easy, hard_runs: hard } }) => {
                const ridden = bike ? bike.in_s + bike.above_s + bike.below_s : 0
                return (
                  <tr key={week_start}>
                    <td>{formatShortDate(week_start)}</td>
                    <td>
                      {bike && ridden > 0
                        ? `${formatClock(bike.in_s)} (${formatPct(bike.in_s, ridden)})`
                        : '—'}
                    </td>
                    <td>{bike && ridden > 0 ? formatClock(bike.above_s) : '—'}</td>
                    <td>
                      {easy
                        ? `${formatPace(easy.pace_s_per_km)}${easy.avg_hr != null ? ` · FC ${Math.round(easy.avg_hr)}` : ''}`
                        : '—'}
                    </td>
                    <td>
                      {hard && hard.reps > 0
                        ? `${hard.reps_in_range} de ${hard.reps} · ${formatPace(hard.rep_pace_s_per_km)}`
                        : '—'}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </section>

      <section className="card" aria-labelledby="history-title">
        <h2 id="history-title" className="card__label">
          Todos os treinos
        </h2>
        <div
          className="table-wrap"
          tabIndex={0}
          role="region"
          aria-label="Tabela de todos os treinos"
        >
          <table className="steps">
            <thead>
              <tr>
                <th>Dia</th>
                <th>Treino</th>
                <th>Status</th>
                <th>Distância</th>
                <th>No alvo</th>
                <th>Aderência</th>
              </tr>
            </thead>
            <tbody>
              {history.map(({ date, item }) => {
                const c = item.comparison
                return (
                  <tr key={item.planned.id}>
                    <td>{formatShortDate(date)}</td>
                    <td>
                      <span className="muted">{SPORT_LABEL[item.planned.sport]} · </span>
                      {item.planned.title ?? formatPlanned(item.planned)}
                    </td>
                    <td>
                      <StatusBadge status={item.status} />
                    </td>
                    <td>
                      {c ? formatKm(c.actual_distance_m) : '0 km'}
                      {item.planned.total_distance_m > 0
                        ? ` de ${formatKm(item.planned.total_distance_m)}`
                        : ''}
                    </td>
                    <td>
                      {c?.pace_in_range_ratio == null
                        ? '—'
                        : `${Math.round(100 * c.pace_in_range_ratio)}%`}
                    </td>
                    <td>
                      {!c
                        ? '0%'
                        : c.adherence_pct == null
                          ? '—'
                          : `${Math.round(c.adherence_pct)}%`}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
