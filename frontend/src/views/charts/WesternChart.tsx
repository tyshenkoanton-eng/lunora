// Западный чертёж (Ш-01): круг 12 секторов от асцендента, планеты на кольце,
// асцендент — жирная линия, середина неба — пунктир, линии аспектов. Клик по
// планете → разбор элемента (ключ ячейки western.<планета>.<дом>).
// Геометрия — числа SVG (не стили); цвета — только токены через currentColor.

const GLYPH: Record<string, string> = {
  Sun: '☉', Moon: '☽', Mercury: '☿', Venus: '♀', Mars: '♂',
  Jupiter: '♃', Saturn: '♄', Uranus: '♅', Neptune: '♆', Pluto: '♇',
}
const PLANET_RU: Record<string, string> = {
  Sun: 'Солнце', Moon: 'Луна', Mercury: 'Меркурий', Venus: 'Венера', Mars: 'Марс',
  Jupiter: 'Юпитер', Saturn: 'Сатурн', Uranus: 'Уран', Neptune: 'Нептун', Pluto: 'Плутон',
}

import type { WesternData } from './types'

const SIZE = 320
const C = SIZE / 2
const R_OUTER = 150
const R_PLANET = 116
const R_INNER = 86

// Экранный угол долготы: асцендент слева (запад), против часовой стрелки.
function screenAngle(lon: number, ascLon: number): number {
  return ((180 + (lon - ascLon)) * Math.PI) / 180
}
function pt(lon: number, ascLon: number, r: number): [number, number] {
  const a = screenAngle(lon, ascLon)
  return [C + r * Math.cos(a), C - r * Math.sin(a)]
}

export function WesternChart({
  data,
  onSelect,
}: {
  data: WesternData
  onSelect: (key: string, label: string) => void
}) {
  const ascLon = data.asc?.longitude ?? 0
  const houses = data.houses ?? []
  const planets = (data.planets ?? []).filter((p) => GLYPH[p.name])
  const posByName = new Map<string, [number, number]>()
  planets.forEach((p) => posByName.set(p.name, pt(p.longitude, ascLon, R_PLANET)))

  // Куспиды домов: реальные, если посчитаны; иначе 12 равных секторов от асцендента.
  const cusps = houses.length
    ? houses.map((h) => h.longitude)
    : Array.from({ length: 12 }, (_, i) => ascLon + i * 30)

  return (
    <svg
      viewBox={`0 0 ${SIZE} ${SIZE}`}
      role="img"
      aria-label="Натальный круг"
      style={{ width: '100%', maxWidth: '22rem', display: 'block', margin: '0 auto', color: 'var(--color-rule)' }}
    >
      <circle cx={C} cy={C} r={R_OUTER} fill="none" stroke="currentColor" strokeWidth={1} />
      <circle cx={C} cy={C} r={R_INNER} fill="none" stroke="currentColor" strokeWidth={1} />

      {/* Куспиды домов */}
      {cusps.map((lon, i) => {
        const [x1, y1] = pt(lon, ascLon, R_INNER)
        const [x2, y2] = pt(lon, ascLon, R_OUTER)
        return <line key={`c${i}`} x1={x1} y1={y1} x2={x2} y2={y2} stroke="currentColor" strokeWidth={0.75} />
      })}

      {/* Асцендент — жирная линия, MC — пунктир */}
      {data.asc && (() => {
        const [x, y] = pt(data.asc.longitude, ascLon, R_OUTER)
        return <line x1={C} y1={C} x2={x} y2={y} strokeWidth={2} style={{ stroke: 'var(--color-accent)' }} />
      })()}
      {data.mc && (() => {
        const [x, y] = pt(data.mc.longitude, ascLon, R_OUTER)
        return <line x1={C} y1={C} x2={x} y2={y} strokeWidth={1.5} strokeDasharray="4 3" style={{ stroke: 'var(--color-decor)' }} />
      })()}

      {/* Линии аспектов */}
      <g style={{ stroke: 'var(--school-west)' }} opacity={0.5}>
        {(data.aspects ?? []).map((a, i) => {
          const p1 = posByName.get(a.planet1)
          const p2 = posByName.get(a.planet2)
          if (!p1 || !p2) return null
          return <line key={`a${i}`} x1={p1[0]} y1={p1[1]} x2={p2[0]} y2={p2[1]} strokeWidth={0.75} />
        })}
      </g>

      {/* Планеты — кликабельны */}
      {planets.map((p) => {
        const [x, y] = posByName.get(p.name)!
        const house = p.house ?? 0
        const label = `${PLANET_RU[p.name] ?? p.name}${house ? ` · ${house} дом` : ''}`
        return (
          <g
            key={p.name}
            role="button"
            tabIndex={0}
            aria-label={label}
            onClick={() => onSelect(`western.${p.name.toLowerCase()}.${house}`, label)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') onSelect(`western.${p.name.toLowerCase()}.${house}`, label)
            }}
            style={{ cursor: 'pointer' }}
          >
            <circle cx={x} cy={y} r={13} strokeWidth={1} style={{ fill: 'var(--color-surface)', stroke: 'var(--color-rule)' }} />
            <text
              x={x}
              y={y}
              textAnchor="middle"
              dominantBaseline="central"
              style={{ fill: 'var(--color-text)', fontSize: '0.9rem', fontFamily: 'var(--type-family)' }}
            >
              {GLYPH[p.name]}
            </text>
          </g>
        )
      })}
    </svg>
  )
}
