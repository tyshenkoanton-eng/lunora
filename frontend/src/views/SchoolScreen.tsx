import type { KeyboardEvent } from 'react'
import { SchoolChip, type SchoolId } from '../ui'
import { WesternChart } from './charts/WesternChart'
import { VedicChart, type VedicData } from './charts/VedicChart'
import { BaziChart, type BaziData, STEM_CHARS, STEM_RU, STEM_PINYIN } from './charts/BaziChart'
import { NumeroChart, type NumeroData } from './charts/NumeroChart'
import type { ChartPlanet, WesternData } from './charts/types'

const ORDER: SchoolId[] = ['west', 'ved', 'bazi', 'num']

// Клавиатурная доступность кликабельных строк таблиц (WCAG 2.1.1 / 4.1.2):
// строка объявляется кнопкой и срабатывает по Enter/Space.
function rowKeyDown(fn: () => void) {
  return (e: KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      fn()
    }
  }
}
// Полные названия школ — дословно из прототипа (SCH_NAME/SCHOOLS в 02-report.html).
const LABEL: Record<SchoolId, string> = {
  west: 'Западная астрология', ved: 'Ведическая астрология', bazi: 'Ба-Цзы', num: 'Нумерология',
}
const LEAD: Record<SchoolId, string> = {
  west: 'Круг планет, знаков и домов — от момента и места рождения.',
  ved: 'Карта от лагны: грахи, знаки и дома по айанамше Лахири.',
  bazi: 'Четыре столпа из солнечного календаря; столп дня — это вы.',
  num: 'Квадрат Пифагора и числа даты и имени.',
}
// Школа интерпретаций → ключ API (fc.chinese для Ба-Цзы).
const API_SCHOOL: Record<SchoolId, string> = {
  west: 'western', ved: 'vedic', bazi: 'bazi', num: 'numerology',
}

const SIGN_RU: Record<string, string> = {
  Aries: 'Овен', Taurus: 'Телец', Gemini: 'Близнецы', Cancer: 'Рак',
  Leo: 'Лев', Virgo: 'Дева', Libra: 'Весы', Scorpio: 'Скорпион',
  Sagittarius: 'Стрелец', Capricorn: 'Козерог', Aquarius: 'Водолей', Pisces: 'Рыбы',
}
const PLANET_RU: Record<string, string> = {
  Sun: 'Солнце', Moon: 'Луна', Mercury: 'Меркурий', Venus: 'Венера', Mars: 'Марс',
  Jupiter: 'Юпитер', Saturn: 'Сатурн', Uranus: 'Уран', Neptune: 'Нептун', Pluto: 'Плутон',
}
// Грахи ведической карты — санскритские имена рядом с привычными.
const GRAHA_RU: Record<string, string> = {
  Sun: 'Сурья (Солнце)', Moon: 'Чандра (Луна)', Mars: 'Мангала (Марс)',
  Mercury: 'Будха (Меркурий)', Jupiter: 'Гуру (Юпитер)', Venus: 'Шукра (Венера)',
  Saturn: 'Шани (Сатурн)', Rahu: 'Раху', Ketu: 'Кету',
}

export function SchoolScreen({
  school,
  chartData,
  onOpenElement,
  onOpenSchool,
  onBack,
}: {
  school: SchoolId
  chartData: Record<string, unknown>
  onOpenElement: (apiSchool: string, key: string, label: string) => void
  onOpenSchool: (s: SchoolId) => void
  onBack: () => void
}) {
  const next = ORDER[(ORDER.indexOf(school) + 1) % ORDER.length]
  const western = chartData?.western as WesternData | undefined
  const vedic = chartData?.vedic as VedicData | undefined
  const bazi = chartData?.chinese as BaziData | undefined
  const numero = chartData?.numerology as NumeroData | undefined

  return (
    <div style={{ padding: 'var(--space-5)' }}>
      <button
        type="button"
        onClick={onBack}
        style={{
          border: 'none', background: 'none', cursor: 'pointer', padding: 0,
          color: 'var(--color-text-soft)', fontFamily: 'var(--type-family)',
          fontSize: 'calc(var(--type-base) * 0.875)', marginBottom: 'var(--space-4)',
        }}
      >
        ‹ Назад · Профиль
      </button>

      <div style={{ marginBottom: 'var(--space-2)' }}>
        <SchoolChip school={school} label={LABEL[school]} />
      </div>
      <p style={{ color: 'var(--color-text-soft)', margin: '0 0 var(--space-5)', lineHeight: 1.5 }}>
        {LEAD[school]}
      </p>

      {school === 'west' && western ? (
        <>
          <WesternChart
            data={western}
            onSelect={(key, label) => onOpenElement(API_SCHOOL.west, key, label)}
          />
          <p style={{ textAlign: 'center', fontSize: 'calc(var(--type-base) * 0.8125)', color: 'var(--color-text-soft)', margin: 'var(--space-3) 0 var(--space-5)' }}>
            Нажмите планету — откроется разбор.
          </p>
          <PositionsTable planets={western.planets ?? []} onOpenElement={onOpenElement} />
        </>
      ) : school === 'ved' && vedic ? (
        <>
          <VedicChart
            data={vedic}
            onSelect={(key, label) => onOpenElement(API_SCHOOL.ved, key, label)}
          />
          <p style={{ textAlign: 'center', fontSize: 'calc(var(--type-base) * 0.8125)', color: 'var(--color-text-soft)', margin: 'var(--space-3) 0 var(--space-5)' }}>
            Нажмите граху — откроется разбор.
          </p>
          <GrahaTable planets={vedic.planets ?? []} onOpenElement={onOpenElement} />
        </>
      ) : school === 'bazi' && bazi ? (
        <>
          <BaziChart
            data={bazi}
            onSelect={(key, label) => onOpenElement(API_SCHOOL.bazi, key, label)}
          />
          <p style={{ textAlign: 'center', fontSize: 'calc(var(--type-base) * 0.8125)', color: 'var(--color-text-soft)', margin: 'var(--space-4) 0 var(--space-2)' }}>
            Нажмите столп дня — откроется разбор дневного господина.
          </p>
          <DayMasterRow dayMaster={bazi.day_master} onOpenElement={onOpenElement} />
        </>
      ) : school === 'num' && numero ? (
        <>
          <NumeroChart
            data={numero}
            onSelect={(key, label) => onOpenElement(API_SCHOOL.num, key, label)}
          />
          <p style={{ textAlign: 'center', fontSize: 'calc(var(--type-base) * 0.8125)', color: 'var(--color-text-soft)', margin: 'var(--space-4) 0 var(--space-2)' }}>
            Нажмите клетку — откроется её разбор.
          </p>
          <NumbersTable numero={numero} onOpenElement={onOpenElement} />
        </>
      ) : (
        <div
          style={{
            padding: 'var(--space-5)',
            border: '1px solid var(--color-rule)',
            borderRadius: 'var(--radius-md)',
            background: 'var(--color-accent-bg)',
            color: 'var(--color-text-soft)',
            lineHeight: 1.5,
          }}
        >
          Чертёж школы «{LABEL[school]}» собирается в следующем шаге интерфейса. Расчёт
          уже готов — покажем его честно, как только отрисуем чертёж.
        </div>
      )}

      <button
        type="button"
        onClick={() => onOpenSchool(next)}
        style={{
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          width: '100%', marginTop: 'var(--space-6)', padding: 'var(--space-4)',
          border: '1px solid var(--color-rule)', borderRadius: 'var(--radius-md)',
          background: 'var(--color-surface)', color: 'var(--color-text)', cursor: 'pointer',
          fontFamily: 'var(--type-family)', fontSize: 'var(--type-base)',
        }}
      >
        <span>
          <span style={{ display: 'block', fontSize: 'calc(var(--type-base) * 0.75)', letterSpacing: '0.04em', textTransform: 'uppercase', color: 'var(--color-text-soft)' }}>
            Следующая школа
          </span>
          <span style={{ display: 'block', fontWeight: 600 }}>{LABEL[next]}</span>
        </span>
        <span aria-hidden style={{ color: 'var(--color-text-soft)' }}>→</span>
      </button>
    </div>
  )
}

function PositionsTable({
  planets,
  onOpenElement,
}: {
  planets: ChartPlanet[]
  onOpenElement: (apiSchool: string, key: string, label: string) => void
}) {
  const rows = planets.filter((p) => PLANET_RU[p.name])
  if (!rows.length) return null
  return (
    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 'calc(var(--type-base) * 0.875)' }}>
      <tbody>
        {rows.map((p) => {
          const house = p.house ?? 0
          const label = `${PLANET_RU[p.name]}${house ? ` · ${house} дом` : ''}`
          return (
            <tr
              key={p.name}
              role="button"
              tabIndex={0}
              aria-label={label}
              onClick={() => onOpenElement('western', `western.${p.name.toLowerCase()}.${house}`, label)}
              onKeyDown={rowKeyDown(() => onOpenElement('western', `western.${p.name.toLowerCase()}.${house}`, label))}
              style={{ cursor: 'pointer' }}
            >
              <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--color-rule)', color: 'var(--color-text)' }}>
                {PLANET_RU[p.name]}
              </td>
              <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--color-rule)', color: 'var(--color-text-soft)' }}>
                {SIGN_RU[p.sign] ?? p.sign} {p.degree_in_sign.toFixed(1)}°
              </td>
              <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--color-rule)', color: 'var(--color-text-soft)', textAlign: 'right', whiteSpace: 'nowrap' }}>
                {house ? `${house} дом` : '—'}
              </td>
            </tr>
          )
        })}
      </tbody>
    </table>
  )
}

function NumbersTable({
  numero,
  onOpenElement,
}: {
  numero: NumeroData
  onOpenElement: (apiSchool: string, key: string, label: string) => void
}) {
  const rows: { title: string; value?: number; key: string }[] = []
  if (numero.life_path) {
    rows.push({ title: 'Жизненный путь', value: numero.life_path, key: `numerology.life_path.${numero.life_path}` })
  }
  if (numero.birthday_number) {
    rows.push({ title: 'Число рождения', value: numero.birthday_number, key: `numerology.birthday.${numero.birthday_number}` })
  }
  if (!rows.length) return null
  return (
    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 'calc(var(--type-base) * 0.875)' }}>
      <tbody>
        {rows.map((r) => (
          <tr
            key={r.key}
            role="button"
            tabIndex={0}
            aria-label={`${r.title} · ${r.value}`}
            onClick={() => onOpenElement('numerology', r.key, `${r.title} · ${r.value}`)}
            onKeyDown={rowKeyDown(() => onOpenElement('numerology', r.key, `${r.title} · ${r.value}`))}
            style={{ cursor: 'pointer' }}
          >
            <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--color-rule)', color: 'var(--color-text)' }}>
              {r.title}
            </td>
            <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--color-rule)', color: 'var(--color-text-soft)', textAlign: 'right' }}>
              {r.value}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function DayMasterRow({
  dayMaster,
  onOpenElement,
}: {
  dayMaster?: string
  onOpenElement: (apiSchool: string, key: string, label: string) => void
}) {
  if (!dayMaster) return null
  const si = STEM_CHARS.indexOf(dayMaster)
  if (si < 0) return null
  const label = `Дневной господин · ${STEM_RU[si]}`
  return (
    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 'calc(var(--type-base) * 0.875)' }}>
      <tbody>
        <tr
          role="button"
          tabIndex={0}
          aria-label={label}
          onClick={() => onOpenElement('bazi', `bazi.day_master.${STEM_PINYIN[si]}`, label)}
          onKeyDown={rowKeyDown(() => onOpenElement('bazi', `bazi.day_master.${STEM_PINYIN[si]}`, label))}
          style={{ cursor: 'pointer' }}
        >
          <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--color-rule)', color: 'var(--color-text)' }}>
            Дневной господин
          </td>
          <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--color-rule)', color: 'var(--color-text-soft)', textAlign: 'right' }}>
            {dayMaster} · {STEM_RU[si]}
          </td>
        </tr>
      </tbody>
    </table>
  )
}

function GrahaTable({
  planets,
  onOpenElement,
}: {
  planets: ChartPlanet[]
  onOpenElement: (apiSchool: string, key: string, label: string) => void
}) {
  const rows = planets.filter((p) => GRAHA_RU[p.name])
  if (!rows.length) return null
  return (
    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 'calc(var(--type-base) * 0.875)' }}>
      <tbody>
        {rows.map((p) => {
          const house = p.house ?? 0
          const label = `${GRAHA_RU[p.name]}${house ? ` · ${house} дом` : ''}`
          return (
            <tr
              key={p.name}
              role="button"
              tabIndex={0}
              aria-label={label}
              onClick={() => onOpenElement('vedic', `vedic.bhava.${p.name.toLowerCase()}.${house}`, label)}
              onKeyDown={rowKeyDown(() => onOpenElement('vedic', `vedic.bhava.${p.name.toLowerCase()}.${house}`, label))}
              style={{ cursor: 'pointer' }}
            >
              <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--color-rule)', color: 'var(--color-text)' }}>
                {GRAHA_RU[p.name]}
              </td>
              <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--color-rule)', color: 'var(--color-text-soft)' }}>
                {SIGN_RU[p.sign] ?? p.sign} {p.degree_in_sign.toFixed(1)}°
              </td>
              <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--color-rule)', color: 'var(--color-text-soft)', textAlign: 'right', whiteSpace: 'nowrap' }}>
                {house ? `${house} дом` : '—'}
              </td>
            </tr>
          )
        })}
      </tbody>
    </table>
  )
}
