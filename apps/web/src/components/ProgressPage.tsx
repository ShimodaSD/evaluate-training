import { useState } from 'react'
import useSWR from 'swr'
import { fetcher, raceKey, zonesKey } from '../api/client'
import type { RaceReport, ZonesReport } from '../api/types'
import { addDays, formatMonth } from '../lib/format'
import { Dialog } from './Dialog'
import { GarminSync } from './GarminSync'
import { HrMaxForm } from './HrMaxForm'
import { RaceCard } from './RaceCard'
import { RaceForm } from './RaceForm'
import { Z2Card } from './Z2Card'

const HISTORY_DAYS = 112

const SOURCES = [
  [
    'Zona 2 fica logo abaixo do primeiro limiar',
    'Sitko et al., 2025',
    'https://pubmed.ncbi.nlm.nih.gov/40010355/',
  ],
  [
    'Na bike, o primeiro limiar fica em 81,4 ± 3,9% da FC máxima',
    'Meixner et al., 2025',
    'https://pmc.ncbi.nlm.nih.gov/articles/PMC11986187/',
  ],
  [
    'Na corrida, os limiares ficam em 78,6% e 93,5% da FC máxima',
    'estudo com 1.272 pessoas',
    'https://pmc.ncbi.nlm.nih.gov/articles/PMC11829848/',
  ],
  [
    'A FC máxima na bike é cerca de 6 bpm menor que na corrida',
    'estudo com 143 triatletas',
    'https://pmc.ncbi.nlm.nih.gov/articles/PMC8955092/',
  ],
  [
    'Previsão de prova e volume semanal na maratona',
    'Vickers e Vertosick, 2016',
    'https://pmc.ncbi.nlm.nih.gov/articles/PMC5000509/',
  ],
  [
    'Margem de erro em 10 km e meia, medida com a previsão de um relógio',
    'estudo com 154 corredores',
    'https://www.frontiersin.org/articles/10.3389/fspor.2025.1517632/full',
  ],
  [
    'Custo de parar 7 dias ou mais, medido em maratonas',
    'Feely et al., 2023',
    'https://pmc.ncbi.nlm.nih.gov/articles/PMC9871827/',
  ],
] as const

/** Previsão de prova, zonas estimadas e watts na mesma FC ao longo dos meses. */
export function ProgressPage({ today, onChanged }: { today: string; onChanged: () => void }) {
  const zones = useSWR<ZonesReport, Error>(zonesKey, fetcher)
  const race = useSWR<RaceReport, Error>(raceKey, fetcher)
  const [editingRace, setEditingRace] = useState(false)

  const error = zones.error ?? race.error
  if (error)
    return (
      <p className="alert alert--error" role="alert">
        Não foi possível carregar a evolução: {error.message}
      </p>
    )
  if (!zones.data || !race.data) return <p role="status">Carregando...</p>

  const { hr_max: hrMax, run, reference_bpm: reference, progress } = zones.data
  return (
    <div className="grid">
      <RaceCard report={race.data} today={today} onEdit={() => setEditingRace(true)} />
      <Z2Card
        // Faixa nova confirmada ou estimada: o formulário recomeça com ela.
        key={`${zones.data.bike_z2}-${zones.data.bike?.min_w}-${zones.data.bike?.max_w}`}
        zones={zones.data}
        onSaved={onChanged}
      />

      <section className="card" aria-labelledby="hr-title">
        <h2 id="hr-title" className="card__label">
          FC máxima e zonas da corrida
        </h2>
        {run ? (
          <dl className="stats">
            <div>
              <dt>Rodagem (até o primeiro limiar)</dt>
              <dd>
                até {run.easy_max_bpm} bpm <span className="muted">± {run.margin_bpm}</span>
              </dd>
            </div>
            <div>
              <dt>Ritmo (entre os limiares)</dt>
              <dd>
                {run.easy_max_bpm} a {run.hard_min_bpm} bpm
              </dd>
            </div>
            <div>
              <dt>Tiros (acima do segundo limiar)</dt>
              <dd>acima de {run.hard_min_bpm} bpm</dd>
            </div>
          </dl>
        ) : null}
        <HrMaxForm key={hrMax?.run_bpm} hrMax={hrMax} onSaved={onChanged} />
      </section>

      {progress.length > 0 ? (
        <section className="card" aria-labelledby="progress-title">
          <h2 id="progress-title" className="card__label">
            Bike: potência a {reference} bpm
          </h2>
          <p>Mais watts com a mesma FC é sinal de base melhor. Calor e cansaço também mexem.</p>
          <div className="table-wrap" tabIndex={0} role="region" aria-label="Potência por mês">
            <table className="steps">
              <thead>
                <tr>
                  <th>Mês</th>
                  <th>Potência</th>
                  <th>Trechos de 4 min</th>
                </tr>
              </thead>
              <tbody>
                {progress.toReversed().map((p) => (
                  <tr key={p.month}>
                    <td>{formatMonth(p.month)}</td>
                    <td>{p.watts} W</td>
                    <td>{p.blocks}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}

      <section className="card" aria-labelledby="history-sync-title">
        <h2 id="history-sync-title" className="card__label">
          Histórico
        </h2>
        <p>
          Treinos importados antes desta tela não têm a FC segundo a segundo. Releia as últimas 16
          semanas uma vez; pode levar alguns minutos.
        </p>
        <GarminSync
          start={addDays(today, -HISTORY_DAYS)}
          label="Reler 16 semanas"
          onSynced={onChanged}
        />
      </section>

      <section className="card">
        <details>
          <summary>De onde vêm os números</summary>
          <ul>
            {SOURCES.map(([claim, study, url]) => (
              <li key={url}>
                {claim} (
                <a href={url} target="_blank" rel="noreferrer">
                  {study}
                </a>
                )
              </li>
            ))}
          </ul>
          <p className="muted">
            Os limiares variam bastante de pessoa para pessoa. Um teste de limiar em laboratório
            vale mais que estas estimativas.
          </p>
        </details>
      </section>

      <Dialog title="Sua prova" open={editingRace} onClose={() => setEditingRace(false)}>
        <RaceForm
          race={race.data.race}
          today={today}
          onSaved={() => {
            setEditingRace(false)
            onChanged()
          }}
        />
      </Dialog>
    </div>
  )
}
