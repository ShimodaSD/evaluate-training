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

// Faixas de app/services/wellness.py: mude lá e aqui juntos.
const REFERENCE: { key: string; name: string; good: string; warning: string; critical: string }[] =
  [
    {
      key: 'sleep',
      name: 'Nota do sono',
      good: '80 a 100 (bom ou excelente)',
      warning: '60 a 79 (razoável)',
      critical: 'Menos de 60 (ruim)',
    },
    {
      key: 'hrv',
      name: 'VFC',
      good: 'Equilibrada: média de 7 dias dentro da sua faixa',
      warning: 'Desequilibrada: acima ou abaixo da faixa',
      critical: 'Baixa: bem abaixo da faixa',
    },
    {
      key: 'resting_hr',
      name: 'FC repouso',
      good: 'Menos de 5 bpm acima da sua média',
      warning: '5 a 9 bpm acima',
      critical: '10 bpm ou mais acima',
    },
    {
      key: 'body_battery',
      name: 'Body Battery (máximo do dia)',
      good: '76 a 100 (muito alta)',
      warning: '51 a 75 (alta)',
      critical: '50 ou menos (média ou baixa)',
    },
    {
      key: 'stress',
      name: 'Estresse (média do dia)',
      good: '0 a 50 (repouso ou baixo)',
      warning: '51 a 75 (médio)',
      critical: '76 a 100 (alto)',
    },
  ]

const SOURCES = [
  {
    href: 'https://www.garmin.com/en-US/blog/health/how-well-do-you-sleep/',
    label: 'Garmin: nota do sono',
  },
  {
    href: 'https://www8.garmin.com/manuals/webhelp/fenix6-6ssport/EN-US/GUID-9282196F-D969-404D-B678-F48A13D8D0CB.html',
    label: 'Garmin: status da VFC',
  },
  {
    href: 'https://www8.garmin.com/manuals/webhelp/forerunner945/EN-US/GUID-87E1392B-2C55-40B7-A1FF-3AB9252DA0A0.html',
    label: 'Garmin: Body Battery',
  },
  {
    href: 'https://www8.garmin.com/manuals/webhelp/venu/EN-US/GUID-9282196F-D969-404D-B678-F48A13D8D0CB.html',
    label: 'Garmin: estresse',
  },
  {
    href: 'https://pubmed.ncbi.nlm.nih.gov/18308872/',
    label: 'Revisão sobre FC e excesso de treino',
  },
]

function Rated({ level, children }: { level?: SignalLevel; children: string }) {
  if (!level) return <td>{children}</td>
  const Level = LEVEL[level]
  return (
    <td>
      <span className={`rated rated--${Level.badge}`}>
        <Level.Icon size={14} />
        {children} <span className="visually-hidden">({Level.label})</span>
      </span>
    </td>
  )
}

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
                    <Rated level={d.levels.sleep}>{value(d.sleep_score)}</Rated>
                    <Rated level={d.levels.hrv}>{value(d.hrv_last_night)}</Rated>
                    <Rated level={d.levels.resting_hr}>{value(d.resting_hr, ' bpm')}</Rated>
                    <Rated level={d.levels.body_battery}>{value(d.body_battery_max)}</Rated>
                    <Rated level={d.levels.stress}>{value(d.stress_avg)}</Rated>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="card" aria-labelledby="health-reference-title">
          <h2 id="health-reference-title" className="card__label">
            O que é bom e o que é ruim
          </h2>
          <div
            className="table-wrap"
            tabIndex={0}
            role="region"
            aria-label="Faixas de referência de cada métrica"
          >
            <table className="steps">
              <thead>
                <tr>
                  <th>Métrica</th>
                  {(['good', 'warning', 'critical'] as const).map((level) => {
                    const Level = LEVEL[level]
                    return (
                      <th key={level}>
                        <span className={`rated rated--${Level.badge}`}>
                          <Level.Icon size={14} /> {Level.label}
                        </span>
                      </th>
                    )
                  })}
                </tr>
              </thead>
              <tbody>
                {REFERENCE.map((r) => {
                  const Metric = METRIC[r.key]
                  return (
                    <tr key={r.key}>
                      <th scope="row">
                        <span className="rated">
                          <Metric size={16} className="signal__metric" /> {r.name}
                        </span>
                      </th>
                      <td>{r.good}</td>
                      <td>{r.warning}</td>
                      <td>{r.critical}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <p className="muted">
            {data.resting_hr_baseline != null
              ? `Sua FC de repouso média: ${Math.round(data.resting_hr_baseline)} bpm. `
              : ''}
            {data.hrv_range
              ? `Sua faixa de VFC: ${data.hrv_range[0]}–${data.hrv_range[1]} ms. `
              : ''}
            O estresse de hoje só conta no veredito de amanhã, quando o dia estiver completo.
          </p>
          <p className="muted">
            As faixas de sono, VFC, Body Battery e estresse são as da Garmin. Para a FC de repouso
            não existe um corte validado em estudos: 5 bpm acima da média por alguns dias é o alerta
            prático mais usado, e uma manhã isolada não quer dizer nada sozinha.
          </p>
          <ul className="muted">
            {SOURCES.map((source) => (
              <li key={source.href}>
                <a href={source.href} target="_blank" rel="noreferrer">
                  {source.label}
                </a>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  )
}
