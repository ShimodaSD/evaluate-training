import type { FormEvent } from 'react'
import { saveRace } from '../api/client'
import type { Race, RaceDistance } from '../api/types'
import { useSave } from '../hooks/useSave'
import { RACE_LABEL, formatClock, parseClock } from '../lib/format'

interface Props {
  race: Race | null
  today: string
  onSaved: () => void
}

export function RaceForm({ race, today, onSaved }: Props) {
  const { saving, error, save } = useSave(onSaved)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const distance_m = Number(data.get('distance')) as RaceDistance
    const goal = event.currentTarget.elements.namedItem('goal') as HTMLInputElement
    const goal_s = goal.value.trim() ? parseClock(goal.value) : null
    const pace = goal_s === null ? null : goal_s / (distance_m / 1000)
    if (goal.value.trim() && (pace === null || pace < 140 || pace > 900)) {
      goal.setCustomValidity('Escreva o tempo da prova inteira, como 48:30 ou 1:45:00.')
      goal.reportValidity()
      return
    }
    void save(() => saveRace({ distance_m, date: String(data.get('date')), goal_s }))
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <label className="field">
        <span>Distância</span>
        <select name="distance" defaultValue={race?.distance_m ?? 10000}>
          {Object.entries(RACE_LABEL).map(([meters, label]) => (
            <option key={meters} value={meters}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        <span>Data</span>
        <input type="date" name="date" required min={today} defaultValue={race?.date} />
      </label>
      <label className="field">
        <span>Tempo desejado, em h:mm:ss ou mm:ss (opcional)</span>
        <input
          type="text"
          name="goal"
          autoComplete="off"
          defaultValue={race?.goal_s ? formatClock(race.goal_s) : ''}
          onInput={(e) => e.currentTarget.setCustomValidity('')}
        />
      </label>
      {error ? (
        <p className="alert alert--error" role="alert">
          {error}
        </p>
      ) : null}
      <button type="submit" className="button" disabled={saving}>
        {saving ? 'Salvando...' : 'Salvar prova'}
      </button>
    </form>
  )
}
