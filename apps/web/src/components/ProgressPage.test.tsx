import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { RaceReport, ZonesReport } from '../api/types'
import { jsonResponse, mockFetch, renderWithSWR } from '../test/render'
import { ProgressPage } from './ProgressPage'
import { RaceForm } from './RaceForm'

const zones: ZonesReport = {
  hr_max: { run_bpm: 186, bike_bpm: 180, observed_on: '2026-12-01' },
  bike: {
    status: 'ready',
    rides: 6,
    blocks: 30,
    top_bpm: 147,
    highest_bpm: 152,
    min_w: 100,
    max_w: 133,
    margin_w: 14,
  },
  bike_z2: null,
  run: { easy_max_bpm: 146, hard_min_bpm: 174, margin_bpm: 10 },
  reference_bpm: 135,
  progress: [
    { month: '2026-11-01', watts: 104, blocks: 12 },
    { month: '2026-12-01', watts: 110, blocks: 18 },
  ],
}

const race: RaceReport = {
  race: { distance_m: 10000, date: '2027-01-01', goal_s: 2900 },
  prediction: {
    time_s: 3044,
    margin_s: 299,
    weekly_km: 30,
    effort: { date: '2026-12-10', distance_m: 5000, duration_s: 1450, hr_pct: 84, hard: false },
  },
  limiter: { kind: 'consistency', gap_days: 9, fatigue_k: null },
}

const noRace: RaceReport = { race: null, prediction: null, limiter: null }

function setup(z: ZonesReport, r: RaceReport) {
  const fetchMock = mockFetch({
    '/api/zones': () => jsonResponse(z),
    '/api/race': () => jsonResponse(r),
    '/api/garmin/sync': () => jsonResponse({ created: [], skipped: [], errors: {} }),
  })
  const onChanged = vi.fn()
  renderWithSWR(<ProgressPage today="2026-12-22" onChanged={onChanged} />)
  return { fetchMock, onChanged, user: userEvent.setup() }
}

const sent = (fetchMock: ReturnType<typeof mockFetch>, url: string) =>
  fetchMock.mock.calls
    .filter(([u, init]) => u === url && init?.method === 'PUT')
    .map(([, init]) => JSON.parse(String(init?.body)))

describe('ProgressPage', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('mostra a previsão com margem, meta, ressalva e o que limita', async () => {
    setup(zones, race)

    expect(await screen.findByText('50:44')).toBeInTheDocument()
    expect(screen.getByText('± 4:59 · 5:04/km')).toBeInTheDocument()
    expect(screen.getByText('Meta dentro da margem, faltam 2:24')).toBeInTheDocument()
    expect(screen.getByText(/84% da FC máxima/)).toBeInTheDocument()
    expect(screen.getByText(/9 dias seguidos sem correr/)).toBeInTheDocument()
    expect(screen.getByText(/faltam 10 dias/)).toBeInTheDocument()
  })

  it('só usa a faixa de Z2 depois de confirmar', async () => {
    const { fetchMock, onChanged, user } = setup(zones, noRace)

    expect(await screen.findByText('Confirme sua faixa')).toBeInTheDocument()
    expect(screen.getByText(/teto de 133 W, com margem de ± 14 W/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Usar esta faixa' }))

    expect(sent(fetchMock, '/api/zones/bike-z2')).toEqual([{ min_w: 100, max_w: 133 }])
    expect(onChanged).toHaveBeenCalledOnce()
  })

  it('não envia uma faixa invertida', async () => {
    const { fetchMock, user } = setup(zones, noRace)

    const max = await screen.findByLabelText('Máximo (W)')
    await user.clear(max)
    await user.type(max, '90')
    await user.click(screen.getByRole('button', { name: 'Usar esta faixa' }))

    expect(sent(fetchMock, '/api/zones/bike-z2')).toEqual([])
    expect(max).toBeInvalid()
  })

  it('diz qual pedal falta quando a FC não chegou ao teto', async () => {
    const bike = { ...zones.bike!, status: 'needs_harder' as const, highest_bpm: 135 }
    setup({ ...zones, bike }, noRace)

    expect(await screen.findByText(/suba 15 W a cada 4 min até passar de 147 bpm/)).toBeVisible()
  })

  it('salva a prova com o tempo desejado em segundos', async () => {
    const fetchMock = mockFetch({ '/api/race': () => jsonResponse(null, 204) })
    const user = userEvent.setup()
    renderWithSWR(<RaceForm race={null} today="2026-12-22" onSaved={vi.fn()} />)

    await user.selectOptions(screen.getByLabelText('Distância'), 'Meia maratona')
    await user.type(screen.getByLabelText('Data'), '2027-03-14')
    const goal = screen.getByLabelText(/Tempo desejado/)
    const submit = screen.getByText('Salvar prova')
    await user.type(goal, '105')
    await user.click(submit)
    expect(sent(fetchMock, '/api/race')).toEqual([])

    await user.clear(goal)
    await user.type(goal, '1:45:00')
    await user.click(submit)
    expect(sent(fetchMock, '/api/race')).toEqual([
      { distance_m: 21097, date: '2027-03-14', goal_s: 6300 },
    ])
  })

  it('relê 16 semanas da Garmin', async () => {
    const { fetchMock, user } = setup(zones, noRace)
    await user.click(await screen.findByRole('button', { name: 'Reler 16 semanas' }))

    expect(fetchMock).toHaveBeenCalledWith('/api/garmin/sync?start=2026-09-01', { method: 'POST' })
  })
})
