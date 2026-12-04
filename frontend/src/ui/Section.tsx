import type { ReactNode } from 'react'

export function Section({
  title,
  children,
}: {
  title?: ReactNode
  children: ReactNode
}) {
  return (
    <section style={{ marginBottom: 'var(--space-6)' }}>
      {title != null && (
        <h2
          style={{
            fontFamily: 'var(--type-family)',
            fontSize: 'calc(var(--type-base) * var(--type-scale))',
            fontWeight: 600,
            letterSpacing: '-0.01em',
            lineHeight: 1.2,
            color: 'var(--color-text)',
            margin: '0 0 var(--space-3)',
          }}
        >
          {title}
        </h2>
      )}
      <div style={{ color: 'var(--color-text)', lineHeight: 1.5 }}>{children}</div>
    </section>
  )
}
