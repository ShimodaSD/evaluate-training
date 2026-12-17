import { useState } from 'react'
import useSWR, { preload } from 'swr'
import { fetcher, wellnessKey } from '../api/client'
import type { Readiness, SignalLevel, WellnessReport } from '../api/types'
import type { Icon } from '../icons/src/create-icon'
import { BatteryIcon } from '../icons/src/icons/battery'
import { CheckCircleIcon } from '../icons/src/icons/check-circle'
import { ChevronLeftIcon } from '../icons/src/icons/chevron-left'
import { ChevronRightIcon } from '../icons/src/icons/chevron-right'
import { GaugeIcon } from '../icons/src/icons/gauge'
import { HalfCircleIcon } from '../icons/src/icons/half-circle'
import { HeartIcon } from '../icons/src/icons/heart'
import { MoonIcon } from '../icons/src/icons/moon'
import { PulseIcon } from '../icons/src/icons/pulse'
import { XCircleIcon } from '../icons/src/icons/x-circle'
import { addDays, formatMonth, formatShortDate, toIsoDate } from '../lib/format'

const READINESS: Record<Readiness, { Icon: Icon; title: string; action: string }> = {
  ready: {
    Icon: CheckCircleIcon,
    title: 'Pronto para treinar forte',
    action: 'Siga o plano de hoje, inclusive se for um treino intenso.',
  },
  easy: {
    Icon: HalfCircleIcon,
    title: 'Dia de treino leve',
    action: 'Troque intervalados e longões por uma rodagem leve em zona 2, ou reduza o volume.',
  },
  recover: {
    Icon: XCircleIcon,
    title: 'Priorize a recuperação',
    action:
      'Descanse ou faça só uma caminhada. Se a FC de repouso continuar alta por dias, procure um médico.',
  },
}

const LEVEL: Record<SignalLevel, { Icon: Icon; label: string; badge: string }> = {
  good: { Icon: CheckCircleIcon, label: 'Bom', badge: 'done' },
  warning: { Icon: HalfCircleIcon, label: 'Atenção', badge: 'partial' },
  critical: { Icon: XCircleIcon, label: 'Alerta', badge: 'missed' },
}

const METRIC: Record<string, Icon> = {
  hrv: PulseIcon,
  resting_hr: HeartIcon,
  sleep: MoonIcon,
  body_battery: BatteryIcon,
  stress: GaugeIcon,
}

const hours = (s: number | null) =>
  s == null
    ? '—'
    : `${Math.floor(s / 3600)}h${String(Math.floor((s % 3600) / 60)).padStart(2, '0')}`
const value = (n: number | null, unit = '') => (n == null ? '—' : `${n}${unit}`)

export function HealthPage() {
  const [today] = useState(() => toIsoDate(new Date()))
  const [day, setDay] = useState(today)
  const isToday = day === today

  // Cada carga consulta a Garmin 5 vezes: não recarregar só porque a aba ganhou foco.
  const { data, error, isLoading } = useSWR<WellnessReport, Error>(wellnessKey(day), fetcher, {
    revalidateOnFocus: false,
    keepPreviousData: true,
  })

  const picker = (
    <nav className="week-nav day-picker" aria-label="Dia">
      <button
        type="button"
        className="button button--ghost"
        onClick={() => {
          setDay(addDays(day, -1))
          // Quem clica uma vez costuma clicar de novo: já busca o dia seguinte.
          void preload(wellnessKey(addDays(day, -2)), fetcher)
        }}
        // Começa a buscar o dia anterior antes do clique.
        onPointerEnter={() => preload(wellnessKey(addDays(day, -1)), fetcher)}
        onFocus={() => preload(wellnessKey(addDays(day, -1)), fetcher)}
        aria-label="Dia anterior"
      >
        <ChevronLeftIcon size={18} />
      </button>
      <input
        type="date"
        aria-label="Dia"
        value={day}
        max={today}
        // Campo vazio (usuário apagou a data) volta para hoje.
        onChange={(e) => setDay(e.target.value && e.target.value <= today ? e.target.value : today)}
      />
      <button
        type="button"
        className="button button--ghost"
        onClick={() => setDay(addDays(day, 1))}
        disabled={isToday}
        aria-label="Próximo dia"
      >
        <ChevronRightIcon size={18} />
      </button>
      {isToday ? null : (
        <button type="button" className="button button--ghost" onClick={() => setDay(today)}>
          Hoje
        </button>
      )}
      {isLoading && data ? <span role="status">Carregando...</span> : null}
    </nav>
  )

  if (error)
    return (
      <>
        {picker}
        <p className="alert alert--error" role="alert">
          Não foi possível ler os dados da Garmin: {error.message}
        </p>
      </>
    )
  if (!data) return <p role="status">Lendo os dados do Garmin...</p>
  // Títulos seguem o dia dos dados na tela: ao trocar de dia, os anteriores ficam até chegar os novos.
  const shownToday = data.date === today
  const when = shownToday ? 'de hoje' : `de ${formatShortDate(data.date)}`
  if (!data.readiness)
    return (
      <>
        {picker}
        <section className="card empty">
          <h2>Sem dados de saúde {when}</h2>
          <p>
            {shownToday
              ? 'Sincronize o relógio com o app Garmin Connect depois de acordar e abra esta página de novo.'
              : 'O relógio não registrou sono, VFC e FC de repouso suficientes nesse dia.'}
          </p>
        </section>
      </>
    )

  const readiness = READINESS[data.readiness]
  const good = data.signals.filter((s) => s.level === 'good').length
  const days = data.days.toReversed()

  return (
    <>
      {picker}
      <div className="grid">
        <section className="card hero" aria-labelledby="readiness-title">
          <h2 id="readiness-title" className="card__label">
            Prontidão {when}
          </h2>
          <p className={`readiness readiness--${data.readiness}`}>
            <readiness.Icon size={30} /> {readiness.title}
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
            {shownToday ? 'Sinais desta manhã' : `Sinais da manhã de ${formatShortDate(data.date)}`}
          </h2>
          <ul className="signals">
            {data.signals.map((s) => {
              const Level = LEVEL[s.level]
              const Metric = METRIC[s.key]
              return (
                <li key={s.key} className="signal">
                  {Metric ? <Metric size={20} className="signal__metric" /> : null}
                  <span className="signal__text">{s.message}</span>
                  <span className={`badge badge--${Level.badge}`}>
                    <Level.Icon size={14} /> {Level.label}
                  </span>
                </li>
              )
            })}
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
            Dias de {formatMonth(data.date)}
          </h2>
          <div
            className="table-wrap"
            tabIndex={0}
            role="region"
            aria-label="Tabela de saúde por dia"
          >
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
                    <td>
                      <button
                        type="button"
                        className="link-button"
                        aria-current={d.date === data.date ? 'date' : undefined}
                        onClick={() => setDay(d.date)}
                      >
                        {formatShortDate(d.date)}
                      </button>
                    </td>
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
    </>
  )
}
