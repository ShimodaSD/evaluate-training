/** Formatação de distâncias, paces e datas para exibição em pt-BR. */
import type { PaceStatus, PlannedWorkout, RaceDistance, Sport } from '../api/types'

export const PACE_LABEL: Record<PaceStatus, string> = {
  in_range: 'no alvo',
  fast: 'rápido',
  slow: 'lento',
}

/** Com alvo em watts, "rápido" e "lento" não fazem sentido. */
export const POWER_LABEL: Record<PaceStatus, string> = {
  in_range: 'no alvo',
  fast: 'acima',
  slow: 'abaixo',
}

export const SPORT_LABEL: Record<Sport, string> = {
  run: 'Corrida',
  bike: 'Ciclismo',
  swim: 'Natação',
  other: 'Outro',
}

export const RACE_LABEL: Record<RaceDistance, string> = {
  5000: '5 km',
  10000: '10 km',
  21097: 'Meia maratona',
  42195: 'Maratona',
}

export function formatKm(meters: number): string {
  const km = meters / 1000
  return `${km.toLocaleString('pt-BR', { maximumFractionDigits: km < 10 ? 2 : 1 })} km`
}

export const formatPct = (part: number, total: number) =>
  `${total ? Math.round((100 * part) / total) : 0}%`

export function formatClock(totalSeconds: number): string {
  const s = Math.round(totalSeconds)
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = String(s % 60).padStart(2, '0')
  return h > 0 ? `${h}:${String(m).padStart(2, '0')}:${sec}` : `${m}:${sec}`
}

/** "1:45:00" ou "48:30" em segundos; null se não for um tempo. */
export function parseClock(text: string): number | null {
  if (!/^(\d{1,2}:)?[0-5]?\d:[0-5]\d$/.test(text.trim())) return null
  return text.split(':').reduce((total, part) => total * 60 + Number(part), 0)
}

const speed = (secondsPerKm: number) =>
  (3600 / secondsPerKm).toLocaleString('pt-BR', { maximumFractionDigits: 1 })

/** Pace em s/km exibido como o esporte usa: min/km, km/h ou min/100 m. */
export function formatPace(secondsPerKm: number | null, sport: Sport = 'run'): string {
  if (secondsPerKm == null) return '—'
  if (sport === 'bike') return `${speed(secondsPerKm)} km/h`
  if (sport === 'swim') return `${formatClock(secondsPerKm / 10)}/100m`
  return `${formatClock(secondsPerKm)}/km`
}

export function formatPaceRange(min: number | null, max: number | null, sport: Sport = 'run') {
  if (min == null) return '—'
  if (max == null || max === min) return formatPace(min, sport)
  // No ciclismo o pace mais lento (max) é a menor velocidade.
  if (sport === 'bike') return `${speed(max)}–${speed(min)} km/h`
  if (sport === 'swim') return `${formatClock(min / 10)}–${formatClock(max / 10)}/100m`
  return `${formatClock(min)}–${formatClock(max)}/km`
}

export function formatPower(min: number | null, max: number | null = min): string {
  if (min == null) return '—'
  return max == null || max === min ? `${Math.round(min)} W` : `${min}–${max} W`
}

/** Tamanho do treino planejado: distância ou, nos treinos só por tempo, a duração. */
export function formatPlanned({ total_distance_m, structure }: PlannedWorkout): string {
  const range = structure.estimated_duration_s
  return total_distance_m === 0 && range
    ? formatClock((range[0] + range[1]) / 2)
    : formatKm(total_distance_m)
}

/** Datas ISO (AAAA-MM-DD) tratadas como datas locais, sem fuso. */
export function parseDate(iso: string): Date {
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d)
}

export function toIsoDate(date: Date): string {
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}-${m}-${d}`
}

export function addDays(iso: string, days: number): string {
  const date = parseDate(iso)
  date.setDate(date.getDate() + days)
  return toIsoDate(date)
}

const weekdayFormat = new Intl.DateTimeFormat('pt-BR', { weekday: 'short', day: '2-digit' })
const shortFormat = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: 'short' })

export const formatWeekday = (iso: string) => weekdayFormat.format(parseDate(iso)).replace('.', '')
export const formatShortDate = (iso: string) => shortFormat.format(parseDate(iso)).replace('.', '')

const monthFormat = new Intl.DateTimeFormat('pt-BR', { month: 'long', year: 'numeric' })
export const formatMonth = (iso: string) => monthFormat.format(parseDate(iso))
