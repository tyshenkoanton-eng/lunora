import { SCHOOL_COLORS, type SchoolId } from './tokens'

const LABEL: Record<SchoolId, string> = {
  west: 'Западная',
  ved: 'Ведическая',
  bazi: 'Ба-Цзы',
  num: 'Нумерология',
}

/**
 * Метка школы: цветная точка ВСЕГДА с подписью (rules.color_not_alone —
 * цвет не несёт смысла в одиночку). Цвет школы берётся из токенов.
 */
export function SchoolChip({ school, label }: { school: SchoolId; label?: string }) {
  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 'var(--space-2)',
        fontFamily: 'var(--type-family)',
        fontSize: 'calc(var(--type-base) * 0.875)',
        color: 'var(--color-text)',
      }}
    >
      <span
        aria-hidden
        style={{
          width: 'var(--space-3)',
          height: 'var(--space-3)',
          borderRadius: 'var(--radius-pill)',
          background: SCHOOL_COLORS[school],
          flexShrink: 0,
        }}
      />
      {label ?? LABEL[school]}
    </span>
  )
}
