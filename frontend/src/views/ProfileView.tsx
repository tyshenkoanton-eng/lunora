import { useEffect, useMemo, useState } from 'react'
import { Button, Card, Divider, Skeleton, type SchoolId } from '../ui'
import { api } from '../hooks/useApi'

// Порядок тем TORDER (spec/themes.md): им же определяется «Следующая тема».
// title + q (подпись-вопрос) — дословно из THEMES/TQ прототипа 02-report.html.
const THEMES: { id: string; title: string; q: string }[] = [
  { id: 'tCharacter', title: 'Характер и внутренний мир', q: 'Кто вы, когда никто не смотрит' },
  { id: 'tMind', title: 'Мышление и решения', q: 'Как вы думаете и принимаете решения' },
  { id: 'tLove', title: 'Отношения и любовь', q: 'Почему с одними легко, а с другими нет' },
  { id: 'tWork', title: 'Работа и карьера', q: 'Что вам подходит, а что разрушает' },
  { id: 'tTalent', title: 'Таланты и способности', q: 'Что даётся вам легче, чем другим' },
  { id: 'tMoney', title: 'Деньги и достаток', q: 'Как вы зарабатываете, тратите и копите' },
  { id: 'tEnergy', title: 'Энергия и здоровье', q: 'Откуда берутся силы и куда уходят' },
  { id: 'tFamily', title: 'Семья и род', q: 'Что связывает вас с близкими и родом' },
  { id: 'tPurpose', title: 'Путь и предназначение', q: 'Куда вы движетесь и зачем' },
  { id: 'tPeriod', title: 'Периоды жизни', q: 'Какой сейчас период и в чём его особенность' },
  { id: 'tCrisis', title: 'Кризисы и переломы', q: 'Как вы проходите трудные времена' },
]

// Минималистичные иконки тем (одна фигура, линия 1.3, без заливки) — из TICON прототипа.
const TICON: Record<string, string> = {
  tCharacter: 'M10 10m-7.2 0a7.2 7.2 0 1 0 14.4 0a7.2 7.2 0 1 0 -14.4 0 M10 10m-2.4 0a2.4 2.4 0 1 0 4.8 0a2.4 2.4 0 1 0 -4.8 0',
  tMind: 'M10 17V11.6 M10 11.6 5.8 7.4M10 11.6l4.2-4.2 M5 6m-1.9 0a1.9 1.9 0 1 0 3.8 0a1.9 1.9 0 1 0 -3.8 0 M15 6m-1.9 0a1.9 1.9 0 1 0 3.8 0a1.9 1.9 0 1 0 -3.8 0',
  tLove: 'M7.4 10m-4.6 0a4.6 4.6 0 1 0 9.2 0a4.6 4.6 0 1 0 -9.2 0 M12.6 10m-4.6 0a4.6 4.6 0 1 0 9.2 0a4.6 4.6 0 1 0 -9.2 0',
  tWork: 'M2.8 8.2a1.6 1.6 0 0 1 1.6-1.6h11.2a1.6 1.6 0 0 1 1.6 1.6v6.4a1.6 1.6 0 0 1-1.6 1.6H4.4a1.6 1.6 0 0 1-1.6-1.6z M7.6 6.6V5.2a1.4 1.4 0 0 1 1.4-1.4h2a1.4 1.4 0 0 1 1.4 1.4v1.4',
  tTalent: 'M3.2 5.2h5a2.4 2.4 0 0 1 1.8.8 2.4 2.4 0 0 1 1.8-.8h5v9.6h-5a2.4 2.4 0 0 0-1.8.8 2.4 2.4 0 0 0-1.8-.8h-5z M10 6v9.6',
  tMoney: 'M10 10m-7.2 0a7.2 7.2 0 1 0 14.4 0a7.2 7.2 0 1 0 -14.4 0 M10 5.6v8.8M7.8 8.2h3.6a1.8 1.8 0 0 1 0 3.6H8.6',
  tEnergy: 'M11.4 2.8 4.6 11.2h4.4l-1 6 6.8-8.4h-4.4z',
  tFamily: 'M10 17.2V9.4M10 9.4 5.6 5.4M10 9.4l4.4-4M10 9.4V3.2',
  tPurpose: 'M10 10m-7.2 0a7.2 7.2 0 1 0 14.4 0a7.2 7.2 0 1 0 -14.4 0 M13.2 6.8 11.4 11.4 6.8 13.2 8.6 8.6z',
  tPeriod: 'M2.8 10h14.4 M7.6 10m-1.8 0a1.8 1.8 0 1 0 3.6 0a1.8 1.8 0 1 0 -3.6 0 M2.8 6.4v7.2M17.2 6.4v7.2',
  tCrisis: 'M10 2.8 3.4 9.4l3.4 1.2-1.6 6.6 7.2-7.2-3.4-1.2z',
}

function ThemeIcon({ id }: { id: string }) {
  return (
    <svg
      viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth={1.3}
      strokeLinecap="round" strokeLinejoin="round" aria-hidden
      style={{ width: 'var(--space-5)', height: 'var(--space-5)', flexShrink: 0, color: 'var(--color-text-soft)' }}
    >
      <path d={TICON[id] ?? ''} />
    </svg>
  )
}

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

interface PortraitData {
  portrait: string
  claims?: string[]
}

// Карусель тезисов о человеке (прототип pclaims): один тезис на экране,
// точки снизу, автосмена каждые 6 с. Автосмена отключается при
// prefers-reduced-motion и когда тезис один. Точки — кнопки (доступность).
function ClaimsCarousel({ claims }: { claims: string[] }) {
  const [i, setI] = useState(0)
  const reduced = useMemo(
    () => typeof window !== 'undefined'
      && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches,
    [],
  )
  useEffect(() => {
    if (reduced || claims.length < 2) return
    const t = setInterval(() => setI((p) => (p + 1) % claims.length), 6000)
    return () => clearInterval(t)
  }, [reduced, claims.length])
  const cur = claims[Math.min(i, claims.length - 1)]
  return (
    <Card style={{ marginBottom: 'var(--space-5)' }}>
      <div
        aria-live="polite"
        style={{
          minHeight: 'calc(var(--type-base) * 3.2)',
          display: 'flex', alignItems: 'center',
          fontSize: 'calc(var(--type-base) * 1.0625)', lineHeight: 1.45,
        }}
      >
        {cur}
      </div>
      {claims.length > 1 && (
        <div style={{ display: 'flex', gap: 'var(--space-2)', marginTop: 'var(--space-3)' }}>
          {claims.map((_, n) => (
            <button
              key={n}
              type="button"
              aria-label={`Тезис ${n + 1} из ${claims.length}`}
              aria-current={n === i}
              onClick={() => setI(n)}
              style={{
                width: 'var(--space-2)', height: 'var(--space-2)', padding: 0,
                border: 'none', borderRadius: 'var(--radius-pill)', cursor: 'pointer',
                background: n === i ? 'var(--color-accent)' : 'var(--color-rule)',
              }}
            />
          ))}
        </div>
      )}
    </Card>
  )
}

function ThemeRow({ id, title, q, onClick }: { id: string; title: string; q: string; onClick?: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      style={{
        display: 'flex',
        alignItems: 'center',
        width: '100%',
        textAlign: 'left',
        gap: 'var(--space-4)',
        padding: 'var(--space-4)',
        border: '1px solid var(--color-rule)',
        borderRadius: 'var(--radius-md)',
        background: 'var(--color-surface)',
        color: 'var(--color-text)',
        cursor: 'pointer',
        fontFamily: 'var(--type-family)',
        marginBottom: 'var(--space-3)',
      }}
    >
      <ThemeIcon id={id} />
      <span style={{ flex: 1, minWidth: 0 }}>
        <span style={{ display: 'block', fontSize: 'var(--type-base)', fontWeight: 600 }}>{title}</span>
        <span style={{ display: 'block', fontSize: 'calc(var(--type-base) * 0.8125)', color: 'var(--color-text-soft)', marginTop: 'var(--space-1)' }}>{q}</span>
      </span>
      <span aria-hidden style={{ color: 'var(--color-text-soft)', flexShrink: 0 }}>›</span>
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
  name,
  onOpenTheme,
  onOpenSchool,
  onOpenSettings,
}: {
  userId: string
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

  // Аватар из Telegram — его фото, если доступно (photo_url в initDataUnsafe.user);
  // иначе нейтральный плейсхолдер с первой буквой имени (НЕ знак зодиака — в прототипе
  // Л-01 знака в шапке нет).
  const photoUrl = typeof window !== 'undefined'
    ? window.Telegram?.WebApp?.initDataUnsafe?.user?.photo_url
    : undefined
  const initial = name.trim().charAt(0).toUpperCase() || '☾'

  return (
    <div style={{ padding: 'var(--space-5)' }}>
      {/* Шапка: аватар · имя и фамилия · шестерёнка настроек */}
      <header style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-4)' }}>
        <div
          aria-hidden
          style={{
            width: 'var(--space-6)',
            height: 'var(--space-6)',
            borderRadius: 'var(--radius-pill)',
            border: '1px solid var(--color-rule)',
            background: photoUrl ? `center / cover no-repeat url("${photoUrl}")` : 'var(--color-accent-bg)',
            color: 'var(--color-accent)',
            fontWeight: 600,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            flexShrink: 0,
            overflow: 'hidden',
          }}
        >
          {photoUrl ? '' : initial}
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 'calc(var(--type-base) * var(--type-scale))', fontWeight: 600 }}>
            {name}
          </div>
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
            strokeLinecap="round"
            strokeLinejoin="round"
            style={{ width: 'var(--space-5)', height: 'var(--space-5)' }}
            aria-hidden
          >
            <circle cx="12" cy="12" r="3" />
            <path d="M19.4 13.5a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
          </svg>
        </button>
      </header>

      <Divider />

      {/* Три тезиса о человеке (прототип pclaims). Пока тезисов нет —
          честный запас: абзац «Коротко о вас» под тем же заголовком. */}
      {loading ? (
        <Card style={{ marginBottom: 'var(--space-5)' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
            <Skeleton />
            <Skeleton width="90%" />
            <Skeleton width="70%" />
          </div>
        </Card>
      ) : portrait?.claims && portrait.claims.length > 0 ? (
        <ClaimsCarousel claims={portrait.claims} />
      ) : (
        <Card style={{ marginBottom: 'var(--space-5)' }}>
          <div style={{ fontSize: 'calc(var(--type-base) * 0.75)', letterSpacing: '0.08em', textTransform: 'uppercase', color: 'var(--color-text-soft)', marginBottom: 'var(--space-3)' }}>
            Коротко о вас
          </div>
          {portrait?.portrait ? (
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
      )}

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
            <ThemeRow key={t.id} id={t.id} title={t.title} q={t.q} onClick={() => onOpenTheme?.(t.id)} />
          ))}
        </div>
      ) : (
        <div>
          {SCHOOLS.map((s) => (
            <div key={s.id} style={{ marginBottom: 'var(--space-3)' }}>
              <button
                type="button"
                onClick={() => onOpenSchool?.(s.id)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 'var(--space-4)',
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
                <span style={{ flex: 1, minWidth: 0 }}>
                  <span style={{ display: 'block', fontSize: 'var(--type-base)', fontWeight: 600 }}>{s.name}</span>
                  <span style={{ display: 'block', fontSize: 'calc(var(--type-base) * 0.8125)', color: 'var(--color-text-soft)', marginTop: 'var(--space-1)' }}>
                    {s.blurb}
                  </span>
                </span>
                <span aria-hidden style={{ color: 'var(--color-text-soft)', flexShrink: 0 }}>›</span>
              </button>
            </div>
          ))}
          {/* Ориентир по школам — дословно из блока .orient прототипа. */}
          <div style={{ marginTop: 'var(--space-4)', display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', fontSize: 'calc(var(--type-base) * 0.875)', color: 'var(--color-text-soft)', lineHeight: 1.5 }}>
            <p style={{ margin: 0 }}>У каждой школы свой взгляд и свой способ расчёта.</p>
            <p style={{ margin: 0 }}><b style={{ color: 'var(--color-text)' }}>Западная</b> смотрит, где стояли планеты, и раскладывает их по областям жизни. Лучше всего она говорит о характере и отношениях.</p>
            <p style={{ margin: 0 }}><b style={{ color: 'var(--color-text)' }}>Ведическая</b> берёт те же планеты, но считает от другой точки. Только она делит жизнь на периоды с датами.</p>
            <p style={{ margin: 0 }}><b style={{ color: 'var(--color-text)' }}>Ба-Цзы</b> планеты не использует совсем. Она смотрит на баланс пяти стихий в момент рождения и говорит о запасе сил и выносливости.</p>
            <p style={{ margin: 0 }}><b style={{ color: 'var(--color-text)' }}>Нумерология</b> работает не с небом, а с числами даты и имени. Лучше всего ей даются быт, семья и конкретные черты.</p>
          </div>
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
