import type { Race, RaceReport } from '../api/types'
import { CheckCircleIcon } from '../icons/src/icons/check-circle'
import { HalfCircleIcon } from '../icons/src/icons/half-circle'
import { XCircleIcon } from '../icons/src/icons/x-circle'
import {
  RACE_LABEL,
  formatClock,
  formatKm,
  formatPace,
  formatShortDate,
  parseDate,
} from '../lib/format'

const MARATHON_M = 42195

function goalStatus(race: Race, prediction: NonNullable<RaceReport['prediction']>) {
  if (race.goal_s === null) return null
  const gap = prediction.time_s - race.goal_s
  if (gap <= 0) return { Icon: CheckCircleIcon, badge: 'done', text: 'Meta ao alcance hoje' }
  const missing = `faltam ${formatClock(gap)}`
  return gap <= prediction.margin_s
    ? { Icon: HalfCircleIcon, badge: 'partial', text: `Meta dentro da margem, ${missing}` }
    : { Icon: XCircleIcon, badge: 'missed', text: `Meta ainda longe, ${missing}` }
}

function limiterText({ kind, gap_days: gap, fatigue_k: k }: NonNullable<RaceReport['limiter']>) {
  const drop = `expoente ${k?.toLocaleString('pt-BR')}; a média é 1,07`
  switch (kind) {
    case 'consistency':
      return `Constância: você ficou ${gap} dias seguidos sem correr nas últimas 12 semanas. Evite pausas de 7 dias ou mais até a prova.`
    case 'base':
      return `Base: seu ritmo cai mais que a média quando a distância aumenta (${drop}). Priorize rodagens e longões.`
    case 'speed':
      return `Ritmo: você segura bem a distância (${drop}). O ganho maior deve vir dos tiros.`
    case 'balanced':
      return `Equilibrado: seu ritmo cai com a distância como a média (${drop}). Mantenha rodagens e tiros.`
  }
}

/** Tempo previsto hoje para a prova escolhida e o que mais limita. */
export function RaceCard({
  report: { race, prediction, limiter },
  today,
  onEdit,
}: {
  report: RaceReport
  today: string
  onEdit: () => void
}) {
  if (!race)
    return (
      <section className="card hero" aria-labelledby="race-title">
        <h2 id="race-title" className="card__label">
          Previsão de prova
        </h2>
        <p>Escolha a prova para ver o tempo que você faria hoje.</p>
        <button type="button" className="button" onClick={onEdit}>
          Definir prova
        </button>
      </section>
    )

  const days = Math.round(
    (parseDate(race.date).getTime() - parseDate(today).getTime()) / 86_400_000,
  )
  const goal = prediction ? goalStatus(race, prediction) : null
  const effort = prediction?.effort
  return (
    <section className="card hero" aria-labelledby="race-title">
      <h2 id="race-title" className="card__label">
        {RACE_LABEL[race.distance_m]} hoje
      </h2>
      {prediction && effort ? (
        <>
          <p className="hero__value">{formatClock(prediction.time_s)}</p>
          <p className="hero__context">
            ± {formatClock(prediction.margin_s)} ·{' '}
            {formatPace(prediction.time_s / (race.distance_m / 1000))}
          </p>
          {goal ? (
            <p>
              <span className={`badge badge--${goal.badge}`}>
                <goal.Icon size={14} /> {goal.text}
              </span>
            </p>
          ) : null}
          <p>
            Calculado dos seus {formatKm(effort.distance_m)} em {formatClock(effort.duration_s)} de{' '}
            {formatShortDate(effort.date)}
            {race.distance_m === MARATHON_M
              ? ` e de ${prediction.weekly_km.toLocaleString('pt-BR')} km por semana`
              : ''}
            .
          </p>
          {!effort.hard ? (
            <p className="muted">
              {effort.hr_pct === null
                ? 'Sem FC nesse trecho, não dá para saber se foi seu máximo.'
                : `Esse trecho ficou em ${effort.hr_pct}% da FC máxima, então você provavelmente corre mais rápido.`}{' '}
              Um teste forte de 5 km deixa a previsão melhor.
            </p>
          ) : null}
        </>
      ) : (
        <p>
          Ainda não há um trecho contínuo de {race.distance_m === MARATHON_M ? 5 : 3} km nas últimas
          16 semanas. Sincronize suas corridas ou releia o histórico abaixo.
        </p>
      )}
      {limiter ? (
        <p>
          <strong>O que mais limita.</strong> {limiterText(limiter)}
        </p>
      ) : null}
      <p className="muted">
        {days > 0
          ? `Prova em ${formatShortDate(race.date)}, faltam ${days === 1 ? '1 dia' : `${days} dias`}`
          : days === 0
            ? 'A prova é hoje'
            : `A prova foi em ${formatShortDate(race.date)}`}
        {race.goal_s ? ` · meta ${formatClock(race.goal_s)}` : ''}
      </p>
      <button type="button" className="button button--secondary" onClick={onEdit}>
        Mudar prova
      </button>
    </section>
  )
}
