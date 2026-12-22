import type { FormEvent } from 'react'
import { saveHrMax } from '../api/client'
import type { ZonesReport } from '../api/types'
import { useSave } from '../hooks/useSave'
import { formatShortDate } from '../lib/format'

interface Props {
  hrMax: ZonesReport['hr_max']
  onSaved: () => void
}

export function HrMaxForm({ hrMax, onSaved }: Props) {
  const { saving, error, save } = useSave(onSaved)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const value = String(new FormData(event.currentTarget).get('hr_max'))
    void save(() => saveHrMax(value ? Number(value) : null))
  }

  return (
    <form className="form form--inline" onSubmit={handleSubmit} aria-labelledby="hr-title">
      <label className="field">
        <span>FC máxima na corrida (bpm)</span>
        <input
          type="number"
          name="hr_max"
          inputMode="numeric"
          min={120}
          max={230}
          defaultValue={hrMax?.run_bpm}
          aria-describedby="hr-help"
        />
      </label>
      <button type="submit" className="button button--secondary" disabled={saving}>
        {saving ? 'Salvando...' : 'Salvar FC máxima'}
      </button>
      <p id="hr-help" className="muted">
        {!hrMax
          ? 'Nenhuma atividade com FC ainda. Informe a sua, se souber.'
          : hrMax.observed_on
            ? `Maior do último ano, em ${formatShortDate(hrMax.observed_on)}. Se a sua for outra, corrija: tudo nesta página depende dela.`
            : 'Informada por você. Apague e salve para voltar à maior do último ano.'}
      </p>
      {error ? (
        <p className="alert alert--error" role="alert">
          {error}
        </p>
      ) : null}
    </form>
  )
}
