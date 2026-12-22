import type {
  PlannedWorkout,
  PlannedWorkoutStructure,
  Race,
  Sport,
  TodayRecommendation,
  UploadResult,
  WeekSummary,
} from './types'

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '/api'

export class ApiError extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init)
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: unknown } | null
    const detail = typeof body?.detail === 'string' ? body.detail : `Erro ${response.status}`
    throw new ApiError(detail)
  }
  return response.status === 204 ? (undefined as T) : ((await response.json()) as T)
}

const json = (body: unknown, method = 'POST'): RequestInit => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

export const fetcher = <T>(path: string) => request<T>(path)

export const weekKey = (day: string) => `/weeks/${day}`

export const statsKey = '/stats'

export const zonesKey = '/zones'

export const raceKey = '/race'

export const wellnessKey = (day: string) => `/garmin/wellness?day=${day}`

export const previewPlan = (text: string) =>
  request<PlannedWorkoutStructure[]>('/planned-workouts/preview', json({ text }))

export const createPlannedWorkout = (scheduled_date: string, text: string, sport: Sport) =>
  request<PlannedWorkout>('/planned-workouts', json({ scheduled_date, text, sport }))

export const deletePlannedWorkout = (id: number) =>
  request<void>(`/planned-workouts/${id}`, { method: 'DELETE' })

export function uploadActivities(files: File[]) {
  const form = new FormData()
  for (const file of files) form.append('files', file)
  return request<UploadResult>('/activities/upload', { method: 'POST', body: form })
}

export const analyzeWeek = (day: string) =>
  request<{ analysis: string }>(`/weeks/${day}/analysis`, { method: 'POST' })

export const recommendToday = (sport: 'bike' | 'run') =>
  request<TodayRecommendation>(`/recommendation/today?sport=${sport}`, { method: 'POST' })

export const confirmBikeZ2 = (min_w: number, max_w: number) =>
  request<void>('/zones/bike-z2', json({ min_w, max_w }, 'PUT'))

export const saveHrMax = (hr_max: number | null) =>
  request<void>('/zones/hr-max', json({ hr_max }, 'PUT'))

export const saveRace = (race: Race) => request<void>('/race', json(race, 'PUT'))

/** Sem data de início, a API busca os últimos 7 dias. */
export const syncGarmin = (start?: string) =>
  request<UploadResult>(start ? `/garmin/sync?start=${start}` : '/garmin/sync', { method: 'POST' })

export type { WeekSummary }
