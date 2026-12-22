import { useState } from 'react'
import { useSWRConfig } from 'swr'
import { deletePlannedWorkout, raceKey, statsKey, zonesKey } from './api/client'
import { ActivityUpload } from './components/ActivityUpload'
import { AdherenceHero } from './components/AdherenceHero'
import { CoachCard } from './components/CoachCard'
import { DayList } from './components/DayList'
import { Dialog } from './components/Dialog'
import { DistanceChart } from './components/DistanceChart'
import { EmptyWeek } from './components/EmptyWeek'
import { GarminSync } from './components/GarminSync'
import { GoalsCard } from './components/GoalsCard'
import { HealthPage } from './components/HealthPage'
import { NextAction } from './components/NextAction'
import { PlanForm } from './components/PlanForm'
import { ProgressPage } from './components/ProgressPage'
import { StatsPage } from './components/StatsPage'
import { TodayCard } from './components/TodayCard'
import { useWeek } from './hooks/useWeek'
import { addDays, formatShortDate, toIsoDate } from './lib/format'
import { CalendarIcon } from './icons/src/icons/calendar'
import { ChartBarsIcon } from './icons/src/icons/chart-bars'
import { ChevronLeftIcon } from './icons/src/icons/chevron-left'
import { ChevronRightIcon } from './icons/src/icons/chevron-right'
import { ClipboardIcon } from './icons/src/icons/clipboard'
import { GaugeIcon } from './icons/src/icons/gauge'
import { HeartPulseIcon } from './icons/src/icons/heart-pulse'
import { SidebarIcon } from './icons/src/icons/sidebar'
import { UploadIcon } from './icons/src/icons/upload'

type Panel = 'plan' | 'upload' | null
type View = 'week' | 'stats' | 'progress' | 'health'

function App() {
  const [today] = useState(() => toIsoDate(new Date()))
  const [day, setDay] = useState(today)
  const [panel, setPanel] = useState<Panel>(null)
  const [collapsed, setCollapsed] = useState(false)
  const [view, setView] = useState<View>('week')
  const { data: week, error, isLoading } = useWeek(day)
  const { mutate } = useSWRConfig()

  const refreshWeeks = () =>
    mutate(
      (key) =>
        typeof key === 'string' &&
        (key.startsWith('/weeks/') || [statsKey, zonesKey, raceKey].includes(key)),
    )

  async function handleDelete(id: number) {
    await deletePlannedWorkout(id)
    await refreshWeeks()
  }

  const firstFreeDay =
    week?.days.find((d) => d.workouts.length === 0 && d.date >= today)?.date ?? today

  return (
    <div className={collapsed ? 'shell shell--collapsed' : 'shell'}>
      <aside className="sidebar">
        <div className="sidebar__top">
          <div className="brand">
            <img className="brand__mark" src="/favicon.svg" alt="" width={28} height={28} />
            <h1 className="sidebar__label">Treinos</h1>
          </div>
          <button
            type="button"
            className="button button--secondary sidebar__toggle"
            aria-expanded={!collapsed}
            aria-label={collapsed ? 'Expandir menu' : 'Recolher menu'}
            title={collapsed ? 'Expandir menu' : 'Recolher menu'}
            onClick={() => setCollapsed((c) => !c)}
          >
            <SidebarIcon size={18} />
          </button>
        </div>
        <nav className="sidebar__nav" aria-label="Visão">
          <button
            type="button"
            className="button button--ghost"
            aria-pressed={view === 'week'}
            title={collapsed ? 'Semana' : undefined}
            onClick={() => setView('week')}
          >
            <CalendarIcon size={18} />
            <span className="sidebar__label">Semana</span>
          </button>
          <button
            type="button"
            className="button button--ghost"
            aria-pressed={view === 'stats'}
            title={collapsed ? 'Estatísticas' : undefined}
            onClick={() => setView('stats')}
          >
            <ChartBarsIcon size={18} />
            <span className="sidebar__label">Estatísticas</span>
          </button>
          <button
            type="button"
            className="button button--ghost"
            aria-pressed={view === 'progress'}
            title={collapsed ? 'Evolução' : undefined}
            onClick={() => setView('progress')}
          >
            <GaugeIcon size={18} />
            <span className="sidebar__label">Evolução</span>
          </button>
          <button
            type="button"
            className="button button--ghost"
            aria-pressed={view === 'health'}
            title={collapsed ? 'Saúde' : undefined}
            onClick={() => setView('health')}
          >
            <HeartPulseIcon size={18} />
            <span className="sidebar__label">Saúde</span>
          </button>
        </nav>
      </aside>
      <div className="app">
        <header className="topbar">
          <div>
            {view === 'week' && week ? (
              <nav className="week-nav" aria-label="Semana">
                <button
                  type="button"
                  className="button button--ghost"
                  onClick={() => setDay(addDays(week.week_start, -7))}
                  aria-label="Semana anterior"
                >
                  <ChevronLeftIcon size={18} />
                </button>
                <span>
                  {formatShortDate(week.week_start)} – {formatShortDate(week.week_end)}
                </span>
                <button
                  type="button"
                  className="button button--ghost"
                  onClick={() => setDay(addDays(week.week_start, 7))}
                  aria-label="Próxima semana"
                >
                  <ChevronRightIcon size={18} />
                </button>
                {day !== today ? (
                  <button
                    type="button"
                    className="button button--ghost"
                    onClick={() => setDay(today)}
                  >
                    Hoje
                  </button>
                ) : null}
              </nav>
            ) : null}
          </div>
          <div className="topbar__actions">
            <GarminSync onSynced={refreshWeeks} />
            <button
              type="button"
              className="button button--secondary"
              onClick={() => setPanel('plan')}
            >
              <ClipboardIcon size={18} />
              Colar treino
            </button>
            <button type="button" className="button" onClick={() => setPanel('upload')}>
              <UploadIcon size={18} />
              Enviar atividade
            </button>
          </div>
        </header>

        <main>
          {view === 'stats' ? (
            <StatsPage onAddPlan={() => setPanel('plan')} />
          ) : view === 'progress' ? (
            <ProgressPage today={today} onChanged={refreshWeeks} />
          ) : view === 'health' ? (
            <HealthPage />
          ) : error ? (
            <p className="alert alert--error" role="alert">
              Não foi possível carregar a semana: {error.message}
            </p>
          ) : isLoading || !week ? (
            <p role="status">Carregando...</p>
          ) : week.planned_workouts === 0 &&
            week.days.every((d) => d.extra_activities.length === 0) ? (
            <EmptyWeek onAddPlan={() => setPanel('plan')} />
          ) : (
            <div className="grid">
              <AdherenceHero week={week} />
              <NextAction week={week} today={today} onUpload={() => setPanel('upload')} />
              <GoalsCard week={week} />
              <TodayCard />
              <CoachCard key={week.week_start} day={week.week_start} />
              <DistanceChart days={week.days} />
              <DayList days={week.days} today={today} onDelete={handleDelete} />
            </div>
          )}
        </main>

        <Dialog
          title="Colar treino planejado"
          open={panel === 'plan'}
          onClose={() => setPanel(null)}
        >
          <PlanForm defaultDate={firstFreeDay} onSaved={refreshWeeks} />
        </Dialog>
        <Dialog title="Enviar atividades" open={panel === 'upload'} onClose={() => setPanel(null)}>
          <ActivityUpload onUploaded={refreshWeeks} />
        </Dialog>
      </div>
    </div>
  )
}

export default App
