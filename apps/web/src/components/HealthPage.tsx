import useSWR from 'swr'
import { fetcher, wellnessKey } from '../api/client'
import type { Readiness, SignalLevel, WellnessReport } from '../api/types'
import { formatShortDate } from '../lib/format'

const READINESS: Record<Readiness, { icon: string; title: string; action: string }> = {
  ready: {
    icon: '✓',
    title: 'Pronto para treinar forte',
    action: 'Siga o plano de hoje, inclusive se for um treino intenso.',
  },
  easy: {
    icon: '◐',
    title: 'Hoje, só treino leve',
    action: 'Troque intervalados e longões por uma rodagem leve em zona 2, ou reduza o volume.',
  },
  recover: {
    icon: '✕',
    title: 'Priorize a recuperação',
    action:
      'Descanse ou faça só uma caminhada. Se a FC de repouso continuar alta por dias, procure um médico.',
  },
}

const LEVEL: Record<SignalLevel, { icon: string; label: string; badge: string }> = {
  good: { icon: '✓', label: 'Bom', badge: 'done' },
  warning: { icon: '!', label: 'Atenção', badge: 'partial' },
  critical: { icon: '✕', label: 'Alerta', badge: 'missed' },
}

const hours = (s: number | null) =>
  s == null
    ? '—'
    : `${Math.floor(s / 3600)}h${String(Math.floor((s % 3600) / 60)).padStart(2, '0')}`
const value = (n: number | null, unit = '') => (n == null ? '—' : `${n}${unit}`)

export function HealthPage() {
  // Cada carga consulta a Garmin 5 vezes: não recarregar só porque a aba ganhou foco.
  const { data, error, isLoading } = useSWR<WellnessReport, Error>(wellnessKey, fetcher, {
    revalidateOnFocus: false,
  })

  if (error)
    return (
      <p className="alert alert--error" role="alert">
        Não foi possível ler os dados da Garmin: {error.message}
      </p>
    )
  if (isLoading || !data) return <p role="status">Lendo os dados do Garmin...</p>
  if (!data.readiness)
    return (
      <section className="card empty">
        <h2>Sem dados de saúde de hoje</h2>
        <p>
          Sincronize o relógio com o app Garmin Connect depois de acordar e abra esta página de
          novo.
        </p>
      </section>
    )

  const readiness = READINESS[data.readiness]
  const good = data.signals.filter((s) => s.level === 'good').length
  const days = data.days.toReversed()

  return (
    <div className="grid">
      <section className="card hero" aria-labelledby="readiness-title">
        <h2 id="readiness-title" className="card__label">
          Prontidão de hoje
        </h2>
        <p className={`readiness readiness--${data.readiness}`}>
          <span aria-hidden="true">{readiness.icon}</span> {readiness.title}
        </p>
        <p className="hero__context">
          {good} de {data.signals.length} sinais bons · Garmin, {formatShortDate(data.date)}
        </p>
      </section>

      <section className="card action" aria-labelledby="health-action-title">
        <h2 id="health-action-title" className="card__label">
          O que fazer
        </h2>
        <p>{readiness.action}</p>
        <p className="muted">
          Orientação de treino com base nos dados do relógio, não um diagnóstico médico.
        </p>
      </section>

      <section className="card" aria-labelledby="signals-title">
        <h2 id="signals-title" className="card__label">
          Sinais desta manhã
        </h2>
        <ul className="signals">
          {data.signals.map((s) => (
            <li key={s.key}>
              <span className={`badge badge--${LEVEL[s.level].badge}`}>
                <span aria-hidden="true">{LEVEL[s.level].icon}</span> {LEVEL[s.level].label}
              </span>{' '}
              {s.message}
            </li>
          ))}
          {data.vo2max != null ? (
            <li>
              VO2 máx {data.vo2max.toLocaleString('pt-BR')}
              {data.vo2max_change != null
                ? ` (${data.vo2max_change >= 0 ? '+' : ''}${data.vo2max_change.toLocaleString('pt-BR')} em 4 semanas)`
                : ''}
              .
            </li>
          ) : null}
        </ul>
      </section>

      <section className="card" aria-labelledby="health-days-title">
        <h2 id="health-days-title" className="card__label">
          Últimas 4 semanas
        </h2>
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Tabela de saúde por dia">
          <table className="steps">
            <thead>
              <tr>
                <th>Dia</th>
                <th>Sono</th>
                <th>Nota do sono</th>
                <th>VFC (ms)</th>
                <th>FC repouso</th>
                <th>Body Battery</th>
                <th>Estresse</th>
              </tr>
            </thead>
            <tbody>
              {days.map((d) => (
                <tr key={d.date}>
                  <td>{formatShortDate(d.date)}</td>
                  <td>{hours(d.sleep_s)}</td>
                  <td>{value(d.sleep_score)}</td>
                  <td>{value(d.hrv_last_night)}</td>
                  <td>{value(d.resting_hr, ' bpm')}</td>
                  <td>{value(d.body_battery_max)}</td>
                  <td>{value(d.stress_avg)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
