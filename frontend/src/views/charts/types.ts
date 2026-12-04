// Общие типы данных чертежей (из продуктовой проекции карты, /api/chart).

export interface ChartPlanet {
  name: string
  longitude: number
  sign: string
  degree_in_sign: number
  house?: number | null
}

export interface ChartHouse {
  number: number
  longitude: number
}

export interface ChartAngle {
  longitude: number
}

export interface ChartAspect {
  planet1: string
  planet2: string
  aspect_type: string
}

export interface WesternData {
  planets?: ChartPlanet[]
  houses?: ChartHouse[]
  asc?: ChartAngle | null
  mc?: ChartAngle | null
  aspects?: ChartAspect[]
}
