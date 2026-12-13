/** مدیریت تم روز/شب — کلید تغییر در هدر، ذخیره در localStorage */
import { createContext, useContext, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import CssBaseline from '@mui/material/CssBaseline'
import { ThemeProvider } from '@mui/material/styles'
import { buildTheme, brand, gradientText } from '../theme'
import type { Brand, ThemeMode } from '../theme'

interface ThemeModeCtx {
  mode: ThemeMode
  brand: Brand
  toggle: () => void
  /** استایل اعداد/متن تاکیدی — در شب از گرادیان تیره استفاده نمی‌کنیم (کنتراست) */
  accent: React.CSSProperties
}

const Ctx = createContext<ThemeModeCtx | null>(null)

const MODE_KEY = 'tower_market_theme'

function initialMode(): ThemeMode {
  try {
    const v = localStorage.getItem(MODE_KEY)
    if (v === 'night' || v === 'day') return v
  } catch { /* ignore */ }
  return 'night'  // تم کیهانی مرجع — پیش‌فرض باز شدن سایت
}

export function ThemeModeProvider({ children }: { children: ReactNode }) {
  const [mode, setMode] = useState<ThemeMode>(initialMode)
  const value = useMemo<ThemeModeCtx>(() => ({
    mode,
    brand: brand(mode),
    toggle: () => setMode((m) => {
      const next = m === 'day' ? 'night' : 'day'
      try { localStorage.setItem(MODE_KEY, next) } catch { /* ignore */ }
      return next
    }),
    accent: gradientText,
  }), [mode])

  return (
    <ThemeProvider theme={useMemo(() => buildTheme(mode), [mode])}>
      <CssBaseline />
      <Ctx.Provider value={value}>{children}</Ctx.Provider>
    </ThemeProvider>
  )
}

export function useThemeMode(): ThemeModeCtx {
  const ctx = useContext(Ctx)
  if (!ctx) throw new Error('useThemeMode outside ThemeModeProvider')
  return ctx
}
