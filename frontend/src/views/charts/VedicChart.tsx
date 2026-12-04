import { useState } from 'react'
import type { ChartPlanet } from './types'

// Ведический чертёж (Ш-02): переключатель Квадрат (южноиндийский, знаки на
// фиксированных местах) / Ромбы (североиндийский, дома на фиксированных местах).
// Грахи кликабельны → разбор элемента (ключ vedic.bhava.<граха>.<дом>).

export interface VedicData {
  planets?: ChartPlanet[]
  lagna_sign?: string | null
}

const GLYPH: Record<string, string> = {
  Sun: '☉', Moon: '☽', Mars: '♂', Mercury: '☿', Jupiter: '♃',
  Venus: '♀', Saturn: '♄', Rahu: '☊', Ketu: '☋',
}
const GRAHA_RU: Record<string, string> = {
  Sun: 'Сурья (Солнце)', Moon: 'Чандра (Луна)', Mars: 'Мангала (Марс)',
  Mercury: 'Будха (Меркурий)', Jupiter: 'Гуру (Юпитер)', Venus: 'Шукра (Венера)',
  Saturn: 'Шани (Сатурн)', Rahu: 'Раху', Ketu: 'Кету',
}
// Знаки 1..12 (Овен..Рыбы) и их клетка в южноиндийском квадрате [row, col].
const SIGN_INDEX: Record<string, number> = {
  Aries: 1, Taurus: 2, Gemini: 3, Cancer: 4, Leo: 5, Virgo: 6,
  Libra: 7, Scorpio: 8, Sagittarius: 9, Capricorn: 10, Aquarius: 11, Pisces: 12,
}
const SOUTH_CELL: Record<number, [number, number]> = {
  12: [0, 0], 1: [0, 1], 2: [0, 2], 3: [0, 3],
  11: [1, 0], 4: [1, 3],
  10: [2, 0], 5: [2, 3],
  9: [3, 0], 8: [3, 1], 7: [3, 2], 6: [3, 3],
}
const SIGN_RU: Record<number, string> = {
  1: 'Овен', 2: 'Телец', 3: 'Близнецы', 4: 'Рак', 5: 'Лев', 6: 'Дева',
  7: 'Весы', 8: 'Скорпион', 9: 'Стрелец', 10: 'Козерог', 11: 'Водолей', 12: 'Рыбы',
}

const SIZE = 320
const CELL = SIZE / 4

type Select = (key: string, label: string) => void

function grahaLabel(p: ChartPlanet): string {
  const house = p.house ?? 0
  return `${GRAHA_RU[p.name] ?? p.name}${house ? ` · ${house} дом` : ''}`
}
function grahaKey(p: ChartPlanet): string {
  return `vedic.bhava.${p.name.toLowerCase()}.${p.house ?? 0}`
}

function SouthSquare({ data, onSelect }: { data: VedicData; onSelect: Select }) {
  const bySign = new Map<number, ChartPlanet[]>()
  for (const p of data.planets ?? []) {
    const idx = SIGN_INDEX[p.sign]
    if (!idx) continue
    const arr = bySign.get(idx) ?? []
    arr.push(p)
    bySign.set(idx, arr)
  }
  const lagnaIdx = data.lagna_sign ? SIGN_INDEX[data.lagna_sign] : 0

  return (
    <svg
      viewBox={`0 0 ${SIZE} ${SIZE}`}
      role="img"
      aria-label="Ведическая карта, южноиндийский квадрат"
      style={{ width: '100%', maxWidth: '22rem', display: 'block', margin: '0 auto', color: 'var(--color-rule)' }}
    >
      <rect x={1} y={1} width={SIZE - 2} height={SIZE - 2} fill="none" stroke="currentColor" strokeWidth={1} />
      {[1, 2, 3].map((i) => (
        <g key={i}>
          <line x1={i * CELL} y1={0} x2={i * CELL} y2={SIZE} stroke="currentColor" strokeWidth={0.75} />
          <line x1={0} y1={i * CELL} x2={SIZE} y2={i * CELL} stroke="currentColor" strokeWidth={0.75} />
        </g>
      ))}
      {/* центр 2×2 — заголовок */}
      <text x={SIZE / 2} y={SIZE / 2} textAnchor="middle" dominantBaseline="central" style={{ fill: 'var(--color-text-soft)', fontSize: '0.75rem' }}>
        D1 · раши
      </text>
      {Object.entries(SOUTH_CELL).map(([signStr, [row, col]]) => {
        const sign = Number(signStr)
        const x = col * CELL
        const y = row * CELL
        const grahas = bySign.get(sign) ?? []
        const isLagna = sign === lagnaIdx
        return (
          <g key={sign}>
            {isLagna && (
              <rect x={x + 2} y={y + 2} width={CELL - 4} height={CELL - 4} fill="none" strokeWidth={1.5} style={{ stroke: 'var(--color-accent)' }} />
            )}
            <text x={x + 5} y={y + 13} style={{ fill: 'var(--color-text-soft)', fontSize: '0.5625rem' }}>
              {isLagna ? `Асц · ${SIGN_RU[sign]}` : SIGN_RU[sign]}
            </text>
            <g transform={`translate(${x + CELL / 2 - ((grahas.length - 1) * 11) / 2}, ${y + CELL / 2 + 6})`}>
              {grahas.map((p, i) => (
                <text
                  key={p.name}
                  x={i * 11}
                  role="button"
                  tabIndex={0}
                  aria-label={grahaLabel(p)}
                  onClick={() => onSelect(grahaKey(p), grahaLabel(p))}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') onSelect(grahaKey(p), grahaLabel(p))
                  }}
                  textAnchor="middle"
                  style={{ cursor: 'pointer', fill: 'var(--color-text)', fontSize: '0.85rem' }}
                >
                  {GLYPH[p.name] ?? '•'}
                </text>
              ))}
            </g>
          </g>
        )
      })}
    </svg>
  )
}

function NorthDiamond({ data, onSelect }: { data: VedicData; onSelect: Select }) {
  // Дома фиксированы: 1 — верхний центр, против часовой стрелки. Грахи по дому.
  const S = SIZE
  const byHouse = new Map<number, ChartPlanet[]>()
  for (const p of data.planets ?? []) {
    const h = p.house ?? 0
    if (!h) continue
    const arr = byHouse.get(h) ?? []
    arr.push(p)
    byHouse.set(h, arr)
  }
  // Приблизительные центры 12 домов североиндийской карты (для подписи грах).
  const HC: Record<number, [number, number]> = {
    1: [S / 2, S / 4], 2: [S / 4, S / 8], 3: [S / 8, S / 4],
    4: [S / 4, S / 2], 5: [S / 8, (3 * S) / 4], 6: [S / 4, (7 * S) / 8],
    7: [S / 2, (3 * S) / 4], 8: [(3 * S) / 4, (7 * S) / 8], 9: [(7 * S) / 8, (3 * S) / 4],
    10: [(3 * S) / 4, S / 2], 11: [(7 * S) / 8, S / 4], 12: [(3 * S) / 4, S / 8],
  }
  return (
    <svg
      viewBox={`0 0 ${S} ${S}`}
      role="img"
      aria-label="Ведическая карта, североиндийские ромбы"
      style={{ width: '100%', maxWidth: '22rem', display: 'block', margin: '0 auto', color: 'var(--color-rule)' }}
    >
      <rect x={1} y={1} width={S - 2} height={S - 2} fill="none" stroke="currentColor" strokeWidth={1} />
      <line x1={0} y1={0} x2={S} y2={S} stroke="currentColor" strokeWidth={0.75} />
      <line x1={S} y1={0} x2={0} y2={S} stroke="currentColor" strokeWidth={0.75} />
      <polygon points={`${S / 2},0 ${S},${S / 2} ${S / 2},${S} 0,${S / 2}`} fill="none" stroke="currentColor" strokeWidth={0.75} />
      {Object.entries(HC).map(([hStr, [cx, cy]]) => {
        const h = Number(hStr)
        const grahas = byHouse.get(h) ?? []
        return (
          <g key={h}>
            <text x={cx} y={cy - 12} textAnchor="middle" style={{ fill: 'var(--color-text-soft)', fontSize: '0.5625rem' }}>
              {h}
            </text>
            <g transform={`translate(${cx - ((grahas.length - 1) * 11) / 2}, ${cy + 4})`}>
              {grahas.map((p, i) => (
                <text
                  key={p.name}
                  x={i * 11}
                  role="button"
                  tabIndex={0}
                  aria-label={grahaLabel(p)}
                  onClick={() => onSelect(grahaKey(p), grahaLabel(p))}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') onSelect(grahaKey(p), grahaLabel(p))
                  }}
                  textAnchor="middle"
                  style={{ cursor: 'pointer', fill: 'var(--color-text)', fontSize: '0.85rem' }}
                >
                  {GLYPH[p.name] ?? '•'}
                </text>
              ))}
            </g>
          </g>
        )
      })}
    </svg>
  )
}

export function VedicChart({ data, onSelect }: { data: VedicData; onSelect: Select }) {
  const [layout, setLayout] = useState<'square' | 'diamond'>('square')
  const items: { id: 'square' | 'diamond'; label: string }[] = [
    { id: 'square', label: 'Квадрат' },
    { id: 'diamond', label: 'Ромбы' },
  ]
  return (
    <div>
      <div
        style={{
          display: 'flex', gap: 'var(--space-1)', padding: 'var(--space-1)',
          background: 'var(--color-accent-bg)', borderRadius: 'var(--radius-md)',
          marginBottom: 'var(--space-4)', maxWidth: '16rem', marginInline: 'auto',
        }}
      >
        {items.map(({ id, label }) => {
          const on = id === layout
          return (
            <button
              key={id}
              type="button"
              onClick={() => setLayout(id)}
              style={{
                flex: 1, padding: 'var(--space-2)',
                border: on ? '1px solid var(--color-rule)' : '1px solid transparent',
                borderRadius: 'var(--radius-sm)',
                background: on ? 'var(--color-surface)' : 'transparent',
                color: on ? 'var(--color-text)' : 'var(--color-text-soft)',
                fontFamily: 'var(--type-family)', fontSize: 'calc(var(--type-base) * 0.875)',
                fontWeight: 600, cursor: 'pointer',
              }}
            >
              {label}
            </button>
          )
        })}
      </div>
      {layout === 'square' ? (
        <SouthSquare data={data} onSelect={onSelect} />
      ) : (
        <NorthDiamond data={data} onSelect={onSelect} />
      )}
    </div>
  )
}
