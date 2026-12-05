import { useEffect, useState } from 'react'
import { Button, Card, Divider, Skeleton } from '../ui'
import { api } from '../hooks/useApi'
import { nextTheme } from './themes'

interface ThemeLuna {
  lead: string
  how: string
  hinders: string
  diverge: string
  woven: boolean
}
interface ThemeVoice {
  school: string
  name: string
  text: string
  element_school: string
  element_key: string
  element_label: string
}
interface ThemeData {
  slug: string
  title: string
  subtitle: string
  th1: string
  state: 'ready' | 'empty'
  luna: ThemeLuna
  schools: ThemeVoice[]
  silent: string[]
  agreement_label: string
  todo: string[]
  medical: boolean
}

const fs = (k: number) => `calc(var(--type-base) * ${k})`

function LunaSub({ heading, text }: { heading: string; text: string }) {
  return (
    <>
      <h3 style={{
        fontSize: fs(0.8125), fontWeight: 650, color: 'var(--color-accent)',
        letterSpacing: '0.02em', margin: 'var(--space-4) 0 0',
      }}>
        {heading}
      </h3>
      <p style={{ fontSize: fs(0.875), lineHeight: 1.68, margin: 'var(--space-2) 0 0' }}>
        {text}
      </p>
    </>
  )
}

function SchoolVoiceCard({ voice, onOpen }: {
  voice: ThemeVoice
  onOpen: (apiSchool: string, key: string, label: string) => void
}) {
  return (
    <Card style={{ padding: 'var(--space-4)', marginBottom: 'var(--space-3)' }}>
      <h4 style={{ fontSize: fs(0.875), fontWeight: 650, margin: '0 0 var(--space-2)' }}>
        {voice.name}
      </h4>
      <p style={{ fontSize: fs(0.8125), lineHeight: 1.62, color: 'var(--color-text-soft)', margin: 0 }}>
        {voice.text}
      </p>
      <button
        type="button"
        onClick={() => onOpen(voice.element_school, voice.element_key, voice.element_label)}
        style={{
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          width: '100%', textAlign: 'left', minHeight: 'var(--space-6)',
          marginTop: 'var(--space-2)', padding: 'var(--space-2) 0',
          border: 'none', background: 'none', cursor: 'pointer',
          color: 'var(--color-accent)', fontFamily: 'var(--type-family)',
          fontSize: fs(0.875), fontWeight: 640,
        }}
      >
        Прочитать подробно
        <span aria-hidden style={{ fontSize: fs(0.9375) }}>›</span>
      </button>
    </Card>
  )
}

function SilentCard({ name }: { name: string }) {
  return (
    <div style={{
      marginBottom: 'var(--space-3)', padding: 'var(--space-4)',
      border: '1px dashed var(--color-rule)', borderRadius: 'var(--radius-lg)',
      background: 'transparent',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
        <h4 style={{ fontSize: fs(0.875), fontWeight: 650, margin: 0, color: 'var(--color-text-soft)' }}>
          {name}
        </h4>
        <em style={{ marginLeft: 'auto', fontStyle: 'normal', fontSize: fs(0.6875), color: 'var(--color-text-soft)' }}>
          молчит
        </em>
      </div>
      <p style={{ fontSize: fs(0.8125), lineHeight: 1.6, color: 'var(--color-text-soft)', margin: 'var(--space-2) 0 0' }}>
        В этой системе нет инструмента для расчёта такой темы.
      </p>
    </div>
  )
}

/**
 * Экран разбора по одной теме (прототип themeScreen, spec/themes.md).
 * «Трактовка Луноры» — свод модели; если его нет (woven=false) — честная рамка,
 * а экран несёт голоса систем из реальных ячеек (fail-closed «считаемости»).
 */
export function ThemeScreen({
  userId,
  slug,
  onBack,
  onOpenElement,
  onOpenTheme,
  onOpenChat,
}: {
  userId: string
  slug: string
  onBack: () => void
  onOpenElement: (apiSchool: string, key: string, label: string) => void
  onOpenTheme: (slug: string) => void
  onOpenChat: () => void
}) {
  const [data, setData] = useState<ThemeData | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let alive = true
    setLoading(true)
    setData(null)
    api<ThemeData>(`/api/theme/${userId}/${slug}`)
      .then((d) => alive && setData(d))
      .catch(() => {})
      .finally(() => alive && setLoading(false))
    return () => {
      alive = false
    }
  }, [userId, slug])

  const nxt = nextTheme(slug)

  return (
    <div style={{ padding: 'var(--space-5)' }}>
      <button
        type="button"
        onClick={onBack}
        style={{
          display: 'flex', alignItems: 'center', gap: 'var(--space-2)',
          border: 'none', background: 'none', cursor: 'pointer', padding: 0,
          color: 'var(--color-text-soft)', fontFamily: 'var(--type-family)',
          fontSize: fs(0.875), marginBottom: 'var(--space-4)',
        }}
      >
        <span aria-hidden>‹</span> Назад · Профиль
      </button>

      <h2 style={{ fontSize: fs(1.4375), fontWeight: 650, lineHeight: 1.2, letterSpacing: '-0.02em', margin: '0 0 var(--space-4)' }}>
        {data?.title ?? 'Тема'}
      </h2>

      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
          <Skeleton />
          <Skeleton width="92%" />
          <Skeleton width="70%" />
        </div>
      ) : !data || data.state === 'empty' ? (
        <Card>
          <p style={{ margin: 0, lineHeight: 1.6, color: 'var(--color-text-soft)' }}>
            Эту тему по вашей карте пока не посчитать: ни одна из систем не даёт по ней
            фактора. Как только добавим расчёт — разбор появится здесь.
          </p>
        </Card>
      ) : (
        <>
          {/* «Трактовка Луноры» */}
          <div style={{
            background: 'var(--color-accent-bg)', border: '1px solid var(--color-rule)',
            borderRadius: 'var(--radius-lg)', padding: 'var(--space-4)',
            marginBottom: 'var(--space-5)',
          }}>
            <div style={{ fontSize: fs(0.625), letterSpacing: '0.14em', textTransform: 'uppercase', fontWeight: 750, color: 'var(--color-accent)', marginBottom: 'var(--space-3)' }}>
              Трактовка Луноры
            </div>
            {data.luna.woven ? (
              <>
                <p style={{ fontSize: fs(1.0625), fontWeight: 500, lineHeight: 1.58, margin: 0 }}>
                  {data.luna.lead}
                </p>
                {data.luna.how && <LunaSub heading={data.th1} text={data.luna.how} />}
                {data.luna.hinders && <LunaSub heading="Что мешает" text={data.luna.hinders} />}
                {data.luna.diverge && <LunaSub heading="Где школы расходятся" text={data.luna.diverge} />}
              </>
            ) : (
              <p style={{ fontSize: fs(0.9375), lineHeight: 1.6, margin: 0, color: 'var(--color-text-soft)' }}>
                Сводный разбор этой темы Лунора ещё готовит. Ниже — что говорит по ней
                каждая система, посчитанная по вашей карте.
              </p>
            )}
          </div>

          <Divider label="Источники" />

          {data.schools.map((v) => (
            <SchoolVoiceCard key={v.school} voice={v} onOpen={onOpenElement} />
          ))}
          {data.silent.map((name) => (
            <SilentCard key={name} name={name} />
          ))}

          {data.todo.length > 0 && (
            <div style={{
              background: 'var(--color-accent-bg)', border: '1px solid var(--color-rule)',
              borderRadius: 'var(--radius-lg)', padding: 'var(--space-4)',
              marginTop: 'var(--space-5)',
            }}>
              <div style={{ fontSize: fs(0.625), letterSpacing: '0.14em', textTransform: 'uppercase', fontWeight: 750, color: 'var(--color-accent)', marginBottom: 'var(--space-3)' }}>
                Что с этим делать
              </div>
              <ul style={{ margin: 0, paddingLeft: 'var(--space-5)' }}>
                {data.todo.map((t, i) => (
                  <li key={i} style={{ fontSize: fs(0.875), lineHeight: 1.62, marginBottom: 'var(--space-2)' }}>
                    {t}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {data.medical && (
            <p style={{ marginTop: 'var(--space-4)', fontSize: fs(0.75), lineHeight: 1.5, color: 'var(--color-text-soft)' }}>
              Это разбор про энергию и ресурс, а не медицинская оценка: он не ставит
              диагнозов, не говорит о болезнях и не заменяет обследование у врача.
            </p>
          )}

          <div style={{ marginTop: 'var(--space-5)' }}>
            <Button variant="ghost" disabled>Поделиться разбором (появится позже)</Button>
          </div>

          {/* Остались вопросы? → чат */}
          <div style={{
            background: 'var(--color-accent-bg)', border: '1px solid var(--color-rule)',
            borderRadius: 'var(--radius-lg)', padding: 'var(--space-4)', marginTop: 'var(--space-5)',
          }}>
            <b style={{ display: 'block', fontSize: fs(0.875), fontWeight: 620, marginBottom: 'var(--space-1)' }}>
              Остались вопросы?
            </b>
            <p style={{ fontSize: fs(0.8125), lineHeight: 1.6, color: 'var(--color-text-soft)', margin: '0 0 var(--space-3)' }}>
              Задайте их в чате. Лунора отвечает, опираясь на вашу карту.
            </p>
            <Button onClick={onOpenChat}>Перейти в чат</Button>
          </div>

          {/* Следующая тема / возврат в профиль */}
          <button
            type="button"
            onClick={() => (nxt ? onOpenTheme(nxt.id) : onBack())}
            style={{
              display: 'flex', alignItems: 'center', justifyContent: 'space-between',
              gap: 'var(--space-3)', width: '100%', textAlign: 'left',
              marginTop: 'var(--space-5)', padding: 'var(--space-4)',
              border: '1px solid var(--color-rule)', borderRadius: 'var(--radius-lg)',
              background: 'var(--color-surface)', color: 'var(--color-text)',
              cursor: 'pointer', fontFamily: 'var(--type-family)',
            }}
          >
            <span>
              <span style={{ display: 'block', fontSize: fs(0.625), letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--color-text-soft)' }}>
                {nxt ? 'Следующая тема' : 'Это была последняя тема'}
              </span>
              <b style={{ fontSize: fs(0.9375), fontWeight: 640 }}>
                {nxt ? nxt.title : 'Вернуться в профиль'}
              </b>
            </span>
            <span aria-hidden style={{ fontSize: fs(1.25), color: 'var(--color-text-soft)', fontWeight: 300 }}>→</span>
          </button>
        </>
      )}
    </div>
  )
}
