export function Divider({ label }: { label?: string }) {
  if (label == null) {
    return (
      <hr
        style={{
          border: 0,
          borderTop: '1px solid var(--color-rule)',
          margin: 'var(--space-5) 0',
        }}
      />
    )
  }
  return (
    <div
      role="separator"
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 'var(--space-3)',
        margin: 'var(--space-5) 0',
        color: 'var(--color-text-soft)',
      }}
    >
      <span style={{ flex: 1, borderTop: '1px solid var(--color-rule)' }} />
      <span
        style={{
          fontFamily: 'var(--type-family)',
          fontSize: 'calc(var(--type-base) * 0.75)',
          letterSpacing: '0.08em',
          textTransform: 'uppercase',
        }}
      >
        {label}
      </span>
      <span style={{ flex: 1, borderTop: '1px solid var(--color-rule)' }} />
    </div>
  )
}
