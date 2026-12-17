import { fireEvent, render } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { Dialog } from './Dialog'

describe('Dialog', () => {
  it('dá um título com id próprio a cada diálogo', () => {
    const { container } = render(
      <>
        <Dialog title="A" open={false} onClose={() => {}}>
          a
        </Dialog>
        <Dialog title="B" open={false} onClose={() => {}}>
          b
        </Dialog>
      </>,
    )
    const [a, b] = container.querySelectorAll('dialog')
    expect(a.getAttribute('aria-labelledby')).not.toBe(b.getAttribute('aria-labelledby'))
    expect(document.getElementById(b.getAttribute('aria-labelledby')!)).toHaveTextContent('B')
    expect(a).toHaveAttribute('closedby', 'any')
  })

  it('fecha ao pressionar e soltar fora quando o navegador não tem closedby', () => {
    const onClose = vi.fn()
    const { container } = render(
      <Dialog title="A" open onClose={onClose}>
        a
      </Dialog>,
    )
    const dialog = container.querySelector('dialog')!
    // jsdom não tem closedby e o retângulo do diálogo é 0x0: (50, 50) fica fora.
    fireEvent.pointerDown(dialog, { clientX: 50, clientY: 50 })
    fireEvent.pointerUp(dialog, { clientX: 50, clientY: 50 })
    expect(onClose).toHaveBeenCalledOnce()

    // Seleção que começa dentro e termina fora não fecha.
    fireEvent.pointerDown(dialog, { clientX: 0, clientY: 0 })
    fireEvent.pointerUp(dialog, { clientX: 50, clientY: 50 })
    expect(onClose).toHaveBeenCalledOnce()
  })
})
