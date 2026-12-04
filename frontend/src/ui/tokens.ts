// СГЕНЕРИРОВАНО scripts/frontend/gen_tokens.py из docs/grillmax/tokens.json — руками не править (make tokens).

export const SCHOOL_COLORS = {
  west: '#4C5BA6',
  ved: '#BE7E2A',
  bazi: '#2C8A9E',
  num: '#8A5A9B',
} as const

export type SchoolId = keyof typeof SCHOOL_COLORS

// Длительности (секунды), зеркало --motion-duration-* из tokens.css.
export const DURATION = {
  instant: 0.1,
  fast: 0.2,
  base: 0.3,
  slow: 0.4,
} as const

// Пружины для Framer Motion. damping/response — язык Apple (WWDC 2018),
// bounce = 1 - damping, duration = response. Критически задемпфированы
// по умолчанию (bounce 0); bounce только там, где был импульс жеста.
export const SPRING = {
  move: { type: 'spring' as const, bounce: 0.0, duration: 0.4 },
  rotate: { type: 'spring' as const, bounce: 0.2, duration: 0.4 },
  sheet: { type: 'spring' as const, bounce: 0.2, duration: 0.3 },
} as const

