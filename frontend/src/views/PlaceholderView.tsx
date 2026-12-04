import { Section } from '../ui'

/**
 * Честная заглушка для разделов, которые собираются в следующих под-слайсах
 * (Сегодня, Чаты, Разборы). Не выдаём пустоту за готовый экран.
 */
export function PlaceholderView({ title }: { title: string }) {
  return (
    <div style={{ padding: 'var(--space-5)' }}>
      <Section title={title}>
        <p style={{ color: 'var(--color-text-soft)', margin: 0 }}>
          Этот раздел появится в одном из следующих шагов интерфейса. Пока он не готов —
          показываем это честно, а не пустым экраном.
        </p>
      </Section>
    </div>
  )
}
