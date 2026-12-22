import type { FormEvent } from 'react'
import { confirmBikeZ2 } from '../api/client'
import type { BikeZ2Estimate, ZonesReport } from '../api/types'
import { useSave } from '../hooks/useSave'
import { CheckCircleIcon } from '../icons/src/icons/check-circle'
import { formatPower } from '../lib/format'

function explain(bike: BikeZ2Estimate | null): string {
  if (!bike) return 'Falta uma atividade com FC para estimar sua Zona 2.'
  const seen = `${bike.blocks} trechos de 4 min em ${bike.rides} pedais`
  switch (bike.status) {
    case 'ready':
      return `Estimativa dos seus pedais: teto de ${bike.max_w} W, com margem de ± ${bike.margin_w} W (${seen}).`
    case 'needs_harder':
      return `Seus pedais chegaram a ${bike.highest_bpm} bpm, e o teto da Zona 2 deve ficar perto de ${bike.top_bpm}. Em um pedal, suba 15 W a cada 4 min até passar de ${bike.top_bpm} bpm e pare.`
    case 'noisy':
      return `A FC variou demais para a mesma potência (${seen}). Mais pedais em dias parecidos melhoram a conta.`
    case 'needs_data':
      return `Faltam pedais com FC e potências diferentes nas últimas 8 semanas: há ${seen}. Aqueça em degraus de 4 min, subindo 15 W por vez.`
  }
}

/** Sugere a Zona 2 da bike; só vale depois que o atleta confirma. */
export function Z2Card({ zones, onSaved }: { zones: ZonesReport; onSaved: () => void }) {
  const { bike, bike_z2: current } = zones
  const { saving, error, save } = useSave(onSaved)
  const suggested = bike?.status === 'ready'
  const confirmed = suggested && current?.[0] === bike.min_w && current?.[1] === bike.max_w

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const { min_w: min, max_w: max } = event.currentTarget.elements as unknown as Record<
      string,
      HTMLInputElement
    >
    if (min.valueAsNumber >= max.valueAsNumber) {
      max.setCustomValidity('O máximo precisa ser maior que o mínimo.')
      max.reportValidity()
      return
    }
    void save(() => confirmBikeZ2(min.valueAsNumber, max.valueAsNumber))
  }

  const field = (name: string, label: string, value: number | null | undefined) => (
    <label className="field">
      <span>{label}</span>
      <input
        type="number"
        name={name}
        inputMode="numeric"
        min={1}
        max={1000}
        required
        defaultValue={value ?? undefined}
      />
    </label>
  )

  return (
    <section className="card" aria-labelledby="z2-title">
      <h2 id="z2-title" className="card__label">
        Zona 2 na bike
      </h2>
      <p className="readiness">
        {current ? formatPower(...current) : suggested ? 'Confirme sua faixa' : 'Sem faixa ainda'}
      </p>
      <p>{explain(bike)}</p>
      {confirmed ? (
        <p className="pace pace--in_range">
          <CheckCircleIcon size={14} /> Em uso no painel da semana
        </p>
      ) : null}
      <form
        className="form form--inline"
        onSubmit={handleSubmit}
        onInput={(e) => {
          const form = e.currentTarget.elements as unknown as Record<string, HTMLInputElement>
          form.max_w.setCustomValidity('')
        }}
        aria-labelledby="z2-title"
      >
        {field('min_w', 'Mínimo (W)', suggested ? bike.min_w : current?.[0])}
        {field('max_w', 'Máximo (W)', suggested ? bike.max_w : current?.[1])}
        <button type="submit" className="button" disabled={saving}>
          {saving ? 'Salvando...' : 'Usar esta faixa'}
        </button>
      </form>
      {error ? (
        <p className="alert alert--error" role="alert">
          {error}
        </p>
      ) : null}
    </section>
  )
}
