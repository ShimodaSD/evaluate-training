import { useState } from 'react'
import { syncGarmin } from '../api/client'
import type { UploadResult } from '../api/types'
import { SyncIcon } from '../icons/src/icons/sync'
import { CheckCircleIcon } from '../icons/src/icons/check-circle'

interface Props {
  onSynced: () => void
  /** Início do período (AAAA-MM-DD); sem ele, os últimos 7 dias. */
  start?: string
  label?: string
}

/** Importa as atividades do Garmin Connect. */
export function GarminSync({ onSynced, start, label = 'Sincronizar Garmin' }: Props) {
  const [result, setResult] = useState<UploadResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [syncing, setSyncing] = useState(false)

  async function handleSync() {
    setSyncing(true)
    setError(null)
    setResult(null)
    try {
      setResult(await syncGarmin(start))
      onSynced()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Falha na sincronização')
    } finally {
      setSyncing(false)
    }
  }

  const failed = result ? Object.keys(result.errors).length : 0
  return (
    <div className="garmin-sync">
      <button
        type="button"
        className="button button--secondary"
        disabled={syncing}
        onClick={handleSync}
      >
        <SyncIcon size={18} />
        {syncing ? 'Sincronizando...' : label}
      </button>
      {error ? (
        <p className="alert alert--error" role="alert">
          {error}
        </p>
      ) : result ? (
        <p className="muted" role="status">
          <CheckCircleIcon size={14} /> {result.created.length} novas · {result.skipped.length} já
          importadas
          {failed > 0 ? ` · ${failed} com erro` : ''}
        </p>
      ) : null}
    </div>
  )
}
