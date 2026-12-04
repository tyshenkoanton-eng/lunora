import { useState, useEffect } from 'react'
import { StarField } from './components/StarField'
import { WelcomeScreen } from './screens/WelcomeScreen'
import { OnboardScreen } from './screens/OnboardScreen'
import { AppShell } from './views/AppShell'
import { ProfileView } from './views/ProfileView'
import { PlaceholderView } from './views/PlaceholderView'
import type { TabId } from './ui'
import { api } from './hooks/useApi'

type Stage = 'welcome' | 'onboard' | 'app'

export default function App() {
  const [stage, setStage] = useState<Stage>('welcome')
  const [tab, setTab] = useState<TabId>('profile')
  const [userId, setUserId] = useState<string | null>(localStorage.getItem('lunora_user_id'))
  const [chartData, setChartData] = useState<Record<string, unknown> | null>(null)

  useEffect(() => {
    const tg = window.Telegram?.WebApp
    if (tg) { tg.ready(); tg.expand() }
  }, [])

  useEffect(() => {
    if (!userId) return
    api<Record<string, unknown>>(`/api/chart/${userId}`)
      .then(data => {
        setChartData(data)
        setStage('app')
      })
      .catch(() => {
        localStorage.removeItem('lunora_user_id')
        setUserId(null)
        setStage('welcome')
      })
  }, [userId])

  const handleOnboardComplete = (data: { user_id: string; chart: Record<string, unknown> }) => {
    setUserId(data.user_id)
    setChartData(data.chart)
    setStage('app')
    setTab('profile')
  }

  if (stage === 'welcome') {
    return (
      <>
        <StarField />
        <WelcomeScreen onStart={() => setStage('onboard')} />
      </>
    )
  }

  if (stage === 'onboard') {
    return (
      <>
        <StarField />
        <OnboardScreen onComplete={handleOnboardComplete} />
      </>
    )
  }

  const name = localStorage.getItem('lunora_name') || 'Ваша карта'

  return (
    <AppShell active={tab} onNav={setTab} badges={{ chat: false, shop: false }}>
      {tab === 'profile' && userId && chartData ? (
        <ProfileView userId={userId} chartData={chartData} name={name} />
      ) : tab === 'today' ? (
        <PlaceholderView title="Сегодня" />
      ) : tab === 'chat' ? (
        <PlaceholderView title="Чаты" />
      ) : (
        <PlaceholderView title="Разборы" />
      )}
    </AppShell>
  )
}
