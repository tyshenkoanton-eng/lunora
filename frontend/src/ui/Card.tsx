import type { HTMLAttributes } from 'react'

export function Card({ style, ...rest }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      style={{
        background: 'var(--color-surface)',
        border: '1px solid var(--color-rule)',
        borderRadius: 'var(--radius-lg)',
        padding: 'var(--space-5)',
        color: 'var(--color-text)',
        ...style,
      }}
      {...rest}
    />
  )
}
