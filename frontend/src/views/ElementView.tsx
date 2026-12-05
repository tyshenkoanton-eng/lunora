import { useEffect, useState } from 'react'
import { Card, CoverageNote, Divider, Skeleton } from '../ui'
import { api } from '../hooks/useApi'

interface ElementData {
  school: string
  key: string
  state: 'interpreted' | 'not_interpreted' | 'not_computed'
  factor?: string | null
  text?: string | null
  coverage?: string | null
  references?: Array<{ author: string; source: string; bucket: string }>
  note?: string | null
}

const BUCKET_RU: Record<string, string> = {
  free: 'открытый источник',
  paid: 'книжный источник',
  grey: 'сверка по источнику',
}

const SCHOOL_RU: Record<string, string> = {
  western: 'Западная астрология',
  vedic: 'Ведическая астрология',
  bazi: 'Ба-Цзы',
  numerology: 'Нумерология',
}

/**
 * Разбор одного элемента чертежа (Ш-60…69 / Ш-32–40 / Ш-39 / Ш-34).
 * Тап по элементу всегда отвечает: трактовка или честная заглушка.
 * «Как посчитано» с эфемеридными данными добавляется в S5-5.
 */
export function ElementView({
  school,
  elementKey,
  label,
  onBack,
}: {
  school: string
  elementKey: string
  label: string
  onBack: () => void
}) {
  const [data, setData] = useState<ElementData | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let alive = true
    setLoading(true)
    api<ElementData>(`/api/i/element/${school}/${elementKey}`)
      .then((d) => alive && setData(d))
      .catch(() => {})
      .finally(() => alive && setLoading(false))
    return () => {
      alive = false
    }
  }, [school, elementKey])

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
        ‹ Назад · {SCHOOL_RU[school] ?? 'Чертёж'}
      </button>

      <h1 style={{ fontSize: 'calc(var(--type-base) * var(--type-scale))', fontWeight: 600, margin: '0 0 var(--space-4)' }}>
        {label}
      </h1>

      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
          <Skeleton />
          <Skeleton width="92%" />
          <Skeleton width="68%" />
        </div>
      ) : data?.state === 'interpreted' && data.text ? (
        <>
          <Card>
            <p style={{ margin: 0, lineHeight: 1.6 }}>{data.text}</p>
          </Card>
          {data.coverage === 'low_coverage' && (
            <p style={{ fontSize: 'calc(var(--type-base) * 0.8125)', color: 'var(--color-text-soft)', marginTop: 'var(--space-3)' }}>
              Пока это один голос — со временем добавим ещё источники.
            </p>
          )}
          {data.references && data.references.length > 0 && (
            <>
              <Divider label="Источники" />
              <ul style={{ margin: 0, paddingLeft: 'var(--space-5)', color: 'var(--color-text-soft)', fontSize: 'calc(var(--type-base) * 0.8125)' }}>
                {data.references.map((r, i) => (
                  <li key={i} style={{ marginBottom: 'var(--space-1)' }}>
                    {r.author}, {r.source} — {BUCKET_RU[r.bucket] ?? r.bucket}
                  </li>
                ))}
              </ul>
            </>
          )}
        </>
      ) : (
        <CoverageNote>{data?.note}</CoverageNote>
      )}
    </div>
  )
}
