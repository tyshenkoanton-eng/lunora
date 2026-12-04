import type { ReactNode } from 'react'
import { TabBar, type TabId } from '../ui'

/**
 * Каркас экрана Mini App: прокручиваемое содержимое + закреплённая снизу
 * нижняя навигация прототипа (Сегодня · Чаты · Разборы · Профиль).
 * Всё на токенах; высота = вьюпорт Telegram.
 */
export function AppShell({
  active,
  onNav,
  badges,
  children,
}: {
  active: TabId
  onNav: (tab: TabId) => void
  badges?: Partial<Record<TabId, boolean>>
  children: ReactNode
}) {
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
      <main style={{ flex: 1, overflowY: 'auto', WebkitOverflowScrolling: 'touch' }}>
        {children}
      </main>
      <TabBar active={active} onNav={onNav} badges={badges} />
    </div>
  )
}
