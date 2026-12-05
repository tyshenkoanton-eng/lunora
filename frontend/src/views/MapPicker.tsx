import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

/**
 * Выбор точки рождения на карте (Leaflet + OpenStreetMap). Тап по карте ставит
 * пин и отдаёт координаты наверх; ближайший город и часовой пояс считает бэк
 * (/api/geocode/reverse). Цвет пина берём из CSS-токена (ADR-003: без хардкода
 * цвета в коде). Тайлы грузит браузер пользователя — наш сервер данные не шлёт.
 */
export function MapPicker({
  lat,
  lon,
  onPick,
}: {
  lat: number | null
  lon: number | null
  onPick: (lat: number, lon: number) => void
}) {
  const boxRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<L.Map | null>(null)
  const markerRef = useRef<L.CircleMarker | null>(null)
  const onPickRef = useRef(onPick)
  onPickRef.current = onPick

  useEffect(() => {
    if (!boxRef.current || mapRef.current) return
    const css = (name: string) =>
      getComputedStyle(document.documentElement).getPropertyValue(name).trim() || 'green'
    const accent = css('--color-accent')

    const map = L.map(boxRef.current, { attributionControl: true, zoomControl: true })
    mapRef.current = map
    if (lat !== null && lon !== null) map.setView([lat, lon], 10)
    else map.setView([58, 60], 3) // широкий обзор

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '© OpenStreetMap',
    }).addTo(map)

    const place = (la: number, lo: number) => {
      if (markerRef.current) markerRef.current.setLatLng([la, lo])
      else {
        markerRef.current = L.circleMarker([la, lo], {
          radius: 8, color: accent, fillColor: accent, fillOpacity: 0.9, weight: 2,
        }).addTo(map)
      }
    }
    if (lat !== null && lon !== null) place(lat, lon)

    map.on('click', (e: L.LeafletMouseEvent) => {
      place(e.latlng.lat, e.latlng.lng)
      onPickRef.current(
        Math.round(e.latlng.lat * 1e5) / 1e5,
        Math.round(e.latlng.lng * 1e5) / 1e5,
      )
    })

    // контейнер раскрывается по кнопке — пересчитать размеры после появления
    setTimeout(() => map.invalidateSize(), 60)

    return () => {
      map.remove()
      mapRef.current = null
      markerRef.current = null
    }
    // монтируем один раз; обновление пина извне не требуется (пин ставит сам клик)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div
      ref={boxRef}
      style={{
        height: '42vh',
        width: '100%',
        borderRadius: 'var(--radius-md)',
        overflow: 'hidden',
        border: '1px solid var(--color-rule)',
      }}
    />
  )
}
