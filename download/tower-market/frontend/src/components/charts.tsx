/** نمودارهای SVG سبک برند — خطی (روند)، میله‌ای (مقایسه)، دونات (تفکیک) — واکنش‌گرا و رویایی (v1.11) */
import Box from '@mui/material/Box'
import { useThemeMode } from '../state/themeMode'

/** برچسب دورهٔ جلالی 1405-09 → آذر ۱۴۰۵ */
const FA_MONTHS = ['فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
  'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند']
export function periodFa(label: string): string {
  try {
    const [y, m] = label.split('-')
    return `${FA_MONTHS[Number(m) - 1] ?? m} ${y}`
  } catch { return label }
}
/** برچسب کوتاه برای محور: ماه شمسی */
export function periodShort(label: string): string {
  try {
    const m = Number(label.split('-')[1])
    return FA_MONTHS[m - 1]?.slice(0, 3) ?? label
  } catch { return label }
}

function fmtM(r: number): string {
  if (Math.abs(r) >= 1e9) return `${(r / 1e9).toFixed(1)} میلیارد`
  if (Math.abs(r) >= 1e6) return `${Math.round(r / 1e6)} م`
  return `${Math.round(r / 1e3)} ه`
}

interface TrendPoint { label: string; a: number; b: number }

/** نمودار خطی دو سری — a: قبض‌شده، b: وصول‌شده (یا درآمد/هزینه) */
export function TrendLine({ points, labelA, labelB, height = 190 }: {
  points: TrendPoint[]; labelA: string; labelB: string; height?: number
}) {
  const { accent } = useThemeMode()
  if (points.length === 0) return null
  const W = 640, H = height, pad = { top: 14, right: 12, bottom: 30, left: 46 }
  const iw = W - pad.left - pad.right, ih = H - pad.top - pad.bottom
  const max = Math.max(...points.flatMap((p) => [p.a, p.b]), 1)
  const x = (i: number) => pad.left + (points.length === 1 ? iw / 2 : (i * iw) / (points.length - 1))
  const y = (v: number) => pad.top + ih - (v / max) * ih
  const path = (key: 'a' | 'b') => points.map((p, i) => `${i === 0 ? 'M' : 'L'}${x(i)},${y(p[key])}`).join(' ')
  const area = `M${x(0)},${y(points[0].a)} ${points.map((p, i) => `L${x(i)},${y(p.a)}`).join(' ')} L${x(points.length - 1)},${pad.top + ih} L${x(0)},${pad.top + ih} Z`
  return (
    <Box sx={{ width: '100%', overflowX: 'auto' }}>
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" height={H} style={{ minWidth: 320 }}>
        <defs>
          <linearGradient id="tlFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#a78bfa" stopOpacity="0.28" />
            <stop offset="100%" stopColor="#a78bfa" stopOpacity="0" />
          </linearGradient>
        </defs>
        {[0, 0.5, 1].map((f) => (
          <line key={f} x1={pad.left} x2={W - pad.right} y1={y(max * f)} y2={y(max * f)}
            stroke="currentColor" strokeOpacity="0.09" strokeDasharray="3 5" />
        ))}
        <text x={pad.left - 6} y={y(max) + 4} textAnchor="end" fontSize="9" fill="currentColor" opacity="0.55">{fmtM(max)}</text>
        <text x={pad.left - 6} y={y(0) + 4} textAnchor="end" fontSize="9" fill="currentColor" opacity="0.55">۰</text>
        <path d={area} fill="url(#tlFill)" />
        <path d={path('a')} fill="none" stroke="#a78bfa" strokeWidth="2.4" strokeLinecap="round" />
        <path d={path('b')} fill="none" stroke="#f472b6" strokeWidth="2.4" strokeLinecap="round" strokeDasharray="1 0" />
        {points.map((p, i) => (
          <g key={p.label}>
            <circle cx={x(i)} cy={y(p.a)} r="3" fill="#a78bfa" />
            <circle cx={x(i)} cy={y(p.b)} r="3" fill="#f472b6" />
            <text x={x(i)} y={H - 10} textAnchor="middle" fontSize="9.5" fill="currentColor" opacity="0.65">{periodShort(p.label)}</text>
          </g>
        ))}
      </svg>
      <Box sx={{ display: 'flex', gap: 2, justifyContent: 'center', mt: 0.5 }}>
        {[{ c: '#a78bfa', t: labelA }, { c: '#f472b6', t: labelB }].map((l) => (
          <Box key={l.t} sx={{ display: 'flex', alignItems: 'center', gap: 0.6 }}>
            <Box sx={{ width: 14, height: 3, borderRadius: 2, bgcolor: l.c }} />
            <span style={{ fontSize: 11, opacity: 0.75, color: accent?.color as string }}>{l.t}</span>
          </Box>
        ))}
      </Box>
    </Box>
  )
}

interface BarPoint { label: string; value: number; color?: string }

/** نمودار میله‌ای عمودی — برای مقایسهٔ دوره‌ای یا سرفصل‌ها */
export function BarChart({ points, height = 200 }: { points: BarPoint[]; height?: number }) {
  if (points.length === 0) return null
  const W = 640, H = height, pad = { top: 16, right: 12, bottom: 30, left: 46 }
  const iw = W - pad.left - pad.right, ih = H - pad.top - pad.bottom
  const max = Math.max(...points.map((p) => Math.abs(p.value)), 1)
  const bw = Math.min(38, (iw / points.length) * 0.6)
  return (
    <Box sx={{ width: '100%', overflowX: 'auto' }}>
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" height={H} style={{ minWidth: 320 }}>
        {[0, 0.5, 1].map((f, i) => (
          <line key={i} x1={pad.left} x2={W - pad.right} y1={pad.top + ih - f * ih} y2={pad.top + ih - f * ih}
            stroke="currentColor" strokeOpacity="0.09" strokeDasharray="3 5" />
        ))}
        <text x={pad.left - 6} y={pad.top + 4} textAnchor="end" fontSize="9" fill="currentColor" opacity="0.55">{fmtM(max)}</text>
        {points.map((p, i) => {
          const cx = pad.left + ((i + 0.5) * iw) / points.length
          const h = (Math.abs(p.value) / max) * ih
          return (
            <g key={p.label + i}>
              <rect x={cx - bw / 2} y={pad.top + ih - h} width={bw} height={h} rx={7}
                fill={p.color ?? 'url(#bcGrad)'} opacity="0.92" />
              <text x={cx} y={H - 10} textAnchor="middle" fontSize="9.5" fill="currentColor" opacity="0.65">
                {p.label.length > 10 ? periodShort(p.label) : p.label}
              </text>
            </g>
          )
        })}
        <defs>
          <linearGradient id="bcGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#c084fc" />
            <stop offset="100%" stopColor="#818cf8" />
          </linearGradient>
        </defs>
      </svg>
    </Box>
  )
}

export interface DonutSlice { label: string; value: number; color: string }

/** دونات تفکیک سرفصل — با جدول راهنمای کنار */
export function DonutChart({ slices, size = 170 }: { slices: DonutSlice[]; size?: number }) {
  const total = slices.reduce((s, x) => s + x.value, 0)
  if (total <= 0 || slices.length === 0) return null
  const r = size / 2 - 14, c = size / 2
  let acc = 0
  const circ = 2 * Math.PI * r
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2.5, flexWrap: 'wrap' }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} style={{ flexShrink: 0 }}>
        {slices.map((s) => {
          const frac = s.value / total
          const dash = `${frac * circ} ${circ}`
          const offset = -acc * circ
          acc += frac
          return (
            <circle key={s.label} cx={c} cy={c} r={r} fill="none" stroke={s.color}
              strokeWidth="17" strokeDasharray={dash} strokeDashoffset={offset}
              transform={`rotate(-90 ${c} ${c})`} strokeLinecap="butt" opacity="0.94" />
          )
        })}
      </svg>
      <Box sx={{ flex: 1, minWidth: 180 }}>
        {slices.map((s) => (
          <Box key={s.label} sx={{ display: 'flex', alignItems: 'center', gap: 1, py: 0.35 }}>
            <Box sx={{ width: 10, height: 10, borderRadius: '3px', bgcolor: s.color, flexShrink: 0 }} />
            <span style={{ fontSize: 12, flex: 1 }}>{s.label}</span>
            <span style={{ fontSize: 12, opacity: 0.7 }}>{fmtM(s.value)}</span>
            <span style={{ fontSize: 11, opacity: 0.55, minWidth: 34, textAlign: 'left' }}>
              {Math.round((s.value / total) * 100)}٪
            </span>
          </Box>
        ))}
      </Box>
    </Box>
  )
}

/** پالت رویایی برای دونات‌ها */
export const DONUT_COLORS = ['#8b5cf6', '#ec4899', '#6366f1', '#f59e0b', '#10b981',
  '#06b6d4', '#f43f5e', '#84cc16', '#a855f7', '#f97316']
