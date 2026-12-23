import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { emptyWeek, weekWithWorkouts } from './test/fixtures'
import { jsonResponse, mockFetch, renderWithSWR } from './test/render'

describe('App', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date(2026, 10, 20, 12))
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it('não dá nota quando a intensidade não pode ser avaliada', async () => {
    const week = weekWithWorkouts()
    const item = week.days[1].workouts[0]
    item.status = 'unrated'
    item.comparison = { ...item.comparison!, adherence_pct: null, status: 'unrated' }
    mockFetch({ '/api/weeks/': () => jsonResponse(week) })
    renderWithSWR(<App />)

    expect(await screen.findByText('Intensidade não avaliada')).toBeInTheDocument()
    expect(screen.queryByText('0%')).not.toBeInTheDocument()
  })

  it('mostra o estado vazio com uma ação única quando não há plano', async () => {
    mockFetch({ '/api/weeks/': () => jsonResponse(emptyWeek()) })

    renderWithSWR(<App />)

    expect(await screen.findByText('Comece colando o treino da semana')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Colar treino planejado' })).toBeInTheDocument()
  })

  it('mostra aderência, treino pendente e lista da semana', async () => {
    mockFetch({ '/api/weeks/': () => jsonResponse(weekWithWorkouts()) })

    renderWithSWR(<App />)

    expect(await screen.findByText('50%')).toBeInTheDocument()
    expect(screen.getByText(/1 de 2 treinos feitos · 43:20 de treino/)).toBeInTheDocument()
    expect(screen.getByText('Corrida: 8 km de 16 km')).toBeInTheDocument()
    expect(screen.getByText('Falta registrar')).toBeInTheDocument()
    expect(screen.getByText('Cumprido')).toBeInTheDocument()
    expect(screen.getByText('Não feito')).toBeInTheDocument()
    expect(screen.getByText('100%')).toBeInTheDocument()
  })

  it('recolhe o menu lateral mantendo os nomes das visões', async () => {
    mockFetch({ '/api/weeks/': () => jsonResponse(emptyWeek()) })
    renderWithSWR(<App />)

    await userEvent.click(screen.getByRole('button', { name: 'Recolher menu' }))

    expect(screen.getByRole('button', { name: 'Expandir menu' })).toHaveAttribute(
      'aria-expanded',
      'false',
    )
    expect(screen.getByRole('button', { name: 'Estatísticas' })).toBeInTheDocument()
  })

  it('navega para a semana anterior', async () => {
    const fetchMock = mockFetch({ '/api/weeks/': () => jsonResponse(weekWithWorkouts()) })
    const user = userEvent.setup()

    renderWithSWR(<App />)
    await user.click(await screen.findByRole('button', { name: 'Semana anterior' }))

    expect(fetchMock).toHaveBeenCalledWith('/api/weeks/2026-11-09', undefined)
  })

  it('mostra estatísticas e precisão do histórico', async () => {
    const week = weekWithWorkouts()
    mockFetch({
      '/api/weeks/': () => jsonResponse(week),
      '/api/stats': () =>
        jsonResponse({
          planned_workouts: 2,
          done: 1,
          partial: 0,
          unrated: 0,
          missed: 1,
          planned_distance_m: 16000,
          matched_distance_m: 8000,
          adherence_pct: 50,
          distance_error_pct: 0,
          pace: { in_range: 1, fast: 0, slow: 0 },
          weeks: [week],
        }),
    })
    const user = userEvent.setup()

    renderWithSWR(<App />)
    await user.click(await screen.findByRole('button', { name: 'Estatísticas' }))

    expect(await screen.findByText('Aderência geral')).toBeInTheDocument()
    expect(screen.getByText(/deixou de fazer 1 de 2 treinos/)).toBeInTheDocument()
    expect(screen.getByText('no alvo: 1 (100%)')).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: /Intervalado/ })).toBeInTheDocument()
  })

  it('mostra a prontidão de hoje com os dados da Garmin', async () => {
    mockFetch({
      '/api/weeks/': () => jsonResponse(weekWithWorkouts()),
      '/api/garmin/wellness': () =>
        jsonResponse({
          // Responde com o dia pedido, como a API real.
          date: String(vi.mocked(fetch).mock.lastCall?.[0]).split('day=')[1],
          readiness: 'easy',
          signals: [
            { key: 'hrv', level: 'good', message: 'VFC equilibrada: 70 ms.' },
            { key: 'sleep', level: 'critical', message: 'Sono: 5h00 de 8h00 necessárias.' },
          ],
          resting_hr_baseline: 50,
          hrv_range: [55, 80],
          vo2max: 55,
          vo2max_change: 0.4,
          days: [
            {
              date: '2026-11-20',
              resting_hr: 51,
              hrv_last_night: 70,
              hrv_status: 'BALANCED',
              sleep_s: 18000,
              sleep_score: 55,
              sleep_need_s: 28800,
              body_battery_max: 70,
              stress_avg: 30,
              steps: 4000,
              levels: { sleep: 'critical', hrv: 'good' },
            },
            {
              date: '2026-11-19',
              resting_hr: 50,
              hrv_last_night: 72,
              hrv_status: 'BALANCED',
              sleep_s: 28800,
              sleep_score: 85,
              sleep_need_s: 28800,
              body_battery_max: 90,
              stress_avg: 25,
              steps: 9000,
              levels: {},
            },
          ],
        }),
    })
    const user = userEvent.setup()

    renderWithSWR(<App />)
    await user.click(await screen.findByRole('button', { name: 'Saúde' }))

    expect(await screen.findByText('Dia de treino leve')).toBeInTheDocument()
    expect(screen.getByText(/1 de 2 sinais bons/)).toBeInTheDocument()
    expect(
      within(screen.getByRole('region', { name: /^Sinais/ })).getByText('Alerta'),
    ).toBeInTheDocument()
    // Cada valor da tabela diz se é bom ou ruim, em texto além da cor.
    expect(screen.getByRole('cell', { name: '55 (Alerta)' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '5h00' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '76 a 100 (alto)' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Garmin: estresse' })).toBeInTheDocument()

    // Escolher um dia na tabela busca a prontidão daquele dia.
    await user.click(screen.getByRole('button', { name: '19 de nov' }))
    expect(await screen.findByText('Prontidão de 19 de nov')).toBeInTheDocument()
    expect(fetch).toHaveBeenLastCalledWith('/api/garmin/wellness?day=2026-11-19', undefined)
    expect(screen.getByRole('button', { name: 'Hoje' })).toBeInTheDocument()
  })

  it('mostra erro quando a API falha', async () => {
    mockFetch({ '/api/weeks/': () => jsonResponse({ detail: 'fora do ar' }, 500) })

    renderWithSWR(<App />)

    expect(await screen.findByRole('alert')).toHaveTextContent('fora do ar')
  })
})
