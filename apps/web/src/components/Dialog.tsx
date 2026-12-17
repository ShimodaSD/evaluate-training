import { useEffect, useId, useRef, type PointerEvent, type ReactNode } from 'react'
import { CloseIcon } from '../icons/src/icons/close'

interface Props {
  title: string
  open: boolean
  onClose: () => void
  children: ReactNode
}

// Safari ainda não tem closedby: o clique fora é tratado à mão só onde falta suporte.
const supportsClosedBy =
  typeof HTMLDialogElement !== 'undefined' && 'closedBy' in HTMLDialogElement.prototype

const isOutside = (e: PointerEvent<HTMLDialogElement>) => {
  const r = e.currentTarget.getBoundingClientRect()
  return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom
}

/** Modal nativo (<dialog>): foco, Esc, clique fora e fundo vêm do navegador. */
export function Dialog({ title, open, onClose, children }: Props) {
  const ref = useRef<HTMLDialogElement>(null)
  const pressedOutside = useRef(false)
  const titleId = useId()

  useEffect(() => {
    const dialog = ref.current
    if (!dialog) return
    if (open && !dialog.open) dialog.showModal?.()
    if (!open && dialog.open) dialog.close?.()
  }, [open])

  return (
    <dialog
      ref={ref}
      className="dialog"
      onClose={onClose}
      aria-labelledby={titleId}
      {...{ closedby: 'any' }}
      // Pressionar e soltar fora: arrastar uma seleção de texto até o fundo não fecha.
      onPointerDown={(e) => {
        pressedOutside.current = isOutside(e)
      }}
      onPointerUp={(e) => {
        if (!supportsClosedBy && pressedOutside.current && isOutside(e)) onClose()
      }}
    >
      <header className="dialog__header">
        <h1 id={titleId}>{title}</h1>
        <button
          type="button"
          className="button button--ghost"
          onClick={onClose}
          aria-label="Fechar"
        >
          <CloseIcon size={18} />
        </button>
      </header>
      {open ? children : null}
    </dialog>
  )
}
