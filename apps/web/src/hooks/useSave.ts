import { useState } from 'react'

/** Estado de um formulário que salva na API: enviando e erro. */
export function useSave(onSaved: () => void) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function save(send: () => Promise<void>) {
    setSaving(true)
    setError(null)
    try {
      await send()
      onSaved()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível salvar')
    } finally {
      setSaving(false)
    }
  }

  return { saving, error, save }
}
