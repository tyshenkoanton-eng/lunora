import { useState, useEffect } from 'react'
import { StarField } from './components/StarField'
import { WelcomeScreen } from './screens/WelcomeScreen'
import { OnboardScreen } from './screens/OnboardScreen'
import { AppShell } from './views/AppShell'
import { ProfileView } from './views/ProfileView'
import { PlaceholderView } from './views/PlaceholderView'
import { SchoolScreen } from './views/SchoolScreen'
import { ElementView } from './views/ElementView'
import type { TabId, SchoolId } from './ui'
import { api } from './hooks/useApi'

type Stage = 'welcome' | 'onboard' | 'app'
type Pushed =
  | { type: 'school'; school: SchoolId }
  | { type: 'element'; fromSchool: SchoolId; apiSchool: string; key: string; label: string }
  | null

export default function App() {
  const [stage, setStage] = useState<Stage>('welcome')
  const [tab, setTab] = useState<TabId>('profile')
  const [pushed, setPushed] = useState<Pushed>(null)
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

  const navTab = (t: TabId) => {
    setPushed(null)
    setTab(t)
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

  let content
  if (pushed?.type === 'element') {
    content = (
      <ElementView
        school={pushed.apiSchool}
        elementKey={pushed.key}
        label={pushed.label}
        onBack={() => setPushed({ type: 'school', school: pushed.fromSchool })}
      />
    )
  } else if (pushed?.type === 'school' && chartData) {
    const school = pushed.school
    content = (
      <SchoolScreen
        school={school}
        chartData={chartData}
        onOpenElement={(apiSchool, key, label) =>
          setPushed({ type: 'element', fromSchool: school, apiSchool, key, label })
        }
        onOpenSchool={(s) => setPushed({ type: 'school', school: s })}
        onBack={() => setPushed(null)}
      />
    )
  } else if (tab === 'profile' && userId && chartData) {
    content = (
      <ProfileView
        userId={userId}
        chartData={chartData}
        name={name}
        onOpenSchool={(s) => setPushed({ type: 'school', school: s })}
      />
    )
  } else if (tab === 'today') {
    content = <PlaceholderView title="Сегодня" />
  } else if (tab === 'chat') {
    content = <PlaceholderView title="Чаты" />
  } else {
    content = <PlaceholderView title="Разборы" />
  }

  const scrollKey = pushed
    ? pushed.type === 'element'
      ? `element:${pushed.apiSchool}:${pushed.key}`
      : `school:${pushed.school}`
    : `tab:${tab}`

  return (
    <AppShell active={tab} onNav={navTab} badges={{ chat: false, shop: false }} scrollKey={scrollKey}>
      {content}
    </AppShell>
  )
}
