import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { WeekSummary } from '../api/types'
import { emptyWeek } from '../test/fixtures'
import { GoalsCard } from './GoalsCard'

const bikeWeek = (): WeekSummary => ({
  ...emptyWeek(),
  sports: [
    {
      sport: 'bike',
      planned_distance_m: 0,
      actual_distance_m: 20000,
      actual_duration_s: 3600,
      planned_workouts: 0,
      completed_workouts: 0,
    },
  ],
})

describe('GoalsCard', () => {
  it('mostra o tempo de bike em Z2 e os trechos fortes no alvo', () => {
    const week = bikeWeek()
    week.goals = {
      bike: {
        z2_min_w: 110,
        z2_max_w: 130,
        in_s: 2700,
        above_s: 300,
        below_s: 600,
        unmeasured_s: 0,
      },
      easy_runs: {
        count: 2,
        distance_m: 18000,
        duration_s: 6300,
        pace_s_per_km: 350,
        avg_hr: 141.6,
      },
      hard_runs: {
        count: 2,
        unmeasured: 1,
        reps: 5,
        reps_in_range: 4,
        reps_fast: 1,
        reps_slow: 0,
        rep_pace_s_per_km: 249,
      },
    }
    render(<GoalsCard week={week} />)

    expect(screen.getByText('no alvo: 45:00 (75%)')).toBeInTheDocument()
    expect(screen.getByText('acima: 5:00 (8%)')).toBeInTheDocument()
    expect(screen.getByText('18 km · 5:50/km · FC 142')).toBeInTheDocument()
    expect(screen.getByText('4 de 5 trechos fortes no alvo · 4:09/km')).toBeInTheDocument()
    expect(screen.getByText(/1 treino sem uma volta por trecho/)).toBeInTheDocument()
    expect(screen.getByText('rápido: 1')).toBeInTheDocument()
  })

  it('diz onde confirmar a faixa quando falta a faixa de Z2', () => {
    render(<GoalsCard week={bikeWeek()} />)

    expect(screen.getByText(/Confirme sua faixa de Zona 2 em Evolução/)).toBeInTheDocument()
  })
})
