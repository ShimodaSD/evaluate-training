/** Paces vêm sempre em s/km; o esporte só muda a exibição. */
export type Sport = 'run' | 'bike' | 'swim' | 'other'
export type PaceStatus = 'in_range' | 'fast' | 'slow'
export type WorkoutStatus = 'done' | 'partial' | 'unrated' | 'missed' | 'planned'

export interface PlannedStep {
  kind: 'step'
  name: string
  intensity: string | null
  distance_m: number | null
  duration_s: number | null
  pace_min_s_per_km: number | null
  pace_max_s_per_km: number | null
  power_min_w: number | null
  power_max_w: number | null
  zone_min: number | null
  zone_max: number | null
  is_rest: boolean
}

export interface RepeatBlock {
  kind: 'repeat'
  repeat: number
  steps: PlannedStep[]
}

export interface PlannedWorkoutStructure {
  blocks: (PlannedStep | RepeatBlock)[]
  total_distance_m: number
  estimated_duration_s: [number, number] | null
}

export interface PlannedWorkout {
  id: number
  scheduled_date: string
  title: string | null
  raw_text: string
  structure: PlannedWorkoutStructure
  total_distance_m: number
  sport: Sport
}

export interface Activity {
  id: number
  source: string
  file_name: string | null
  start_time: string
  activity_date: string
  distance_m: number
  duration_s: number
  avg_hr: number | null
  max_hr: number | null
  avg_power_w: number | null
  sport: Sport
  pace_s_per_km: number | null
}

export interface StepComparison {
  index: number
  name: string
  intensity: string | null
  is_rest: boolean
  planned_distance_m: number | null
  planned_duration_s: number | null
  target_pace_min_s_per_km: number | null
  target_pace_max_s_per_km: number | null
  target_power_min_w: number | null
  target_power_max_w: number | null
  actual_distance_m: number
  actual_duration_s: number
  actual_pace_s_per_km: number | null
  actual_avg_hr: number | null
  actual_avg_power_w: number | null
  pace_status: PaceStatus | null
}

export interface WorkoutComparison {
  planned_distance_m: number
  actual_distance_m: number
  distance_ratio: number | null
  duration_ratio: number | null
  actual_pace_s_per_km: number | null
  pace_status: PaceStatus | null
  pace_in_range_ratio: number | null
  steps: StepComparison[] | null
  /** null: volume cumprido, intensidade sem como avaliar. */
  adherence_pct: number | null
  status: WorkoutStatus
}

export interface PlannedVsDone {
  planned: PlannedWorkout
  activity: Activity | null
  comparison: WorkoutComparison | null
  status: WorkoutStatus
}

export interface DaySummary {
  date: string
  workouts: PlannedVsDone[]
  extra_activities: Activity[]
}

export interface SportTotals {
  sport: Sport
  planned_distance_m: number
  actual_distance_m: number
  actual_duration_s: number
  planned_workouts: number
  completed_workouts: number
}

export interface WeekGoals {
  /** null sem pedais na semana ou sem a faixa de Z2 confirmada. */
  bike: {
    z2_min_w: number
    z2_max_w: number
    in_s: number
    above_s: number
    below_s: number
    unmeasured_s: number
  } | null
  easy_runs: {
    count: number
    distance_m: number
    duration_s: number
    pace_s_per_km: number | null
    avg_hr: number | null
  } | null
  hard_runs: {
    count: number
    unmeasured: number
    reps: number
    reps_in_range: number
    reps_fast: number
    reps_slow: number
    rep_pace_s_per_km: number | null
  } | null
}

export interface WeekSummary {
  week_start: string
  week_end: string
  planned_workouts: number
  completed_workouts: number
  adherence_pct: number | null
  actual_duration_s: number
  sports: SportTotals[]
  goals: WeekGoals
  days: DaySummary[]
}

export interface UploadResult {
  created: Activity[]
  skipped: string[]
  errors: Record<string, string>
}

export interface TrainingStats {
  planned_workouts: number
  done: number
  partial: number
  unrated: number
  missed: number
  actual_duration_s: number
  adherence_pct: number | null
  distance_error_pct: number | null
  pace: Record<PaceStatus, number>
  weeks: WeekSummary[]
}

export type SignalLevel = 'good' | 'warning' | 'critical'
export type Readiness = 'ready' | 'easy' | 'recover'

export interface WellnessDay {
  date: string
  resting_hr: number | null
  hrv_last_night: number | null
  hrv_status: string | null
  sleep_s: number | null
  sleep_score: number | null
  sleep_need_s: number | null
  body_battery_max: number | null
  stress_avg: number | null
  steps: number | null
  levels: Partial<Record<string, SignalLevel>>
}

export interface WellnessReport {
  date: string
  readiness: Readiness | null
  signals: { key: string; level: SignalLevel; message: string }[]
  resting_hr_baseline: number | null
  hrv_range: [number, number] | null
  vo2max: number | null
  vo2max_change: number | null
  days: WellnessDay[]
}

export interface TodayRecommendation {
  readiness: 'alta' | 'moderada' | 'baixa'
  sport: Sport | 'rest'
  title: string
  duration_min: number | null
  workout: string
  reason: string
  unavailable: string[]
}

export type RaceDistance = 5000 | 10000 | 21097 | 42195

export interface Race {
  distance_m: RaceDistance
  date: string
  goal_s: number | null
}

export interface RaceReport {
  race: Race | null
  prediction: {
    time_s: number
    margin_s: number
    weekly_km: number
    effort: {
      date: string
      distance_m: number
      duration_s: number
      hr_pct: number | null
      /** false: a FC não mostra esforço máximo, então a previsão é só um piso. */
      hard: boolean
    }
  } | null
  limiter: {
    kind: 'consistency' | 'base' | 'speed' | 'balanced'
    gap_days: number | null
    fatigue_k: number | null
  } | null
}

export interface BikeZ2Estimate {
  status: 'ready' | 'needs_harder' | 'needs_data' | 'noisy'
  rides: number
  blocks: number
  top_bpm: number | null
  highest_bpm: number | null
  min_w: number | null
  max_w: number | null
  margin_w: number | null
}

export interface ZonesReport {
  /** observed_on null: informada por você. */
  hr_max: { run_bpm: number; bike_bpm: number; observed_on: string | null } | null
  bike: BikeZ2Estimate | null
  /** Faixa em uso, confirmada na tela ou vinda do .env. */
  bike_z2: [number, number] | null
  run: { easy_max_bpm: number; hard_min_bpm: number; margin_bpm: number } | null
  reference_bpm: number | null
  progress: { month: string; watts: number; blocks: number }[]
}
