import type { ReactNode } from 'react'

/**
 * Честная заглушка «считаемости»: клик по элементу всегда срабатывает, но где
 * текста ещё нет — показываем это прямо, не выдумывая. Единый вид для всех школ.
 */
export function CoverageNote({ children }: { children?: ReactNode }) {
  return (
    <p
      style={{
        fontFamily: 'var(--type-family)',
        fontSize: 'calc(var(--type-base) * 0.9375)',
        color: 'var(--color-text-soft)',
        background: 'var(--color-accent-bg)',
        border: '1px solid var(--color-rule)',
        borderRadius: 'var(--radius-md)',
        padding: 'var(--space-3) var(--space-4)',
        margin: 0,
        lineHeight: 1.5,
      }}
    >
      {children ?? 'Этот элемент посчитан, но ещё не разобран. Мы добавим разбор позже — выдумывать не станем.'}
    </p>
  )
}
