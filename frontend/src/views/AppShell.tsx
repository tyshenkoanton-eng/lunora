import { useEffect, useRef, type ReactNode } from 'react'
import { TabBar, type TabId } from '../ui'

/**
 * Каркас экрана Mini App: прокручиваемое содержимое + закреплённая снизу
 * нижняя навигация прототипа (Сегодня · Чаты · Разборы · Профиль).
 * Всё на токенах; высота = вьюпорт Telegram.
 * scrollKey меняется при переходе на другой экран → прокрутка в начало,
 * чтобы новый экран всегда открывался сверху (а не там, где был предыдущий).
 */
export function AppShell({
  active,
  onNav,
  badges,
  scrollKey,
  children,
}: {
  active: TabId
  onNav: (tab: TabId) => void
  badges?: Partial<Record<TabId, boolean>>
  scrollKey?: string
  children: ReactNode
}) {
  const mainRef = useRef<HTMLElement>(null)
  useEffect(() => {
    mainRef.current?.scrollTo({ top: 0 })
  }, [scrollKey])
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100vh',
        background: 'var(--color-bg)',
        color: 'var(--color-text)',
      }}
    >
      <main ref={mainRef} style={{ flex: 1, overflowY: 'auto', WebkitOverflowScrolling: 'touch' }}>
        {children}
      </main>
      <TabBar active={active} onNav={onNav} badges={badges} />
    </div>
  )
}
