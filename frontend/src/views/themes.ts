// 11 тем в каноническом порядке TORDER (прототип 02-report.html, spec/themes.md).
// id (слаг) = то, что фронт шлёт в /api/theme/{user_id}/{slug}; title/q — дословно
// из THEMES/TQ прототипа. Один список на профиль и экран темы — копий не плодим
// (вторая копия расходится с первой при первой же правке).
export interface ThemeMeta {
  id: string
  title: string
  q: string
}

export const THEME_LIST: ThemeMeta[] = [
  { id: 'tCharacter', title: 'Характер и внутренний мир', q: 'Кто вы, когда никто не смотрит' },
  { id: 'tMind', title: 'Мышление и решения', q: 'Как вы думаете и принимаете решения' },
  { id: 'tLove', title: 'Отношения и любовь', q: 'Почему с одними легко, а с другими нет' },
  { id: 'tWork', title: 'Работа и карьера', q: 'Что вам подходит, а что разрушает' },
  { id: 'tTalent', title: 'Таланты и способности', q: 'Что даётся вам легче, чем другим' },
  { id: 'tMoney', title: 'Деньги и достаток', q: 'Как вы зарабатываете, тратите и копите' },
  { id: 'tEnergy', title: 'Энергия и здоровье', q: 'Откуда берутся силы и куда уходят' },
  { id: 'tFamily', title: 'Семья и род', q: 'Что связывает вас с близкими и родом' },
  { id: 'tPurpose', title: 'Путь и предназначение', q: 'Куда вы движетесь и зачем' },
  { id: 'tPeriod', title: 'Периоды жизни', q: 'Какой сейчас период и в чём его особенность' },
  { id: 'tCrisis', title: 'Кризисы и переломы', q: 'Как вы проходите трудные времена' },
]

export function nextTheme(id: string): ThemeMeta | null {
  const i = THEME_LIST.findIndex((t) => t.id === id)
  return i >= 0 && i + 1 < THEME_LIST.length ? THEME_LIST[i + 1] : null
}
