import type { ReactNode } from 'react'

export type TabId = 'today' | 'chat' | 'shop' | 'profile'

// Иконки из прототипа (02-report.html, #tabbar): stroke=currentColor — цвет
// наследуется из токена, активность различается цветом, не размером.
const ICONS: Record<TabId, ReactNode> = {
  today: (
    <path d="M12 2.6v2.6M12 18.8v2.6M2.6 12h2.6M18.8 12h2.6M5.3 5.3l1.9 1.9M16.8 16.8l1.9 1.9M18.7 5.3l-1.9 1.9M7.2 16.8l-1.9 1.9M16.6 12a4.6 4.6 0 1 1-9.2 0 4.6 4.6 0 0 1 9.2 0z" />
  ),
  chat: (
    <path d="M4 6.4a2.4 2.4 0 0 1 2.4-2.4h11.2A2.4 2.4 0 0 1 20 6.4v8.4a2.4 2.4 0 0 1-2.4 2.4H9.6L5.2 20.6a.6.6 0 0 1-1-.5v-2.9H6.4A2.4 2.4 0 0 1 4 14.8z" />
  ),
  shop: (
    <>
      <rect x="3.2" y="4.2" width="7.6" height="7.6" rx="1.3" />
      <rect x="3.2" y="13" width="7.6" height="7.6" rx="1.3" />
      <rect x="12" y="13" width="7.6" height="7.6" rx="1.3" />
      <rect x="14.4" y="1.8" width="7.6" height="7.6" rx="1.3" strokeDasharray="3 2.2" />
    </>
  ),
  profile: (
    <>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="9.6" r="3.2" />
      <path d="M5.6 19.2a6.8 6.8 0 0 1 12.8 0" strokeLinecap="round" />
    </>
  ),
}

const TABS: { id: TabId; label: string }[] = [
  { id: 'today', label: 'Сегодня' },
  { id: 'chat', label: 'Чаты' },
  { id: 'shop', label: 'Разборы' },
  { id: 'profile', label: 'Профиль' },
]

export function TabBar({
  active,
  onNav,
  badges = {},
}: {
  active: TabId
  onNav: (tab: TabId) => void
  badges?: Partial<Record<TabId, boolean>>
}) {
  return (
    <nav
      style={{
        display: 'flex',
        borderTop: '1px solid var(--color-rule)',
        background: 'var(--color-surface)',
        paddingBottom: 'env(safe-area-inset-bottom)',
      }}
    >
      {TABS.map(({ id, label }) => {
        const on = id === active
        return (
          <button
            key={id}
            type="button"
            aria-current={on ? 'page' : undefined}
            onClick={() => onNav(id)}
            style={{
              flex: 1,
              position: 'relative',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 'var(--space-1)',
              padding: 'var(--space-2) var(--space-1) var(--space-3)',
              border: 'none',
              background: 'none',
              cursor: 'pointer',
              fontFamily: 'var(--type-family)',
              fontSize: 'calc(var(--type-base) * 0.625)',
              fontWeight: 600,
              letterSpacing: '0.01em',
              color: on ? 'var(--color-accent)' : 'var(--color-text-soft)',
            }}
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth={on ? 1.9 : 1.6}
              strokeLinejoin="round"
              style={{ width: 'var(--space-5)', height: 'var(--space-5)' }}
              aria-hidden
            >
              {ICONS[id]}
            </svg>
            {label}
            {badges[id] && (
              <span
                aria-hidden
                style={{
                  position: 'absolute',
                  top: 'var(--space-1)',
                  right: 'calc(50% - var(--space-4))',
                  width: 'var(--space-2)',
                  height: 'var(--space-2)',
                  borderRadius: 'var(--radius-pill)',
                  background: 'var(--color-decor)',
                }}
              />
            )}
          </button>
        )
      })}
    </nav>
  )
}
