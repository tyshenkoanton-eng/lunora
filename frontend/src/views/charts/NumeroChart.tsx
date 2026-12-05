// Чертёж нумерологии (Ш-04): квадрат Пифагора (психоматрица Александрова) 3×3
// с кнопками линий (прототип 02-report.html, dateContourPane): строки —
// треугольники слева, столбцы — треугольники сверху, остриё в квадрат.
// Диагонали — списком под квадратом (как в прототипе, раздел «Диагонали»).
// Тап по клетке → numerology.pythagorean.quantity.<цифра>; тап по линии →
// numerology.line.<id> (трактовок линий пока нет — честная заглушка). Спека: клетка nc2.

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

// Линии: id ↔ движок LINE_* (§5.4), имена и цифры — по прототипу.
const COLS: { id: string; label: string }[] = [
  { id: 'col_1', label: 'Самооценка · 1·2·3' },
  { id: 'col_2', label: 'Быт и труд · 4·5·6' },
  { id: 'col_3', label: 'Талант · 7·8·9' },
]
const ROWS: { id: string; label: string }[] = [
  { id: 'row_1', label: 'Целеустремлённость · 1·4·7' },
  { id: 'row_2', label: 'Качество семьянина · 2·5·8' },
  { id: 'row_3', label: 'Стабильность · 3·6·9' },
]
const DIAGS: { id: string; title: string; sub: string; label: string }[] = [
  { id: 'diag_down', title: 'Характер · Логика · Память', sub: 'Диагональ 1 · 5 · 9', label: 'Потребность в смысле · 1·5·9' },
  { id: 'diag_up', title: 'Везение · Логика · Интерес', sub: 'Диагональ 7 · 5 · 3', label: 'Темперамент · 3·5·7' },
]

// Треугольники-кнопки линий: остриё в квадрат, углы скруглены (strokeLinejoin round).
const TRI: Record<'down' | 'right', { vb: string; points: string }> = {
  down: { vb: '0 0 14 11', points: '1,1 13,1 7,10' },
  right: { vb: '0 0 11 14', points: '1,1 1,13 10,7' },
}

function TriBtn({ dir, label, onClick }: { dir: 'down' | 'right'; label: string; onClick: () => void }) {
  const t = TRI[dir]
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      onClick={onClick}
      className="numline-tri"
      style={{
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        width: '100%', height: '100%', padding: 0, border: 'none',
        background: 'none', cursor: 'pointer', borderRadius: 'var(--radius-sm)',
      }}
    >
      <svg viewBox={t.vb} style={{ width: '0.8rem', height: '0.8rem', display: 'block' }} aria-hidden>
        <polygon
          points={t.points}
          strokeLinejoin="round"
          strokeWidth={2}
          style={{ fill: 'var(--color-text-soft)', stroke: 'var(--color-text-soft)' }}
        />
      </svg>
    </button>
  )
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
  const line = (id: string, label: string) => onSelect(`numerology.line.${id}`, label)

  return (
    <div style={{ maxWidth: '20rem', margin: '0 auto' }}>
      <p style={{ fontSize: 'calc(var(--type-base) * 0.75)', color: 'var(--color-text-soft)', textAlign: 'center', lineHeight: 1.45, margin: '0 0 var(--space-3)' }}>
        Клетка — разбор цифры. Треугольник — разбор линии: слева строки, сверху столбцы.
      </p>
      {/* Гаттер: полоса столбцов сверху, полоса строк слева, сам квадрат. */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'var(--space-5) 1fr',
          gridTemplateRows: 'var(--space-5) 1fr',
          gap: 'var(--space-2)',
        }}
      >
        <div />
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 'var(--space-2)' }}>
          {COLS.map((c) => (
            <TriBtn key={c.id} dir="down" label={c.label} onClick={() => line(c.id, c.label)} />
          ))}
        </div>
        <div style={{ display: 'grid', gridTemplateRows: 'repeat(3, 1fr)', gap: 'var(--space-2)' }}>
          {ROWS.map((r) => (
            <TriBtn key={r.id} dir="right" label={r.label} onClick={() => line(r.id, r.label)} />
          ))}
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 'var(--space-2)' }}>
          {GRID.map((digit) => (
            <Cell key={digit} digit={digit} count={Number(counts[String(digit)] ?? 0)} onSelect={onSelect} />
          ))}
        </div>
      </div>

      {/* Диагонали — списком под квадратом (прототип: раздел «Диагонали»). */}
      <div style={{ fontSize: 'calc(var(--type-base) * 0.75)', fontWeight: 700, letterSpacing: '0.04em', textTransform: 'uppercase', color: 'var(--color-text-soft)', margin: 'var(--space-5) 0 var(--space-2)' }}>
        Диагонали
      </div>
      {DIAGS.map((d) => (
        <button
          key={d.id}
          type="button"
          onClick={() => line(d.id, d.label)}
          style={{
            display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            width: '100%', textAlign: 'left', gap: 'var(--space-3)',
            padding: 'var(--space-3)', marginBottom: 'var(--space-2)',
            border: '1px solid var(--color-rule)', borderRadius: 'var(--radius-md)',
            background: 'var(--color-surface)', cursor: 'pointer',
            fontFamily: 'var(--type-family)',
          }}
        >
          <span>
            <span style={{ display: 'block', fontSize: 'var(--type-base)', color: 'var(--color-text)' }}>{d.title}</span>
            <span style={{ display: 'block', fontSize: 'calc(var(--type-base) * 0.8125)', color: 'var(--color-text-soft)' }}>{d.sub}</span>
          </span>
          <span aria-hidden style={{ color: 'var(--color-text-soft)' }}>›</span>
        </button>
      ))}
    </div>
  )
}
