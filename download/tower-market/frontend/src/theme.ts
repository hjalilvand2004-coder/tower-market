import { createTheme } from '@mui/material/styles'
import { faIR } from '@mui/material/locale'

/** سیستم طراحی «بازار برج» v3 — دو تم روز (گرم و شاد) و شب (ظریف و عمیق)
 *  سطوح گلس، گرادیان‌های برند، سایه‌های لطیف دو لایه؛ راست‌به‌چپ از ابتدا */

export type ThemeMode = 'day' | 'night'

/** ثابت‌های برند — مشترک بین دو تم */
export const BRAND = {
  teal: '#0d9488',
  tealDark: '#047857',
  tealDeep: '#065f46',
  tealLight: '#2dd4bf',
  mint: '#5eead4',
  amber: '#d97706',
  amberLight: '#f59e0b',
  gradientPrimary: 'linear-gradient(135deg, #14b8a6 0%, #0d9488 45%, #047857 100%)',
  gradientHero: 'linear-gradient(128deg, #0f766e 0%, #047857 55%, #064e3b 100%)',
  gradientAmber: 'linear-gradient(135deg, #fbbf24 0%, #d97706 100%)',
  glow: '0 8px 24px rgba(13,148,136,0.30)',
  glowHover: '0 12px 34px rgba(13,148,136,0.42)',
}

/** متن گرادیانی — برای اعداد و عناوین شاخص (روی هر پس‌زمینه‌ای) */
export const gradientText = {
  background: BRAND.gradientPrimary,
  WebkitBackgroundClip: 'text',
  backgroundClip: 'text',
  color: 'transparent',
  WebkitTextFillColor: 'transparent',
} as const

/** پالت‌های دو تم — روز: گرم و شاد (کرم/عسلی + زمرد)؛ شب: سبز-ذغالی ظریف */
const PALETTES = {
  day: {
    bg: '#f6f1e7',
    bgFallback: 'linear-gradient(180deg, #f8f3ea 0%, #f1ece1 100%)',
    paper: '#ffffff',
    paperGlass: 'rgba(255,255,255,0.78)',
    paperGlassSoft: 'rgba(255,255,255,0.55)',
    ink: '#33291f',
    inkSecondary: '#8a7a63',
    divider: 'rgba(120,94,56,0.13)',
    border: 'rgba(190,160,110,0.22)',
    starGlow1: 'rgba(251,176,64,0.16)',
    starGlow2: 'rgba(94,234,212,0.14)',
    shadow: '0 2px 10px rgba(139,108,53,0.07), 0 10px 34px rgba(139,108,53,0.07)',
    shadowHover: '0 4px 14px rgba(139,108,53,0.10), 0 18px 44px rgba(139,108,53,0.13)',
    softSurface: 'rgba(255,255,255,0.62)',
    softHover: '#ffffff',
    selectedBg: 'rgba(217,119,6,0.09)',
    selectedInk: '#92400e',
    rowHover: 'rgba(217,119,6,0.045)',
    dotTexture: 'rgba(13,148,136,0.10)',
    focusRing: 'rgba(217,119,6,0.14)',
    scrollThumb: 'rgba(139,108,53,0.30)',
  },
  night: {
    bg: '#0a100d',
    bgFallback: 'linear-gradient(180deg, #0c130f 0%, #080d0a 100%)',
    paper: '#121b16',
    paperGlass: 'rgba(23,34,28,0.72)',
    paperGlassSoft: 'rgba(23,34,28,0.50)',
    ink: '#e3efe7',
    inkSecondary: '#93a89b',
    divider: 'rgba(151,199,166,0.11)',
    border: 'rgba(151,199,166,0.16)',
    starGlow1: 'rgba(45,212,191,0.11)',
    starGlow2: 'rgba(45,212,191,0.07)',
    shadow: '0 2px 10px rgba(0,0,0,0.30), 0 12px 36px rgba(0,0,0,0.30)',
    shadowHover: '0 4px 14px rgba(0,0,0,0.35), 0 20px 50px rgba(0,0,0,0.42)',
    softSurface: 'rgba(255,255,255,0.035)',
    softHover: 'rgba(255,255,255,0.07)',
    selectedBg: 'rgba(45,212,191,0.10)',
    selectedInk: '#7ff0d6',
    rowHover: 'rgba(45,212,191,0.05)',
    dotTexture: 'rgba(94,234,212,0.12)',
    focusRing: 'rgba(45,212,191,0.14)',
    scrollThumb: 'rgba(94,234,212,0.28)',
  },
} as const

export function brand(mode: ThemeMode) {
  const p = PALETTES[mode]
  return {
    ...BRAND,
    mode,
    gradientSoft: mode === 'day'
      ? 'linear-gradient(135deg, rgba(45,212,191,0.13) 0%, rgba(251,191,36,0.10) 100%)'
      : 'linear-gradient(135deg, rgba(45,212,191,0.12) 0%, rgba(45,212,191,0.04) 100%)',
    ...p,
  }
}

export type Brand = ReturnType<typeof brand>

export function buildTheme(mode: ThemeMode) {
  const p = PALETTES[mode]
  const dark = mode === 'night'
  return createTheme(
    {
      direction: 'rtl',
      palette: {
        mode: dark ? 'dark' : 'light',
        primary: { main: dark ? BRAND.tealLight : BRAND.teal, dark: BRAND.tealDark, light: BRAND.tealLight, contrastText: '#ffffff' },
        secondary: { main: dark ? BRAND.amberLight : BRAND.amber },
        text: { primary: p.ink, secondary: p.inkSecondary },
        background: { default: p.bg, paper: p.paper },
        error: { main: dark ? '#f87171' : '#dc2626' },
        success: { main: dark ? '#34d399' : '#059669' },
        warning: { main: dark ? '#fbbf24' : '#d97706' },
        info: { main: dark ? '#38bdf8' : '#0284c7' },
        divider: p.divider,
      },
      typography: {
        fontFamily: '"Vazirmatn", "Segoe UI", Tahoma, sans-serif',
        h3: { fontWeight: 900, letterSpacing: -0.8 },
        h4: { fontWeight: 800, letterSpacing: -0.6 },
        h5: { fontWeight: 800, letterSpacing: -0.3 },
        h6: { fontWeight: 800, letterSpacing: -0.2 },
        subtitle1: { fontWeight: 700 },
        subtitle2: { fontWeight: 700 },
        body2: { lineHeight: 1.9 },
        button: { fontWeight: 700, textTransform: 'none', letterSpacing: 0.1 },
        overline: { fontWeight: 800, letterSpacing: 1.6 },
        caption: { fontWeight: 500 },
      },
      shape: { borderRadius: 14 },
      components: {
        MuiCssBaseline: {
          styleOverrides: {
            body: {
              background: [
                `radial-gradient(1100px 540px at 88% -12%, ${p.starGlow1} 0%, transparent 62%)`,
                `radial-gradient(860px 480px at -6% 30%, ${p.starGlow2} 0%, transparent 60%)`,
                `radial-gradient(720px 520px at 58% 110%, ${dark ? 'rgba(45,212,191,0.07)' : 'rgba(251,191,36,0.08)'} 0%, transparent 58%)`,
                p.bgFallback,
              ].join(', '),
              backgroundAttachment: 'fixed',
              color: p.ink,
              '& ::selection': { background: dark ? 'rgba(45,212,191,0.30)' : 'rgba(251,191,36,0.30)' },
              '& ::-webkit-scrollbar': { width: 10, height: 10 },
              '& ::-webkit-scrollbar-thumb': {
                background: p.scrollThumb, borderRadius: 8,
                border: '2px solid transparent', backgroundClip: 'content-box',
              },
              '& ::-webkit-scrollbar-track': { background: 'transparent' },
            },
            '@keyframes fadeUp': {
              from: { opacity: 0, transform: 'translateY(12px)' },
              to: { opacity: 1, transform: 'translateY(0)' },
            },
            '@keyframes popIn': {
              from: { opacity: 0, transform: 'scale(.95)' },
              to: { opacity: 1, transform: 'scale(1)' },
            },
          },
        },
        MuiButton: {
          defaultProps: { disableElevation: true },
          styleOverrides: {
            root: { borderRadius: 12, paddingInline: 20, paddingBlock: 8, transition: 'all .2s cubic-bezier(.4,0,.2,1)' },
            containedPrimary: {
              backgroundImage: BRAND.gradientPrimary,
              boxShadow: BRAND.glow,
              '&:hover': { backgroundImage: BRAND.gradientPrimary, transform: 'translateY(-2px)', boxShadow: BRAND.glowHover },
              '&:active': { transform: 'translateY(0) scale(.99)' },
            },
            outlined: { borderWidth: 1.2, '&:hover': { borderWidth: 1.2 } },
            sizeLarge: { paddingBlock: 11, fontSize: '1rem', borderRadius: 13 },
            sizeSmall: { paddingInline: 13, paddingBlock: 4, borderRadius: 10 },
          },
        },
        MuiCard: {
          defaultProps: { elevation: 0 },
          styleOverrides: {
            root: {
              borderRadius: 18,
              border: `1px solid ${p.border}`,
              background: p.paperGlass,
              backdropFilter: 'blur(12px)',
              WebkitBackdropFilter: 'blur(12px)',
              boxShadow: p.shadow,
            },
          },
        },
        MuiPaper: {
          defaultProps: { elevation: 0 },
          styleOverrides: { root: { backgroundImage: 'none' }, rounded: { borderRadius: 16 } },
        },
        MuiAppBar: {
          styleOverrides: {
            root: { backdropFilter: 'blur(16px) saturate(1.4)', WebkitBackdropFilter: 'blur(16px) saturate(1.4)' },
          },
        },
        MuiChip: {
          styleOverrides: {
            root: { fontWeight: 700, borderRadius: 9 },
            sizeSmall: { height: 24 },
            filledPrimary: { backgroundImage: BRAND.gradientPrimary, color: '#fff' },
          },
        },
        MuiOutlinedInput: {
          styleOverrides: {
            root: {
              borderRadius: 12,
              backgroundColor: p.softSurface,
              transition: 'all .18s ease',
              '&:hover': { backgroundColor: p.softHover },
              '&.Mui-focused': {
                backgroundColor: p.paper,
                boxShadow: `0 0 0 4px ${p.focusRing}`,
              },
              '& fieldset': { borderColor: p.divider },
              '&:hover fieldset': { borderColor: dark ? 'rgba(45,212,191,0.5)' : 'rgba(13,148,136,0.5)' },
              '&.Mui-focused fieldset': { borderColor: dark ? BRAND.tealLight : BRAND.teal, borderWidth: 1.4 },
            },
          },
        },
        MuiInputLabel: { styleOverrides: { root: { fontWeight: 600, fontSize: '0.9rem' } } },
        MuiAlert: {
          defaultProps: { variant: 'outlined' },
          styleOverrides: {
            root: { borderRadius: 14, borderWidth: 1, backdropFilter: 'blur(8px)', alignItems: 'center' },
          },
        },
        MuiDialog: {
          styleOverrides: {
            paper: {
              borderRadius: 22,
              background: dark ? 'rgba(18,27,22,0.94)' : 'rgba(255,255,255,0.93)',
              backdropFilter: 'blur(20px)',
              boxShadow: '0 28px 76px rgba(2,16,12,0.32)',
            },
          },
        },
        MuiTooltip: {
          styleOverrides: { tooltip: { borderRadius: 9, fontWeight: 600, fontSize: '0.72rem' } },
        },
        MuiTableCell: {
          styleOverrides: {
            head: {
              fontWeight: 800,
              background: dark ? 'rgba(45,212,191,0.06)' : 'rgba(13,148,136,0.06)',
              color: dark ? BRAND.mint : BRAND.tealDeep,
              whiteSpace: 'nowrap',
              borderBottomWidth: 2,
              borderBottomColor: p.border,
            },
            root: { borderColor: p.divider },
          },
        },
        MuiTableContainer: {
          styleOverrides: {
            root: {
              borderRadius: 16,
              border: `1px solid ${p.border}`,
              background: p.paperGlass,
              backdropFilter: 'blur(10px)',
              boxShadow: p.shadow,
            },
          },
        },
        MuiTableRow: {
          styleOverrides: {
            root: { transition: 'background .15s ease', '&:hover': { background: p.rowHover } },
          },
        },
        MuiListItemButton: {
          styleOverrides: {
            root: {
              borderRadius: 12,
              marginInline: 10,
              paddingBlock: 8,
              transition: 'all .18s ease',
              '&.Mui-selected': {
                background: p.selectedBg,
                borderInlineStart: '3px solid',
                borderImageSlice: 1,
                borderImageSource: BRAND.gradientPrimary,
                '&:hover': { background: p.selectedBg },
                '& .MuiListItemIcon-root': { color: dark ? BRAND.mint : BRAND.tealDeep, transform: 'scale(1.06)' },
                '& .MuiListItemText-primary': { fontWeight: 800, color: p.selectedInk },
              },
              '&:hover': { background: p.rowHover, transform: 'translateX(-2px)' },
            },
          },
        },
        MuiPagination: {
          styleOverrides: { ul: { '& .MuiPaginationItem-root': { borderRadius: 10, fontWeight: 800 } } },
        },
        MuiLinearProgress: { styleOverrides: { root: { borderRadius: 8 } } },
        MuiMenu: {
          styleOverrides: {
            paper: {
              borderRadius: 14,
              border: `1px solid ${p.border}`,
              background: dark ? '#151f19' : '#ffffff',
              boxShadow: '0 14px 40px rgba(2,16,12,0.18)',
            },
          },
        },
        MuiDivider: { styleOverrides: { root: { borderColor: p.divider } } },
        MuiSkeleton: { styleOverrides: { root: { borderRadius: 11 } } },
        MuiRating: {
          styleOverrides: {
            iconEmpty: { color: p.divider },
            iconFilled: { color: dark ? BRAND.amberLight : BRAND.amber },
          },
        },
        MuiBadge: { styleOverrides: { badge: { fontWeight: 800, fontSize: '0.65rem' } } },
      },
    },
    faIR,
  )
}

/** تم پیش‌فرض (برای سازگاری importهای قدیمی) */
export const theme = buildTheme('day')
