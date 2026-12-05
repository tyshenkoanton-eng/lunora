import { useEffect, useState } from 'react'
import { Button, Card, Divider, SchoolChip, Skeleton, type SchoolId } from '../ui'
import { api } from '../hooks/useApi'

// Порядок тем TORDER (spec/themes.md): им же определяется «Следующая тема».
const THEMES: { id: string; title: string }[] = [
  { id: 'tCharacter', title: 'Характер и внутренний мир' },
  { id: 'tMind', title: 'Мышление и решения' },
  { id: 'tLove', title: 'Отношения и любовь' },
  { id: 'tWork', title: 'Работа и карьера' },
  { id: 'tTalent', title: 'Таланты и способности' },
  { id: 'tMoney', title: 'Деньги и достаток' },
  { id: 'tEnergy', title: 'Энергия и здоровье' },
  { id: 'tFamily', title: 'Семья и род' },
  { id: 'tPurpose', title: 'Путь и предназначение' },
  { id: 'tPeriod', title: 'Периоды жизни' },
  { id: 'tCrisis', title: 'Кризисы и переломы' },
]

// Названия и подписи школ — дословно из прототипа (SCHOOLS в 02-report.html).
const SCHOOLS: { id: SchoolId; name: string; blurb: string }[] = [
  { id: 'west', name: 'Западная астрология', blurb: 'Колесо натальной карты · баллы планет' },
  { id: 'ved', name: 'Ведическая астрология', blurb: 'Раши-чарта · накшатры · периоды жизни' },
  { id: 'bazi', name: 'Ба-Цзы', blurb: 'Четыре столпа · баланс пяти стихий' },
  { id: 'num', name: 'Нумерология', blurb: 'Квадрат Пифагора · числа даты и имени' },
]

// Строка объёма — дословно по прототипу (scopeLine в 02-report.html): числа словами.
const N_NOM: Record<number, string> = {
  4: 'Четыре', 11: 'одиннадцать', 44: 'сорок четыре',
}
function pluralRazbor(n: number): string {
  const d10 = n % 10
  const d100 = n % 100
  if (d10 === 1 && d100 !== 11) return 'разбор'
  if (d10 >= 2 && d10 <= 4 && (d100 < 10 || d100 >= 20)) return 'разбора'
  return 'разборов'
}
function scopeLine(themes: number): string {
  const schools = 4
  const cells = schools * themes
  const nw = (n: number) => N_NOM[n] ?? String(n)
  return `${nw(schools)} школы · ${nw(themes)} тем · ${nw(cells)} ${pluralRazbor(cells)}`
}

const SUN_SYMBOL: Record<string, string> = {
  Aries: '♈', Taurus: '♉', Gemini: '♊', Cancer: '♋',
  Leo: '♌', Virgo: '♍', Libra: '♎', Scorpio: '♏',
  Sagittarius: '♐', Capricorn: '♑', Aquarius: '♒', Pisces: '♓',
}
const SUN_RU: Record<string, string> = {
  Aries: 'Овне', Taurus: 'Тельце', Gemini: 'Близнецах', Cancer: 'Раке',
  Leo: 'Льве', Virgo: 'Деве', Libra: 'Весах', Scorpio: 'Скорпионе',
  Sagittarius: 'Стрельце', Capricorn: 'Козероге', Aquarius: 'Водолее', Pisces: 'Рыбах',
}

interface PortraitData {
  portrait: string
}

function Row({ title, onClick }: { title: string; onClick?: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        width: '100%',
        textAlign: 'left',
        gap: 'var(--space-3)',
        padding: 'var(--space-4)',
        border: '1px solid var(--color-rule)',
        borderRadius: 'var(--radius-md)',
        background: 'var(--color-surface)',
        color: 'var(--color-text)',
        cursor: 'pointer',
        fontFamily: 'var(--type-family)',
        fontSize: 'var(--type-base)',
        marginBottom: 'var(--space-3)',
      }}
    >
      <span>{title}</span>
      <span aria-hidden style={{ color: 'var(--color-text-soft)' }}>›</span>
    </button>
  )
}

function SegTabs({
  value,
  onChange,
}: {
  value: 'themes' | 'schools'
  onChange: (v: 'themes' | 'schools') => void
}) {
  const items: { id: 'themes' | 'schools'; label: string }[] = [
    { id: 'themes', label: 'Темы' },
    { id: 'schools', label: 'Школы' },
  ]
  return (
    <div
      style={{
        display: 'flex',
        gap: 'var(--space-1)',
        padding: 'var(--space-1)',
        background: 'var(--color-accent-bg)',
        borderRadius: 'var(--radius-md)',
        marginBottom: 'var(--space-5)',
      }}
    >
      {items.map(({ id, label }) => {
        const on = id === value
        return (
          <button
            key={id}
            type="button"
            onClick={() => onChange(id)}
            style={{
              flex: 1,
              padding: 'var(--space-3)',
              border: on ? '1px solid var(--color-rule)' : '1px solid transparent',
              borderRadius: 'var(--radius-sm)',
              background: on ? 'var(--color-surface)' : 'transparent',
              color: on ? 'var(--color-text)' : 'var(--color-text-soft)',
              fontFamily: 'var(--type-family)',
              fontSize: 'var(--type-base)',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            {label}
          </button>
        )
      })}
    </div>
  )
}

export function ProfileView({
  userId,
  chartData,
  name,
  onOpenTheme,
  onOpenSchool,
  onOpenSettings,
}: {
  userId: string
  chartData: Record<string, unknown>
  name: string
  onOpenTheme?: (id: string) => void
  onOpenSchool?: (id: SchoolId) => void
  onOpenSettings?: () => void
}) {
  const [tab, setTab] = useState<'themes' | 'schools'>('themes')
  const [portrait, setPortrait] = useState<PortraitData | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let alive = true
    api<PortraitData>(`/api/portrait/${userId}`)
      .then((d) => alive && setPortrait(d))
      .catch(() => {})
      .finally(() => alive && setLoading(false))
    return () => {
      alive = false
    }
  }, [userId])

  const western = chartData?.western as
    | { planets?: Array<{ name: string; sign: string }> }
    | undefined
  const sun = western?.planets?.find((p) => p.name === 'Sun')
  const sunSign = sun?.sign ?? ''

  return (
    <div style={{ padding: 'var(--space-5)' }}>
      {/* Шапка: аватар · имя · шестерёнка */}
      <header style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-4)' }}>
        <div
          aria-hidden
          style={{
            width: 'var(--space-6)',
            height: 'var(--space-6)',
            borderRadius: 'var(--radius-pill)',
            border: '1px solid var(--color-rule)',
            background: 'var(--color-surface)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            flexShrink: 0,
          }}
        >
          {SUN_SYMBOL[sunSign] ?? '☽'}
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 'calc(var(--type-base) * var(--type-scale))', fontWeight: 600 }}>
            {name}
          </div>
          {sunSign && (
            <div style={{ fontSize: 'calc(var(--type-base) * 0.875)', color: 'var(--color-text-soft)' }}>
              Солнце в {SUN_RU[sunSign] ?? sunSign}
            </div>
          )}
        </div>
        <button
          type="button"
          aria-label="Настройки"
          onClick={onOpenSettings}
          style={{
            border: 'none',
            background: 'none',
            cursor: 'pointer',
            color: 'var(--color-text-soft)',
            padding: 'var(--space-2)',
          }}
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth={1.6}
            style={{ width: 'var(--space-5)', height: 'var(--space-5)' }}
            aria-hidden
          >
            <circle cx="12" cy="12" r="3.2" />
            <path d="M12 2.6v2.2M12 19.2v2.2M4.2 4.2l1.6 1.6M18.2 18.2l1.6 1.6M2.6 12h2.2M19.2 12h2.2M4.2 19.8l1.6-1.6M18.2 5.8l1.6-1.6" strokeLinecap="round" />
          </svg>
        </button>
      </header>

      <Divider />

      {/* Коротко о вас — синтез Луноры */}
      <Card style={{ marginBottom: 'var(--space-5)' }}>
        <div style={{ fontSize: 'calc(var(--type-base) * 0.75)', letterSpacing: '0.08em', textTransform: 'uppercase', color: 'var(--color-text-soft)', marginBottom: 'var(--space-3)' }}>
          Коротко о вас
        </div>
        {loading ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
            <Skeleton />
            <Skeleton width="90%" />
            <Skeleton width="70%" />
          </div>
        ) : portrait?.portrait ? (
          <div style={{ lineHeight: 1.6 }}>
            {portrait.portrait.split('\n\n').filter(Boolean).map((p, i) => (
              <p key={i} style={{ margin: i === 0 ? 0 : 'var(--space-3) 0 0' }}>{p}</p>
            ))}
          </div>
        ) : (
          <p style={{ margin: 0, color: 'var(--color-text-soft)' }}>
            Портрет собирается по вашей карте. Если он не появился — откройте экран позже.
          </p>
        )}
      </Card>

      <div style={{ fontSize: 'calc(var(--type-base) * 0.75)', letterSpacing: '0.08em', textTransform: 'uppercase', fontWeight: 700, color: 'var(--color-text-soft)', margin: 'var(--space-6) 0 var(--space-2)' }}>
        Подробно о вас
      </div>
      <div style={{ fontSize: 'calc(var(--type-base) * 0.8125)', color: 'var(--color-text-soft)', marginBottom: 'var(--space-4)' }}>
        {scopeLine(THEMES.length)}
      </div>

      <SegTabs value={tab} onChange={setTab} />

      {tab === 'themes' ? (
        <div>
          {THEMES.map((t) => (
            <Row key={t.id} title={t.title} onClick={() => onOpenTheme?.(t.id)} />
          ))}
        </div>
      ) : (
        <div>
          <p style={{ fontSize: 'calc(var(--type-base) * 0.875)', color: 'var(--color-text-soft)', margin: '0 0 var(--space-4)' }}>
            У каждой школы свой взгляд и свой чертёж — меры школ не складываются в один балл.
          </p>
          {SCHOOLS.map((s) => (
            <div key={s.id} style={{ marginBottom: 'var(--space-3)' }}>
              <button
                type="button"
                onClick={() => onOpenSchool?.(s.id)}
                style={{
                  display: 'block',
                  width: '100%',
                  textAlign: 'left',
                  padding: 'var(--space-4)',
                  border: '1px solid var(--color-rule)',
                  borderRadius: 'var(--radius-md)',
                  background: 'var(--color-surface)',
                  color: 'var(--color-text)',
                  cursor: 'pointer',
                }}
              >
                <div style={{ marginBottom: 'var(--space-2)' }}>
                  <SchoolChip school={s.id} label={s.name} />
                </div>
                <div style={{ fontSize: 'calc(var(--type-base) * 0.875)', color: 'var(--color-text-soft)' }}>
                  {s.blurb}
                </div>
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Футер действий */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', marginTop: 'var(--space-6)' }}>
        <Button variant="ghost" disabled>Скачать PDF (появится позже)</Button>
        <Button variant="ghost" disabled>Поделиться картой</Button>
        <Button variant="ghost" disabled>Пригласить друга</Button>
      </div>
    </div>
  )
}
