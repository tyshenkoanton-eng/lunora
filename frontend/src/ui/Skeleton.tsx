export function Skeleton({
  width = '100%',
  height = 'var(--space-5)',
}: {
  width?: string
  height?: string
}) {
  return (
    <span
      className="lu-skeleton"
      aria-hidden
      style={{ display: 'block', width, height }}
    />
  )
}
