// Чертёж нумерологии (Ш-04): квадрат Пифагора (психоматрица Александрова) 3×3.
// Клетка содержит повтор своей цифры по дате рождения; тап по клетке → разбор
// (ключ numerology.pythagorean.quantity.<цифра>). Клетка nc2 по спеке schools.md.

export interface PythagorasSquare {
  cells?: Record<string, number>
  working_numbers?: number[]
  era?: string
}

export interface NumeroData {
  pythagoras?: PythagorasSquare | null
  life_path?: number
  birthday_number?: number
  square_not_computed?: string | null
}

type Select = (key: string, label: string) => void

// Цифра клетки → сфера психоматрицы (канон Александрова).
const SPHERE: Record<number, string> = {
  1: 'Характер', 2: 'Энергия', 3: 'Интерес',
  4: 'Здоровье', 5: 'Логика', 6: 'Труд',
  7: 'Удача', 8: 'Долг', 9: 'Память',
}

// Раскладка психоматрицы: столбцы 1-2-3 / 4-5-6 / 7-8-9, строки сверху вниз.
// Клетка в позиции (строка r, столбец c) = c*3 + r + 1.
const GRID: number[] = []
for (let r = 0; r < 3; r++) {
  for (let c = 0; c < 3; c++) GRID.push(c * 3 + r + 1)
}

function Cell({ digit, count, onSelect }: { digit: number; count: number; onSelect: Select }) {
  const label = `${SPHERE[digit]} · цифра ${digit}`
  const repeat = count > 0 ? String(digit).repeat(count) : '—'
  return (
    <div
      role="button"
      tabIndex={0}
      aria-label={label}
      onClick={() => onSelect(`numerology.pythagorean.quantity.${digit}`, label)}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') onSelect(`numerology.pythagorean.quantity.${digit}`, label)
      }}
      style={{
        aspectRatio: '1', display: 'flex', flexDirection: 'column',
        alignItems: 'center', justifyContent: 'center', gap: 'var(--space-1)',
        border: '1px solid var(--color-rule)', borderRadius: 'var(--radius-md)',
        background: count > 0 ? 'var(--color-surface)' : 'var(--color-accent-bg)',
        cursor: 'pointer', textAlign: 'center',
      }}
    >
      <span style={{ fontSize: 'calc(var(--type-base) * 1.25)', letterSpacing: '0.05em', color: count > 0 ? 'var(--color-text)' : 'var(--color-text-soft)', wordBreak: 'break-all', lineHeight: 1.1 }}>
        {repeat}
      </span>
      <span style={{ fontSize: 'calc(var(--type-base) * 0.6875)', color: 'var(--color-text-soft)' }}>
        {SPHERE[digit]}
      </span>
    </div>
  )
}

export function NumeroChart({ data, onSelect }: { data: NumeroData; onSelect: Select }) {
  const sq = data.pythagoras
  if (!sq || data.square_not_computed) {
    return (
      <div
        style={{
          padding: 'var(--space-5)', border: '1px solid var(--color-rule)',
          borderRadius: 'var(--radius-md)', background: 'var(--color-accent-bg)',
          color: 'var(--color-text-soft)', lineHeight: 1.5,
        }}
      >
        Квадрат Пифагора для этой даты пока не считается по принятой конвенции
        (даты после 2000 года — отдельное правило). Покажем, как только оно формализовано.
      </div>
    )
  }
  const counts = sq.cells ?? {}
  return (
    <div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 'var(--space-2)', maxWidth: '20rem', margin: '0 auto' }}>
        {GRID.map((digit) => (
          <Cell key={digit} digit={digit} count={Number(counts[String(digit)] ?? 0)} onSelect={onSelect} />
        ))}
      </div>
    </div>
  )
}
