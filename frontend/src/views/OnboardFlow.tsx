import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { CSSProperties, KeyboardEvent, ReactNode } from 'react'
import { Button } from '../ui'
import { api } from '../hooks/useApi'
import { MapPicker } from './MapPicker'

// ── Канонический онбординг (spec/onboarding.md, прототип 01-onboarding.html) ───────
// Четыре шага: ① Имя + пол → ② Место → ③ Дата/время → ④ Согласие → проверка (О-06)
// + экран расчёта-шоу (О-07). Голос строго на «вы». Токены — только из tokens.css
// (ADR-003): ни одного захардкоженного цвета/пикселя (сторож test_token_discipline).

type Step = 1 | 2 | 3 | 4 | 'calc'
type Sex = 'f' | 'm'
type Precision = 'exact' | 'approximate_30' | 'approximate' | 'unknown'

interface OnboardResult {
  user_id: string
  chart: Record<string, unknown>
}

interface GeoItem { name: string; lat: number; lon: number; timezone: string }

const MONTHS = [
  'января', 'февраля', 'марта', 'апреля', 'мая', 'июня',
  'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря',
]

// Подписи точности и их вклад в глубину (depth-model.md): точное +30, ±30 мин +20,
// ±3 часа +14, «не знаю» +0. Маппинг на enum движка (calc/types.BirthTimePrecision).
const PRECISIONS: { id: Precision; label: string; weight: number }[] = [
  { id: 'exact', label: 'Точно', weight: 30 },
  { id: 'approximate_30', label: '± 30 мин', weight: 20 },
  { id: 'approximate', label: '± 3 часа', weight: 14 },
  { id: 'unknown', label: 'Не знаю', weight: 0 },
]

const STEP_LABELS = ['Имя', 'Место', 'Дата', 'Согласие'] as const

// Шаги экрана расчёта-шоу (О-07) — осмысленные подписи, не «загрузка».
const CALC_STEPS = [
  'Строим карту неба',
  'Западная астрология',
  'Ведическая астрология',
  'Ба-Цзы',
  'Нумерология',
  'Сверяем школы',
  'Собираем разбор',
]

const CURRENT_YEAR = new Date().getFullYear()

// ── мелкие токенизированные примитивы ─────────────────────────────────────────

const fs = (k: number) => `calc(var(--type-base) * ${k})`

function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
      <span style={{ fontSize: fs(0.8125), color: 'var(--color-text-soft)', fontWeight: 600 }}>{label}</span>
      {children}
      {hint && <span style={{ fontSize: fs(0.75), color: 'var(--color-text-soft)' }}>{hint}</span>}
    </div>
  )
}

const inputStyle: CSSProperties = {
  width: '100%',
  fontFamily: 'var(--type-family)',
  fontSize: 'var(--type-base)',
  color: 'var(--color-text)',
  background: 'var(--color-surface)',
  border: '1px solid var(--color-rule)',
  borderRadius: 'var(--radius-md)',
  padding: 'var(--space-3)',
  outline: 'none',
}

function Segment<T extends string>(
  { options, value, onChange, ariaLabel }:
  { options: { id: T; label: string }[]; value: T | null; onChange: (v: T) => void; ariaLabel: string },
) {
  return (
    <div role="radiogroup" aria-label={ariaLabel} style={{ display: 'flex', gap: 'var(--space-2)' }}>
      {options.map(o => {
        const on = o.id === value
        return (
          <button
            key={o.id}
            type="button"
            role="radio"
            aria-checked={on}
            onClick={() => onChange(o.id)}
            style={{
              flex: 1,
              cursor: 'pointer',
              fontFamily: 'var(--type-family)',
              fontSize: fs(0.8125),
              fontWeight: on ? 600 : 400,
              color: on ? 'var(--color-accent)' : 'var(--color-text-soft)',
              background: on ? 'var(--color-accent-bg)' : 'var(--color-surface)',
              border: on ? '2px solid var(--color-accent)' : '1px solid var(--color-rule)',
              borderRadius: 'var(--radius-md)',
              padding: 'var(--space-3) var(--space-2)',
              lineHeight: 1.2,
            }}
          >
            {o.label}
          </button>
        )
      })}
    </div>
  )
}

function Stepper({ step }: { step: 1 | 2 | 3 | 4 }) {
  return (
    <div style={{ display: 'flex', marginBottom: 'var(--space-2)' }}>
      {STEP_LABELS.map((label, i) => {
        const n = (i + 1) as 1 | 2 | 3 | 4
        const done = n < step
        const now = n === step
        return (
          <div key={label} style={{ flex: 1, textAlign: 'center', position: 'relative' }}>
            {i > 0 && (
              <span style={{
                position: 'absolute', top: 'var(--space-3)', right: '50%', width: '100%',
                height: '2px', background: done || now ? 'var(--color-accent)' : 'var(--color-rule)',
              }} />
            )}
            <div style={{
              position: 'relative', zIndex: 1, width: 'var(--space-5)', height: 'var(--space-5)',
              margin: '0 auto var(--space-1)', borderRadius: 'var(--radius-pill)',
              display: 'grid', placeItems: 'center', fontSize: fs(0.6875), fontWeight: 700,
              background: done ? 'var(--color-accent)' : 'var(--color-surface)',
              color: done ? 'var(--color-on-accent)' : now ? 'var(--color-accent)' : 'var(--color-text-soft)',
              border: done ? '2px solid var(--color-accent)'
                : now ? '2px solid var(--color-accent)' : '2px solid var(--color-rule)',
            }}>
              {done ? '✓' : n}
            </div>
            <div style={{
              fontSize: fs(0.6875), lineHeight: 1.2,
              color: now ? 'var(--color-text)' : 'var(--color-text-soft)',
              fontWeight: now ? 600 : 400,
            }}>{label}</div>
          </div>
        )
      })}
    </div>
  )
}

function DepthCard({ pct, hint }: { pct: number; hint?: string }) {
  return (
    <div style={{
      background: 'var(--color-surface)', border: '1px solid var(--color-rule)',
      borderRadius: 'var(--radius-md)', padding: 'var(--space-3)',
      display: 'flex', flexDirection: 'column', gap: 'var(--space-2)', textAlign: 'center',
    }}>
      <span style={{ fontSize: fs(0.6875), letterSpacing: '0.04em', color: 'var(--color-text-soft)', fontWeight: 600 }}>
        ГЛУБИНА РАСЧЁТА
      </span>
      <span style={{ fontSize: fs(1.25), fontWeight: 700, lineHeight: 1 }}>{pct}%</span>
      <div style={{
        height: 'var(--space-2)', borderRadius: 'var(--radius-pill)',
        background: 'var(--color-accent-bg)', overflow: 'hidden',
      }}>
        <div style={{ height: '100%', width: `${pct}%`, background: 'var(--color-accent)' }} />
      </div>
      {hint && <span style={{ fontSize: fs(0.6875), color: 'var(--color-text-soft)' }}>{hint}</span>}
    </div>
  )
}

// Контейнер экрана: заголовок/контент сверху, кнопки прижаты к низу (канон:
// содержание меняется, кнопки не двигаются).
function Screen({ children, footer }: { children: ReactNode; footer: ReactNode }) {
  return (
    <div style={{
      minHeight: '100vh', display: 'flex', flexDirection: 'column',
      padding: 'var(--space-5) var(--space-4) var(--space-4)', maxWidth: fs(26), margin: '0 auto',
    }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)', flex: 1 }}>
        {children}
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)', marginTop: 'var(--space-4)' }}>
        {footer}
      </div>
    </div>
  )
}

function Title({ children }: { children: ReactNode }) {
  return (
    <h1 style={{ fontSize: fs(1.375), fontWeight: 600, lineHeight: 1.25, letterSpacing: '-0.01em' }}>
      {children}
    </h1>
  )
}

function Body({ children }: { children: ReactNode }) {
  return <p style={{ fontSize: fs(0.9375), color: 'var(--color-text-soft)', lineHeight: 1.55 }}>{children}</p>
}

// ── основной поток ─────────────────────────────────────────────────────────────

export function OnboardFlow({ onComplete }: { onComplete: (data: OnboardResult) => void }) {
  const tg = typeof window !== 'undefined' ? window.Telegram?.WebApp : undefined
  const tgUser = tg?.initDataUnsafe?.user

  const [step, setStep] = useState<Step>(1)

  // Шаг 1 — имя и пол (предзаполнение из Telegram; пол «женский» предвыбран — ЦА)
  const [given, setGiven] = useState(tgUser?.first_name ?? '')
  const [surname, setSurname] = useState(tgUser?.last_name ?? '')
  const [patronymic, setPatronymic] = useState('')
  const [sex, setSex] = useState<Sex>('f')

  // Шаг 2 — место
  const [city, setCity] = useState('')
  const [lat, setLat] = useState<number | null>(null)
  const [lon, setLon] = useState<number | null>(null)
  const [tz, setTz] = useState('')
  const [suggestions, setSuggestions] = useState<GeoItem[]>([])
  const [knowAddress, setKnowAddress] = useState(false)
  const [addr, setAddr] = useState('')
  const [addrErr, setAddrErr] = useState(false)
  const [mapOpen, setMapOpen] = useState(false)
  const [nearby, setNearby] = useState('')  // подпись «рядом: …» при выборе на карте
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  // Шаг 3 — дата и время
  const [day, setDay] = useState('')
  const [month, setMonth] = useState('')
  const [year, setYear] = useState('1986')
  const [hour, setHour] = useState('')
  const [minute, setMinute] = useState('')
  const [precision, setPrecision] = useState<Precision>('approximate_30')

  // Шаг 4 — согласие
  const [consent, setConsent] = useState(false)

  // Экран расчёта
  const [calcStep, setCalcStep] = useState(0)
  const [result, setResult] = useState<OnboardResult | null>(null)
  const [error, setError] = useState('')

  const hasCity = lat !== null
  const hasDate = Boolean(day && month && year)
  const timeGiven = precision !== 'unknown' && hour !== ''

  const depth = useMemo(() => {
    let p = 0
    if (given.trim()) p += 5
    if (surname.trim()) p += 7
    if (patronymic.trim()) p += 5
    p += 5 // пол задан всегда (предвыбор)
    if (hasCity) p += 8
    if (hasCity && knowAddress && addr.trim()) p += 3
    if (hasDate) p += 37
    if (timeGiven) p += PRECISIONS.find(x => x.id === precision)?.weight ?? 0
    return Math.min(p, 100)
  }, [given, surname, patronymic, hasCity, knowAddress, addr, hasDate, timeGiven, precision])

  const searchCity = useCallback((q: string) => {
    setCity(q)
    setLat(null); setLon(null); setTz('')
    if (timerRef.current) clearTimeout(timerRef.current)
    if (q.trim().length < 2) { setSuggestions([]); return }
    timerRef.current = setTimeout(async () => {
      try {
        const items = await api<GeoItem[]>(`/api/geocode?q=${encodeURIComponent(q)}`)
        setSuggestions(items)
      } catch { setSuggestions([]) }
    }, 400)
  }, [])

  const pickCity = (item: GeoItem) => {
    setCity(item.name); setLat(item.lat); setLon(item.lon); setTz(item.timezone)
    setSuggestions([]); setNearby('')
  }

  // Точка на карте: храним координаты пользователя, ближайший город и пояс — с бэка.
  const pickOnMap = useCallback((la: number, lo: number) => {
    setLat(la); setLon(lo); setSuggestions([])
    api<{ timezone: string; nearby: string; nearby_country: string; distance_km: number }>(
      `/api/geocode/reverse?lat=${la}&lon=${lo}`,
    ).then(r => {
      setTz(r.timezone)
      setNearby(`${r.nearby}, ${r.nearby_country}`)
      setCity(`${r.nearby} (точка на карте)`)
    }).catch(() => { setTz(''); setNearby('') })
  }, [])

  const runOnboard = useCallback(async () => {
    const pad = (v: string) => v.padStart(2, '0')
    const body = {
      telegram_id: tgUser?.id ?? Date.now(),
      name: given.trim(),
      birth_date: `${year}-${pad(month)}-${pad(day)}`,
      birth_time: timeGiven ? `${pad(hour)}:${pad(minute || '0')}` : null,
      birth_time_precision: precision,
      birth_city: city,
      birth_lat: lat,
      birth_lon: lon,
      timezone: tz,
      sex,
      name_birth: {
        surname: surname.trim(),
        given: given.trim(),
        patronymic: patronymic.trim() || null,
      },
      init_data: tg?.initData ?? '',
    }
    try {
      const data = await api<OnboardResult>('/api/onboard', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })
      localStorage.setItem('lunora_user_id', data.user_id)
      localStorage.setItem('lunora_name', given.trim())
      setResult(data)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Не удалось построить карту')
    }
  }, [tg, tgUser, given, surname, patronymic, sex, year, month, day, hour, minute, precision, timeGiven, city, lat, lon, tz])

  // Экран расчёта-шоу: шаги идут по таймеру, POST летит параллельно; кнопка «Открыть
  // мою карту» активируется, когда и анимация дошла до конца, и карта готова.
  useEffect(() => {
    if (step !== 'calc') return
    setCalcStep(0); setResult(null); setError('')
    runOnboard()
    const id = setInterval(() => {
      setCalcStep(s => (s < CALC_STEPS.length ? s + 1 : s))
    }, 650)
    return () => clearInterval(id)
  }, [step, runOnboard])

  const calcDone = result !== null && calcStep >= CALC_STEPS.length

  // ── рендер шагов ───────────────────────────────────────────────────────────

  if (step === 1) {
    const ready = given.trim().length > 0
    return (
      <Screen footer={
        <Button disabled={!ready} onClick={() => setStep(2)}>Дальше</Button>
      }>
        <Stepper step={1} />
        <Title>Давайте познакомимся</Title>
        <Field label="Полное имя">
          <input style={inputStyle} value={given} placeholder="Введите ваше имя"
            onChange={e => setGiven(e.target.value)} />
        </Field>
        <Field label="Отчество">
          <input style={inputStyle} value={patronymic} placeholder="Введите ваше отчество"
            onChange={e => setPatronymic(e.target.value)} />
        </Field>
        <Field label="Фамилия" hint="С фамилией и отчеством нумерология подробнее">
          <input style={inputStyle} value={surname} placeholder="Введите вашу фамилию"
            onChange={e => setSurname(e.target.value)} />
        </Field>
        <Field label="Ваш пол">
          <Segment ariaLabel="Ваш пол" value={sex} onChange={setSex}
            options={[{ id: 'f', label: 'Женский' }, { id: 'm', label: 'Мужской' }]} />
        </Field>
      </Screen>
    )
  }

  if (step === 2) {
    const toggleAddr = () => {
      if (!hasCity) { setAddrErr(true); return }
      setAddrErr(false); setKnowAddress(v => !v)
    }
    return (
      <Screen footer={
        <>
          <DepthCard pct={depth} hint={hasCity ? 'Точный адрес добавит ещё 3%' : undefined} />
          <Button disabled={!hasCity} onClick={() => setStep(3)}>Дальше</Button>
          <Button variant="ghost" onClick={() => setStep(1)}>Назад</Button>
        </>
      }>
        <Stepper step={2} />
        <Title>Где вы родились?</Title>
        <Field label="Город">
          <div style={{ position: 'relative' }}>
            <input style={inputStyle} value={city} placeholder="Введите город" autoComplete="off"
              onChange={e => searchCity(e.target.value)} />
            {suggestions.length > 0 && (
              <div style={{
                position: 'absolute', left: 0, right: 0, top: '100%', zIndex: 10,
                background: 'var(--color-surface)', border: '1px solid var(--color-rule)',
                borderRadius: 'var(--radius-md)', marginTop: 'var(--space-1)',
                maxHeight: fs(12), overflowY: 'auto',
              }}>
                {suggestions.map((s, i) => (
                  <div key={i} role="button" tabIndex={0}
                    onClick={() => pickCity(s)}
                    onKeyDown={(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pickCity(s) } }}
                    style={{
                      padding: 'var(--space-3)', cursor: 'pointer', fontSize: fs(0.875),
                      color: 'var(--color-text)', borderBottom: '1px solid var(--color-rule)',
                    }}>
                    {s.name}
                  </div>
                ))}
              </div>
            )}
          </div>
        </Field>

        <button
          type="button"
          onClick={() => setMapOpen(v => !v)}
          style={{
            border: 'none', background: 'none', cursor: 'pointer', padding: 0,
            marginTop: 'var(--space-1)', textAlign: 'left',
            color: 'var(--color-accent)', fontFamily: 'var(--type-family)',
            fontSize: fs(0.8125), fontWeight: 600,
          }}
        >
          {mapOpen ? 'Скрыть карту' : 'Не нашли место? Указать на карте'}
        </button>

        {mapOpen && (
          <div style={{ marginTop: 'var(--space-3)', display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
            <MapPicker lat={lat} lon={lon} onPick={pickOnMap} />
            <span style={{ fontSize: fs(0.8125), color: 'var(--color-text-soft)', lineHeight: 1.45 }}>
              {nearby
                ? `Точка выбрана. Ближайший город: ${nearby}.`
                : 'Нажмите на карте там, где вы родились.'}
            </span>
          </div>
        )}

        <div
          role="checkbox" aria-checked={knowAddress} tabIndex={0} onClick={toggleAddr}
          onKeyDown={(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggleAddr() } }}
          style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'flex-start', cursor: 'pointer' }}>
          <span style={{
            width: fs(1), height: fs(1), flexShrink: 0, marginTop: '2px',
            borderRadius: 'var(--radius-sm)',
            border: knowAddress ? '2px solid var(--color-accent)' : '2px solid var(--color-rule)',
            background: knowAddress ? 'var(--color-accent)' : 'var(--color-surface)',
            color: 'var(--color-on-accent)', display: 'grid', placeItems: 'center', fontSize: fs(0.6875),
          }}>{knowAddress ? '✓' : ''}</span>
          <span style={{ fontSize: fs(0.875), color: 'var(--color-text-soft)', lineHeight: 1.45 }}>
            Знаю точный адрес рождения
          </span>
        </div>
        {addrErr && !hasCity && (
          <span style={{ fontSize: fs(0.8125), color: 'var(--color-caution)' }}>
            Сначала укажите город рождения.
          </span>
        )}
        {knowAddress && hasCity && (
          <Field label="Улица и дом">
            <input style={inputStyle} value={addr} placeholder="Введите адрес"
              onChange={e => setAddr(e.target.value)} />
          </Field>
        )}
      </Screen>
    )
  }

  if (step === 3) {
    const selStyle: CSSProperties = { ...inputStyle, cursor: 'pointer', textAlign: 'center' }
    return (
      <Screen footer={
        <>
          <DepthCard pct={depth} />
          <Button disabled={!hasDate} onClick={() => setStep(4)}>Дальше</Button>
          <Button variant="ghost" onClick={() => setStep(2)}>Назад</Button>
        </>
      }>
        <Stepper step={3} />
        <Title>Дата рождения</Title>
        <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
          <select style={{ ...selStyle, flex: 1 }} value={day} onChange={e => setDay(e.target.value)} aria-label="День">
            <option value="">День</option>
            {Array.from({ length: 31 }, (_, i) => <option key={i + 1} value={i + 1}>{i + 1}</option>)}
          </select>
          <select style={{ ...selStyle, flex: 2 }} value={month} onChange={e => setMonth(e.target.value)} aria-label="Месяц">
            <option value="">Месяц</option>
            {MONTHS.map((m, i) => <option key={i} value={i + 1}>{m}</option>)}
          </select>
          <select style={{ ...selStyle, flex: 1 }} value={year} onChange={e => setYear(e.target.value)} aria-label="Год">
            {Array.from({ length: CURRENT_YEAR - 1919 }, (_, i) => {
              const y = CURRENT_YEAR - i
              return <option key={y} value={y}>{y}</option>
            })}
          </select>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
          <Title>Время рождения</Title>
          <Body>Насколько точно вы его знаете?</Body>
          <Segment ariaLabel="Точность времени" value={precision} onChange={setPrecision}
            options={PRECISIONS.map(p => ({ id: p.id, label: p.label }))} />
        </div>

        {precision !== 'unknown' && (
          <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
            <select style={{ ...selStyle, flex: 1 }} value={hour} onChange={e => setHour(e.target.value)} aria-label="Час">
              <option value="">Час</option>
              {Array.from({ length: 24 }, (_, i) => <option key={i} value={i}>{String(i).padStart(2, '0')}</option>)}
            </select>
            <select style={{ ...selStyle, flex: 1 }} value={minute} onChange={e => setMinute(e.target.value)} aria-label="Минуты">
              <option value="">Мин</option>
              {Array.from({ length: 60 }, (_, i) => <option key={i} value={i}>{String(i).padStart(2, '0')}</option>)}
            </select>
          </div>
        )}
        {!hasDate && (
          <span style={{ fontSize: fs(0.8125), color: 'var(--color-text-soft)' }}>
            Заполните дату — без неё карту не построить.
          </span>
        )}
      </Screen>
    )
  }

  if (step === 4) {
    return (
      <Screen footer={
        <>
          <DepthCard pct={depth} />
          <Button disabled={!consent} onClick={() => setStep('calc')}>Начать расчёт</Button>
          <Button variant="ghost" onClick={() => setStep(3)}>Назад</Button>
        </>
      }>
        <Stepper step={4} />
        <Title>Согласие</Title>
        <Body>Мы обязаны получить ваше согласие на обработку персональных данных — это требование закона.</Body>
        <Body>Данные можно удалить по первому вашему требованию.</Body>
        <div
          role="checkbox" aria-checked={consent} tabIndex={0} onClick={() => setConsent(v => !v)}
          onKeyDown={(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setConsent(v => !v) } }}
          style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'flex-start', cursor: 'pointer' }}>
          <span style={{
            width: fs(1), height: fs(1), flexShrink: 0, marginTop: '2px',
            borderRadius: 'var(--radius-sm)',
            border: consent ? '2px solid var(--color-accent)' : '2px solid var(--color-rule)',
            background: consent ? 'var(--color-accent)' : 'var(--color-surface)',
            color: 'var(--color-on-accent)', display: 'grid', placeItems: 'center', fontSize: fs(0.6875),
          }}>{consent ? '✓' : ''}</span>
          <span style={{ fontSize: fs(0.875), lineHeight: 1.45 }}>
            Даю <span style={{ color: 'var(--color-accent)', textDecoration: 'underline' }}>согласие на обработку персональных данных</span>
          </span>
        </div>
        <Body>После получения вашего согласия мы сразу начнём расчёты.</Body>
      </Screen>
    )
  }

  // ── О-06 проверка + О-07 расчёт ──────────────────────────────────────────────
  const dateLine = `${day} ${MONTHS[Number(month) - 1] ?? ''} ${year}`
  const timeLine = timeGiven
    ? `, ${String(hour).padStart(2, '0')}:${String(minute || '0').padStart(2, '0')} ${PRECISIONS.find(p => p.id === precision)?.label ?? ''}`
    : ', время не указано'

  return (
    <Screen footer={
      error
        ? <Button onClick={() => { setStep('calc') }}>Попробовать ещё раз</Button>
        : <Button disabled={!calcDone} onClick={() => result && onComplete(result)}>Открыть мою карту</Button>
    }>
      <div style={{
        background: 'var(--color-surface)', border: '1px solid var(--color-rule)',
        borderRadius: 'var(--radius-md)', padding: 'var(--space-3)',
        display: 'flex', flexDirection: 'column', gap: 'var(--space-1)',
      }}>
        <span style={{ fontSize: fs(0.875), fontWeight: 600 }}>{given.trim()}</span>
        <span style={{ fontSize: fs(0.8125), color: 'var(--color-text-soft)' }}>{dateLine}{timeLine}</span>
        <span style={{ fontSize: fs(0.8125), color: 'var(--color-text-soft)' }}>{city}</span>
        <button type="button" onClick={() => setStep(1)}
          style={{
            alignSelf: 'flex-start', marginTop: 'var(--space-1)', cursor: 'pointer',
            background: 'none', border: 'none', padding: 0,
            fontFamily: 'var(--type-family)', fontSize: fs(0.8125), color: 'var(--color-accent)',
          }}>
          изменить
        </button>
      </div>

      <Title>Считаем, где стояли планеты {dateLine} года</Title>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
        {CALC_STEPS.map((label, i) => {
          const done = i < calcStep
          const active = i === calcStep && !calcDone
          return (
            <div key={label} style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', fontSize: fs(0.8125) }}>
              <span style={{ flex: 1, color: done ? 'var(--color-text)' : 'var(--color-text-soft)' }}>{label}</span>
              <div style={{
                flex: 1, height: 'var(--space-2)', borderRadius: 'var(--radius-pill)',
                background: 'var(--color-accent-bg)', overflow: 'hidden',
              }}>
                <div style={{
                  height: '100%', width: done ? '100%' : active ? '60%' : '0%',
                  background: 'var(--color-accent)',
                }} />
              </div>
              <span style={{ width: fs(1), textAlign: 'right', color: 'var(--color-success)' }}>{done ? '✓' : ''}</span>
            </div>
          )
        })}
      </div>

      {error && <span style={{ fontSize: fs(0.8125), color: 'var(--color-error)' }}>{error}</span>}
      {calcDone && (
        <div style={{ textAlign: 'center', display: 'flex', flexDirection: 'column', gap: 'var(--space-1)' }}>
          <Title>Готово</Title>
          <Body>Мы посчитали вашу карту по четырём школам.</Body>
        </div>
      )}
    </Screen>
  )
}
