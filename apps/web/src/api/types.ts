export type PaceStatus = 'in_range' | 'fast' | 'slow'
export type WorkoutStatus = 'done' | 'partial' | 'missed' | 'planned'

export interface PlannedStep {
  kind: 'step'
  name: string
  intensity: string | null
  distance_m: number | null
  duration_s: number | null
  pace_min_s_per_km: number | null
  pace_max_s_per_km: number | null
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
  actual_distance_m: number
  actual_duration_s: number
  actual_pace_s_per_km: number | null
  actual_avg_hr: number | null
  pace_status: PaceStatus | null
}

export interface WorkoutComparison {
  planned_distance_m: number
  actual_distance_m: number
  distance_ratio: number | null
  actual_pace_s_per_km: number | null
  pace_status: PaceStatus | null
  pace_in_range_ratio: number | null
  steps: StepComparison[] | null
  adherence_pct: number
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

export interface WeekSummary {
  week_start: string
  week_end: string
  planned_distance_m: number
  actual_distance_m: number
  planned_workouts: number
  completed_workouts: number
  adherence_pct: number | null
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
  missed: number
  planned_distance_m: number
  matched_distance_m: number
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
