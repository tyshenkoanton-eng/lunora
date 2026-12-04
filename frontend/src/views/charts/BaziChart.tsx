// Чертёж Ба-Цзы (Ш-03): четыре столпа (час · день · месяц · год), ствол над
// ветвью со стихиями. Столп дня в рамке — дневной господин («это вы»). Клик по
// столпу дня → разбор (ключ bazi.day_pillar.<N>, 60 цзя-цзы). Баланс стихий.

export interface BaziPillar {
  stem?: string
  branch?: string
  element?: string
  yin_yang?: string
  animal?: string
}

export interface BaziData {
  year_pillar?: BaziPillar | null
  month_pillar?: BaziPillar | null
  day_pillar?: BaziPillar | null
  hour_pillar?: BaziPillar | null
  day_master?: string
  element_count8?: Record<string, number>
  pillars_not_computed?: string | null
}

type Select = (key: string, label: string) => void

// Небесные стволы: иероглиф → транслитерация и пиньинь-ключ трактовки.
const STEM_CHARS = ['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸']
const STEM_RU = ['Цзя', 'И', 'Бин', 'Дин', 'У', 'Цзи', 'Гэн', 'Синь', 'Жэнь', 'Гуй']
const STEM_PINYIN = ['jia', 'yi', 'bing', 'ding', 'wu', 'ji', 'geng', 'xin', 'ren', 'gui']
// Земные ветви: иероглиф → транслитерация и зверь.
const BRANCH_CHARS = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥']
const BRANCH_RU = ['Цзы', 'Чоу', 'Инь', 'Мао', 'Чэнь', 'Сы', 'У', 'Вэй', 'Шэнь', 'Ю', 'Сюй', 'Хай']
const BRANCH_ANIMAL = [
  'Крыса', 'Бык', 'Тигр', 'Кролик', 'Дракон', 'Змея',
  'Лошадь', 'Коза', 'Обезьяна', 'Петух', 'Собака', 'Свинья',
]
const ELEMENTS = ['Дерево', 'Огонь', 'Земля', 'Металл', 'Вода']

function stemIndex(ch?: string): number {
  return ch ? STEM_CHARS.indexOf(ch) : -1
}
function branchIndex(ch?: string): number {
  return ch ? BRANCH_CHARS.indexOf(ch) : -1
}
// Номер столпа 1…60 (0 = 甲子 → ключ .1): обращение (n%10, n%12).
function sexagenary(si: number, bi: number): number | null {
  if (si < 0 || bi < 0) return null
  return (((si * 6 - bi * 5) % 60) + 60) % 60 + 1
}

function PillarCard({
  title,
  pillar,
  isDay,
  onSelect,
}: {
  title: string
  pillar?: BaziPillar | null
  isDay?: boolean
  onSelect?: Select
}) {
  const framed = isDay
    ? { border: '2px solid var(--color-accent)' }
    : { border: '1px solid var(--color-rule)' }

  if (!pillar || !pillar.stem) {
    return (
      <div
        style={{
          flex: 1, minWidth: 0, padding: 'var(--space-3)', borderRadius: 'var(--radius-md)',
          border: '1px dashed var(--color-rule)', textAlign: 'center',
          color: 'var(--color-text-soft)', fontSize: 'calc(var(--type-base) * 0.75)', lineHeight: 1.4,
        }}
      >
        <div style={{ fontWeight: 600, marginBottom: 'var(--space-2)', color: 'var(--color-text)' }}>{title}</div>
        Нужно время рождения
      </div>
    )
  }

  const si = stemIndex(pillar.stem)
  const bi = branchIndex(pillar.branch)
  const stemRu = si >= 0 ? STEM_RU[si] : pillar.stem
  const branchRu = bi >= 0 ? BRANCH_RU[bi] : pillar.branch
  const animal = pillar.animal || (bi >= 0 ? BRANCH_ANIMAL[bi] : '')
  const n = sexagenary(si, bi)
  const clickable = isDay && n != null && onSelect
  const label = `Столп дня · ${stemRu}-${branchRu}`

  return (
    <div
      {...(clickable
        ? {
            role: 'button' as const,
            tabIndex: 0,
            onClick: () => onSelect!(`bazi.day_pillar.${n}`, label),
            onKeyDown: (e: React.KeyboardEvent) => {
              if (e.key === 'Enter' || e.key === ' ') onSelect!(`bazi.day_pillar.${n}`, label)
            },
          }
        : {})}
      style={{
        flex: 1, minWidth: 0, padding: 'var(--space-3)', borderRadius: 'var(--radius-md)',
        background: 'var(--color-surface)', textAlign: 'center',
        cursor: clickable ? 'pointer' : 'default', ...framed,
      }}
    >
      <div style={{ fontSize: 'calc(var(--type-base) * 0.75)', color: 'var(--color-text-soft)', marginBottom: 'var(--space-2)' }}>
        {isDay ? 'День · это вы' : title}
      </div>
      <div style={{ fontSize: 'calc(var(--type-base) * 1.75)', lineHeight: 1.1, color: 'var(--color-text)' }}>{pillar.stem}</div>
      <div style={{ fontSize: 'calc(var(--type-base) * 0.75)', color: 'var(--color-text-soft)', marginBottom: 'var(--space-2)' }}>
        {stemRu} · {pillar.element}{pillar.yin_yang ? ` ${pillar.yin_yang}` : ''}
      </div>
      <div style={{ fontSize: 'calc(var(--type-base) * 1.75)', lineHeight: 1.1, color: 'var(--color-text)' }}>{pillar.branch}</div>
      <div style={{ fontSize: 'calc(var(--type-base) * 0.75)', color: 'var(--color-text-soft)' }}>
        {branchRu}{animal ? ` · ${animal}` : ''}
      </div>
    </div>
  )
}

function ElementBalance({ counts }: { counts: Record<string, number> }) {
  const max = Math.max(1, ...ELEMENTS.map((e) => counts[e] ?? 0))
  return (
    <div style={{ marginTop: 'var(--space-5)' }}>
      <div style={{ fontSize: 'calc(var(--type-base) * 0.875)', fontWeight: 600, color: 'var(--color-text)', marginBottom: 'var(--space-3)' }}>
        Баланс стихий
      </div>
      {ELEMENTS.map((e) => {
        const v = counts[e] ?? 0
        return (
          <div key={e} style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)', marginBottom: 'var(--space-2)' }}>
            <span style={{ width: '4.5rem', flexShrink: 0, fontSize: 'calc(var(--type-base) * 0.8125)', color: 'var(--color-text-soft)' }}>{e}</span>
            <span style={{ flex: 1, height: '0.5rem', borderRadius: 'var(--radius-sm)', background: 'var(--color-accent-bg)', overflow: 'hidden' }}>
              <span style={{ display: 'block', height: '100%', width: `${(v / max) * 100}%`, background: 'var(--color-accent)' }} />
            </span>
            <span style={{ width: '1.5rem', flexShrink: 0, textAlign: 'right', fontSize: 'calc(var(--type-base) * 0.8125)', color: 'var(--color-text)' }}>{v}</span>
          </div>
        )
      })}
    </div>
  )
}

export function BaziChart({ data, onSelect }: { data: BaziData; onSelect: Select }) {
  // Традиционный порядок слева направо: час · день · месяц · год.
  const cols: { title: string; pillar?: BaziPillar | null; isDay?: boolean }[] = [
    { title: 'Час', pillar: data.hour_pillar },
    { title: 'День', pillar: data.day_pillar, isDay: true },
    { title: 'Месяц', pillar: data.month_pillar },
    { title: 'Год', pillar: data.year_pillar },
  ]
  return (
    <div>
      <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
        {cols.map((c) => (
          <PillarCard key={c.title} title={c.title} pillar={c.pillar} isDay={c.isDay} onSelect={onSelect} />
        ))}
      </div>
      {data.element_count8 && <ElementBalance counts={data.element_count8} />}
    </div>
  )
}

// Экспорт карт транслитерации для таблицы положений в экране школы.
export { STEM_CHARS, STEM_RU, STEM_PINYIN, BRANCH_CHARS, BRANCH_RU, BRANCH_ANIMAL }
