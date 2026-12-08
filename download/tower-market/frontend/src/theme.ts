import { createTheme } from '@mui/material/styles'
import { faIR } from '@mui/material/locale'

/** سیستم طراحی «بازار برج» v4 — تم Aurora Premium (glassmorphism + گرادیان بنفش→صورتی)
 *  حالت شب (پیش‌فرض عمیق بنفش) و حالت روز (خاکستری-آبی روشن) — RTL/Vazirmatn
 *  توکن‌ها مطابق aurora-theme.css پیوست‌شده */

export type ThemeMode = 'day' | 'night'

/** ثابت‌های برند — گرادیان‌ها و اکسنت‌های مشترک */
export const BRAND = {
  teal: '#7c3aed',        // اکسنت اصلی حالت روز (بنفش)
  tealDark: '#5b21b6',
  tealDeep: '#4c1d95',
  tealLight: '#a78bfa',   // اکسنت اصلی حالت شب (بنفش روشن)
  mint: '#c4b5fd',        // روشن‌ترین بنفش برای متن روی تیره
  amber: '#d97706',
  amberLight: '#f59e0b',  // ستارهٔ امتیاز (در هر دو حالت طلایی)
  gradientPrimary: 'linear-gradient(135deg, #a78bfa 0%, #f472b6 100%)',
  gradientHero: 'linear-gradient(128deg, #1e1b4b 0%, #4c1d95 55%, #6d28d9 100%)',
  gradientAmber: 'linear-gradient(135deg, #fbbf24 0%, #d97706 100%)',
  glow: '0 8px 24px rgba(167,139,250,0.35)',
  glowHover: '0 12px 34px rgba(167,139,250,0.5)',
}

/** متن گرادیانی بنفش→صورتی — روی هر پس‌زمینه‌ای خوانا */
export const gradientText = {
  background: BRAND.gradientPrimary,
  WebkitBackgroundClip: 'text',
  backgroundClip: 'text',
  color: 'transparent',
  WebkitTextFillColor: 'transparent',
} as const

/** پالت دو حالت — مطابق توکن‌های aurora-theme.css */
const PALETTES = {
  day: {
    bg: '#eef2f7',
    bgFallback: 'linear-gradient(180deg, #f8fafc 0%, #eef2f7 100%)',
    paper: '#ffffff',
    paperGlass: 'rgba(255,255,255,0.82)',
    paperGlassSoft: 'rgba(255,255,255,0.60)',
    ink: '#0f172a',
    inkSecondary: '#55627a',
    divider: 'rgba(15,23,42,0.10)',
    border: 'rgba(15,23,42,0.12)',
    starGlow1: 'rgba(124,58,237,0.09)',
    starGlow2: 'rgba(2,132,199,0.08)',
    shadow: '0 2px 10px rgba(15,23,42,0.06), 0 10px 34px rgba(15,23,42,0.08)',
    shadowHover: '0 4px 14px rgba(15,23,42,0.09), 0 18px 44px rgba(124,58,237,0.15)',
    softSurface: 'rgba(15,23,42,0.04)',
    softHover: 'rgba(15,23,42,0.07)',
    selectedBg: 'rgba(124,58,237,0.09)',
    selectedInk: '#5b21b6',
    rowHover: 'rgba(124,58,237,0.045)',
    dotTexture: 'rgba(124,58,237,0.12)',
    focusRing: 'rgba(124,58,237,0.15)',
    scrollThumb: 'rgba(15,23,42,0.25)',
  },
  night: {
    bg: '#050514',
    bgFallback: 'linear-gradient(180deg, #1a1342 0%, #050514 58%)',
    paper: '#141033',
    paperGlass: 'rgba(255,255,255,0.06)',
    paperGlassSoft: 'rgba(255,255,255,0.04)',
    ink: '#f8fafc',
    inkSecondary: '#a9b7cf',
    divider: 'rgba(255,255,255,0.10)',
    border: 'rgba(255,255,255,0.12)',
    starGlow1: 'rgba(167,139,250,0.15)',
    starGlow2: 'rgba(244,114,182,0.10)',
    shadow: '0 2px 10px rgba(0,0,0,0.28), 0 12px 36px rgba(0,0,0,0.30)',
    shadowHover: '0 4px 14px rgba(0,0,0,0.35), 0 18px 50px rgba(167,139,250,0.20)',
    softSurface: 'rgba(255,255,255,0.05)',
    softHover: 'rgba(255,255,255,0.09)',
    selectedBg: 'rgba(167,139,250,0.14)',
    selectedInk: '#c4b5fd',
    rowHover: 'rgba(167,139,250,0.06)',
    dotTexture: 'rgba(167,139,250,0.14)',
    focusRing: 'rgba(167,139,250,0.16)',
    scrollThumb: 'rgba(167,139,250,0.30)',
  },
} as const

export function brand(mode: ThemeMode) {
  const p = PALETTES[mode]
  return {
    ...BRAND,
    mode,
    gradientPrimary: mode === 'day'
      ? 'linear-gradient(135deg, #7c3aed 0%, #db2777 100%)'
      : 'linear-gradient(135deg, #a78bfa 0%, #f472b6 100%)',
    gradientSoft: mode === 'day'
      ? 'linear-gradient(135deg, rgba(124,58,237,0.10) 0%, rgba(219,39,119,0.07) 100%)'
      : 'linear-gradient(135deg, rgba(167,139,250,0.14) 0%, rgba(244,114,182,0.08) 100%)',
    ...p,
  }
}

export type Brand = ReturnType<typeof brand>

export function buildTheme(mode: ThemeMode) {
  const p = PALETTES[mode]
  const dark = mode === 'night'
  const grad = dark
    ? 'linear-gradient(135deg, #a78bfa 0%, #f472b6 100%)'
    : 'linear-gradient(135deg, #7c3aed 0%, #db2777 100%)'
  return createTheme(
    {
      direction: 'rtl',
      palette: {
        mode: dark ? 'dark' : 'light',
        primary: { main: dark ? BRAND.tealLight : BRAND.teal, dark: BRAND.tealDark, light: BRAND.tealLight, contrastText: '#ffffff' },
        secondary: { main: dark ? '#f472b6' : '#db2777' },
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
        h1: { fontWeight: 800, letterSpacing: -0.4 },
        h2: { fontWeight: 800, letterSpacing: -0.3 },
        h3: { fontWeight: 800, letterSpacing: -0.3 },
        h4: { fontWeight: 800, letterSpacing: -0.2 },
        h5: { fontWeight: 800, letterSpacing: -0.1 },
        h6: { fontWeight: 800, letterSpacing: -0.1 },
        subtitle1: { fontWeight: 600, lineHeight: 1.7 },
        subtitle2: { fontWeight: 700 },
        body1: { lineHeight: 1.95, fontSize: '0.93rem' },
        body2: { lineHeight: 1.9, fontSize: '0.85rem', fontWeight: 400 },
        button: { fontWeight: 700, textTransform: 'none', letterSpacing: 0.15 },
        overline: { fontWeight: 700, letterSpacing: 1.2 },
        caption: { fontWeight: 600, fontSize: '0.73rem', lineHeight: 1.8 },
      },
      shape: { borderRadius: 13 },
      components: {
        MuiCssBaseline: {
          styleOverrides: {
            body: {
              background: dark
                ? [
                    'radial-gradient(ellipse 900px 520px at 82% -8%, rgba(167,139,250,0.16) 0%, transparent 60%)',
                    'radial-gradient(ellipse 760px 460px at -8% 28%, rgba(244,114,182,0.10) 0%, transparent 58%)',
                    'radial-gradient(ellipse 700px 480px at 60% 108%, rgba(56,189,248,0.08) 0%, transparent 55%)',
                    p.bgFallback,
                  ].join(', ')
                : [
                    'radial-gradient(ellipse 900px 520px at 85% -10%, rgba(124,58,237,0.07) 0%, transparent 60%)',
                    'radial-gradient(ellipse 720px 440px at -6% 30%, rgba(2,132,199,0.06) 0%, transparent 58%)',
                    p.bgFallback,
                  ].join(', '),
              backgroundAttachment: 'fixed',
              color: p.ink,
              fontSize: '0.9rem',
              '-webkit-font-smoothing': 'antialiased',
              '& ::selection': { background: dark ? 'rgba(167,139,250,0.35)' : 'rgba(124,58,237,0.22)' },
              '& ::-webkit-scrollbar': { width: 9, height: 9 },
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
            '@keyframes auroraFloat': {
              '0%,100%': { transform: 'translate(0, 0)' },
              '50%': { transform: 'translate(40px, -30px)' },
            },
          },
        },
        MuiButton: {
          defaultProps: { disableElevation: true },
          styleOverrides: {
            root: { borderRadius: 13, paddingInline: 19, paddingBlock: 7.5, fontSize: '0.86rem', transition: 'all .25s cubic-bezier(.4,0,.2,1)' },
            containedPrimary: {
              backgroundImage: grad,
              boxShadow: '0 4px 18px rgba(124,58,237,0.35)',
              '&:hover': { backgroundImage: grad, transform: 'translateY(-2px)', boxShadow: '0 8px 28px rgba(124,58,237,0.5)' },
              '&:active': { transform: 'translateY(0) scale(.99)' },
            },
            outlined: { borderWidth: 1, '&:hover': { borderWidth: 1 } },
            sizeLarge: { paddingBlock: 10.5, fontSize: '0.95rem', borderRadius: 13 },
            sizeSmall: { paddingInline: 12, paddingBlock: 3.5, borderRadius: 10 },
          },
        },
        MuiCard: {
          defaultProps: { elevation: 0 },
          styleOverrides: {
            root: {
              borderRadius: 18,
              border: `1px solid ${p.border}`,
              background: p.paperGlass,
              backdropFilter: 'blur(20px) saturate(1.3)',
              WebkitBackdropFilter: 'blur(20px) saturate(1.3)',
              boxShadow: p.shadow,
            },
          },
        },
        MuiPaper: {
          defaultProps: { elevation: 0 },
          styleOverrides: { root: { backgroundImage: 'none' }, rounded: { borderRadius: 14 } },
        },
        MuiAppBar: {
          styleOverrides: {
            root: { backdropFilter: 'blur(20px) saturate(1.4)', WebkitBackdropFilter: 'blur(20px) saturate(1.4)' },
          },
        },
        MuiChip: {
          styleOverrides: {
            root: { fontWeight: 600, borderRadius: 9 },
            sizeSmall: { height: 22 },
            filledPrimary: { backgroundImage: grad, color: '#fff' },
          },
        },
        MuiOutlinedInput: {
          styleOverrides: {
            root: {
              borderRadius: 12,
              backgroundColor: p.softSurface,
              transition: 'all .2s ease',
              '&:hover': { backgroundColor: p.softHover },
              '&.Mui-focused': {
                backgroundColor: dark ? 'rgba(255,255,255,0.08)' : '#ffffff',
                boxShadow: '0 0 0 4px rgba(167,139,250,0.15)',
              },
              '& fieldset': { borderColor: p.divider },
              '&:hover fieldset': { borderColor: dark ? 'rgba(167,139,250,0.5)' : 'rgba(124,58,237,0.45)' },
              '&.Mui-focused fieldset': { borderColor: dark ? BRAND.tealLight : BRAND.teal, borderWidth: 1 },
            },
            input: { fontSize: '0.88rem' },
          },
        },
        MuiInputLabel: { styleOverrides: { root: { fontWeight: 500, fontSize: '0.84rem' } } },
        MuiAlert: {
          defaultProps: { variant: 'outlined' },
          styleOverrides: {
            root: { borderRadius: 12, borderWidth: 1, backdropFilter: 'blur(8px)', alignItems: 'center', fontSize: '0.8rem' },
          },
        },
        MuiDialog: {
          styleOverrides: {
            paper: {
              borderRadius: 20,
              background: dark ? 'rgba(20,16,50,0.92)' : 'rgba(255,255,255,0.95)',
              backdropFilter: 'blur(24px)',
              boxShadow: '0 28px 76px rgba(10,8,30,0.4)',
            },
          },
        },
        MuiTooltip: {
          styleOverrides: { tooltip: { borderRadius: 8, fontWeight: 600, fontSize: '0.7rem' } },
        },
        MuiTableCell: {
          styleOverrides: {
            head: {
              fontWeight: 700,
              fontSize: '0.72rem',
              background: dark ? 'rgba(167,139,250,0.07)' : 'rgba(124,58,237,0.05)',
              color: dark ? BRAND.mint : BRAND.tealDark,
              whiteSpace: 'nowrap',
              borderBottomWidth: 1.5,
              borderBottomColor: p.border,
            },
            root: { borderColor: p.divider, fontSize: '0.8rem', paddingBlock: 9 },
          },
        },
        MuiTableContainer: {
          styleOverrides: {
            root: {
              borderRadius: 14,
              border: `1px solid ${p.border}`,
              background: p.paperGlass,
              backdropFilter: 'blur(12px)',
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
              borderRadius: 11,
              marginInline: 10,
              paddingBlock: 6.5,
              transition: 'all .2s ease',
              '&.Mui-selected': {
                background: `linear-gradient(135deg, ${dark ? 'rgba(167,139,250,0.18)' : 'rgba(124,58,237,0.12)'}, ${dark ? 'rgba(244,114,182,0.12)' : 'rgba(219,39,119,0.09)'})`,
                borderInlineStart: '3px solid',
                borderImageSlice: 1,
                borderImageSource: grad,
                '&:hover': { background: p.selectedBg },
                '& .MuiListItemIcon-root': { color: dark ? BRAND.tealLight : BRAND.teal },
                '& .MuiListItemText-primary': { fontWeight: 700, color: p.selectedInk },
              },
              '&:hover': { background: p.rowHover, transform: 'translateX(-2px)' },
            },
          },
        },
        MuiPagination: {
          styleOverrides: { ul: { '& .MuiPaginationItem-root': { borderRadius: 9, fontWeight: 700 } } },
        },
        MuiLinearProgress: { styleOverrides: { root: { borderRadius: 8 } } },
        MuiMenu: {
          styleOverrides: {
            paper: {
              borderRadius: 13,
              border: `1px solid ${p.border}`,
              background: dark ? 'rgba(24,19,58,0.97)' : '#ffffff',
              boxShadow: '0 14px 44px rgba(10,8,30,0.22)',
            },
          },
        },
        MuiDivider: { styleOverrides: { root: { borderColor: p.divider } } },
        MuiSkeleton: { styleOverrides: { root: { borderRadius: 10 } } },
        MuiRating: {
          styleOverrides: {
            iconEmpty: { color: p.divider },
            iconFilled: { color: dark ? BRAND.amberLight : BRAND.amber },
          },
        },
        MuiBadge: { styleOverrides: { badge: { fontWeight: 700, fontSize: '0.62rem' } } },
        MuiAccordion: {
          styleOverrides: {
            root: {
              borderRadius: 14,
              border: `1px solid ${p.border}`,
              background: p.paperGlass,
              backdropFilter: 'blur(12px)',
              '&:before': { display: 'none' },
              '&.Mui-expanded': { margin: 0 },
            },
          },
        },
      },
    },
    faIR,
  )
}

/** تم پیش‌فرض (برای سازگاری importهای قدیمی) */
export const theme = buildTheme('night')
