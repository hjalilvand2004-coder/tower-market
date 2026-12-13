import { createTheme } from '@mui/material/styles'
import { faIR } from '@mui/material/locale'

/** سیستم طراحی «بازار برج» v6 — Cosmic Magenta (v1.16.1) بر پایهٔ طرح مرجع darsyar360
 *  - زمینهٔ کیهانی سرمه‌ای عمیق با ستاره‌ها و هالهٔ سبز-فیروزه‌ای/صورتی
 *  - اکسنت اصلی: صورتی-سرخابی با گرادیان بنفش (دکمهٔ CTA مرجع)
 *  - اکسنت دوم: فیروزه‌ای/سبز نعنایی
 *  - شیشه‌ای‌سازی، سایه‌های رنگی نرم و شعاع‌های دوستانه حفظ شده
 */

export type ThemeMode = 'day' | 'night'

/** ثابت‌های برند — همهٔ کلیدهای قبلی حفظ شده (سازگاری کامل صفحات موجود) */
export const BRAND = {
  teal: '#db2777',        // اکسنت اصلی حالت روز (سرخابی زندهٔ مرجع)
  tealDark: '#9d174d',
  tealDeep: '#831843',
  tealLight: '#f472b6',   // اکسنت اصلی حالت شب
  mint: '#fbcfe8',        // روشن‌ترین صورتی برای متن روی تیره
  amber: '#d97706',
  amberLight: '#fbbf24',
  gradientPrimary: 'linear-gradient(135deg, #ec4899 0%, #a855f7 100%)',
  gradientHero: 'linear-gradient(135deg, #831843 0%, #a21caf 50%, #6d28d9 100%)',
  gradientAmber: 'linear-gradient(135deg, #fcd34d 0%, #f59e0b 100%)',
  glow: '0 6px 22px rgba(236,72,153,0.30)',
  glowHover: '0 10px 30px rgba(168,85,247,0.42)',
}

/** متن گرادیانی سه‌رنگ رویایی */
export const gradientText = {
  background: BRAND.gradientPrimary,
  WebkitBackgroundClip: 'text',
  backgroundClip: 'text',
  color: 'transparent',
  WebkitTextFillColor: 'transparent',
} as const

const PALETTES = {
  day: {
    bg: '#f7f4fb',
    bgFallback: 'linear-gradient(180deg, #fefbff 0%, #f5f2fb 100%)',
    paper: '#ffffff',
    paperGlass: 'rgba(255,255,255,0.74)',
    paperGlassSoft: 'rgba(255,255,255,0.55)',
    ink: '#2b1a30',
    inkSecondary: '#7a6580',
    divider: 'rgba(157,23,77,0.10)',
    border: 'rgba(157,23,77,0.13)',
    starGlow1: 'rgba(236,72,153,0.08)',
    starGlow2: 'rgba(168,85,247,0.07)',
    shadow: '0 1px 3px rgba(157,23,77,0.05), 0 12px 36px rgba(236,72,153,0.09)',
    shadowHover: '0 2px 6px rgba(157,23,77,0.07), 0 20px 48px rgba(236,72,153,0.17)',
    softSurface: 'rgba(236,72,153,0.05)',
    softHover: 'rgba(236,72,153,0.09)',
    selectedBg: 'rgba(236,72,153,0.10)',
    selectedInk: '#9d174d',
    rowHover: 'rgba(236,72,153,0.045)',
    dotTexture: 'rgba(236,72,153,0.10)',
    focusRing: 'rgba(236,72,153,0.20)',
    scrollThumb: 'rgba(157,23,77,0.25)',
  },
  night: {
    bg: '#0b1026',
    bgFallback: 'linear-gradient(180deg, #0e1333 0%, #0b1026 55%, #090d1f 100%)',
    paper: '#131a38',
    paperGlass: 'rgba(255,255,255,0.055)',
    paperGlassSoft: 'rgba(255,255,255,0.035)',
    ink: '#f6f3ff',
    inkSecondary: '#b0a6d4',
    divider: 'rgba(224,215,255,0.09)',
    border: 'rgba(224,215,255,0.11)',
    starGlow1: 'rgba(244,114,182,0.14)',
    starGlow2: 'rgba(45,212,191,0.10)',
    shadow: '0 2px 8px rgba(3,6,20,0.30), 0 14px 40px rgba(3,6,20,0.32)',
    shadowHover: '0 3px 10px rgba(3,6,20,0.36), 0 22px 54px rgba(236,72,153,0.16)',
    softSurface: 'rgba(255,255,255,0.045)',
    softHover: 'rgba(255,255,255,0.085)',
    selectedBg: 'rgba(244,114,182,0.14)',
    selectedInk: '#fbcfe8',
    rowHover: 'rgba(244,114,182,0.055)',
    dotTexture: 'rgba(244,114,182,0.12)',
    focusRing: 'rgba(244,114,182,0.18)',
    scrollThumb: 'rgba(244,114,182,0.28)',
  },
} as const

export function brand(mode: ThemeMode) {
  const p = PALETTES[mode]
  return {
    ...BRAND,
    mode,
    gradientPrimary: mode === 'day'
      ? 'linear-gradient(135deg, #db2777 0%, #9333ea 100%)'
      : BRAND.gradientPrimary,
    gradientSoft: mode === 'day'
      ? 'linear-gradient(120deg, rgba(236,72,153,0.09) 0%, rgba(168,85,247,0.06) 55%, rgba(45,212,191,0.07) 100%)'
      : 'linear-gradient(120deg, rgba(244,114,182,0.13) 0%, rgba(168,85,247,0.09) 55%, rgba(45,212,191,0.08) 100%)',
    ...p,
  }
}

export type Brand = ReturnType<typeof brand>

export function buildTheme(mode: ThemeMode) {
  const p = PALETTES[mode]
  const dark = mode === 'night'
  const grad = dark
    ? 'linear-gradient(135deg, #ec4899 0%, #a855f7 100%)'
    : 'linear-gradient(135deg, #db2777 0%, #9333ea 100%)'
  return createTheme(
    {
      direction: 'rtl',
      palette: {
        mode: dark ? 'dark' : 'light',
        primary: { main: dark ? BRAND.tealLight : BRAND.teal, dark: BRAND.tealDark, light: BRAND.tealLight, contrastText: '#ffffff' },
        secondary: { main: dark ? '#2dd4bf' : '#0d9488' },
        text: { primary: p.ink, secondary: p.inkSecondary },
        background: { default: p.bg, paper: p.paper },
        error: { main: dark ? '#f87171' : '#dc2626' },
        success: { main: dark ? '#34d399' : '#059669' },
        warning: { main: dark ? '#fbbf24' : '#d97706' },
        info: { main: dark ? '#7dd3fc' : '#0284c7' },
        divider: p.divider,
      },
      typography: {
        fontFamily: '"Vazirmatn", "Segoe UI", Tahoma, sans-serif',
        // ظرافت: هدها سبک‌تر و هماهنگ؛ تیترهای بزرگ با clamp در موبایل کوچک می‌شوند
        h1: { fontWeight: 700, fontSize: 'clamp(1.55rem, 3.4vw, 2.1rem)', letterSpacing: -0.2, lineHeight: 1.5 },
        h2: { fontWeight: 700, fontSize: 'clamp(1.3rem, 2.7vw, 1.62rem)', letterSpacing: -0.2, lineHeight: 1.55 },
        h3: { fontWeight: 700, fontSize: '1.12rem', lineHeight: 1.6 },
        h4: { fontWeight: 650, fontSize: '1rem', lineHeight: 1.6 },
        h5: { fontWeight: 650, fontSize: '0.93rem', lineHeight: 1.65 },
        h6: { fontWeight: 700, fontSize: '0.86rem', lineHeight: 1.7 },
        subtitle1: { fontWeight: 600, fontSize: '0.89rem', lineHeight: 1.8 },
        subtitle2: { fontWeight: 650, fontSize: '0.81rem' },
        body1: { lineHeight: 1.95, fontSize: '0.87rem' },
        body2: { lineHeight: 1.9, fontSize: '0.80rem', fontWeight: 400 },
        button: { fontWeight: 650, textTransform: 'none', letterSpacing: 0.1 },
        overline: { fontWeight: 650, letterSpacing: 1.4, fontSize: '0.67rem' },
        caption: { fontWeight: 500, fontSize: '0.70rem', lineHeight: 1.8 },
      },
      shape: { borderRadius: 14 },
      components: {
        MuiCssBaseline: {
          styleOverrides: {
            body: {
              background: dark
                ? [
                    // هاله‌های کیهانی مرجع — صورتی بالا-راست، سبز-فیروزه‌ای پایین-چپ، بنفش مرکز
                    'radial-gradient(ellipse 1100px 600px at 85% -12%, rgba(236,72,153,0.15) 0%, transparent 62%)',
                    'radial-gradient(ellipse 820px 520px at -10% 78%, rgba(20,184,166,0.12) 0%, transparent 60%)',
                    'radial-gradient(ellipse 760px 500px at 55% 110%, rgba(168,85,247,0.10) 0%, transparent 58%)',
                    p.bgFallback,
                  ].join(', ')
                : [
                    'radial-gradient(ellipse 1000px 560px at 88% -10%, rgba(236,72,153,0.09) 0%, transparent 62%)',
                    'radial-gradient(ellipse 780px 480px at -8% 28%, rgba(20,184,166,0.06) 0%, transparent 58%)',
                    'radial-gradient(ellipse 720px 460px at 50% 112%, rgba(168,85,247,0.05) 0%, transparent 56%)',
                    p.bgFallback,
                  ].join(', '),
              backgroundAttachment: 'fixed',
              color: p.ink,
              fontSize: '0.86rem',
              '-webkit-font-smoothing': 'antialiased',
              textRendering: 'optimizeLegibility',
              '& ::selection': { background: dark ? 'rgba(244,114,182,0.30)' : 'rgba(236,72,153,0.20)' },
              '& ::-webkit-scrollbar': { width: 8, height: 8 },
              '& ::-webkit-scrollbar-thumb': {
                background: p.scrollThumb, borderRadius: 8,
                border: '2px solid transparent', backgroundClip: 'content-box',
              },
              '& ::-webkit-scrollbar-track': { background: 'transparent' },
            },
            '@keyframes fadeUp': {
              from: { opacity: 0, transform: 'translateY(10px)' },
              to: { opacity: 1, transform: 'translateY(0)' },
            },
            '@keyframes popIn': {
              from: { opacity: 0, transform: 'scale(.96)' },
              to: { opacity: 1, transform: 'scale(1)' },
            },
            '@keyframes auroraDrift': {
              '0%,100%': { transform: 'translate(0, 0) scale(1)' },
              '33%': { transform: 'translate(34px, -22px) scale(1.06)' },
              '66%': { transform: 'translate(-26px, 18px) scale(0.97)' },
            },
            '@keyframes shimmer': {
              '0%': { backgroundPosition: '200% 0' },
              '100%': { backgroundPosition: '-200% 0' },
            },
            '@keyframes glowPulse': {
              '0%,100%': { opacity: 0.55 },
              '50%': { opacity: 1 },
            },
          },
        },
        MuiButton: {
          defaultProps: { disableElevation: true },
          styleOverrides: {
            root: {
              borderRadius: 12, paddingInline: 17, paddingBlock: 6.5, fontSize: '0.82rem',
              transition: 'all .22s cubic-bezier(.4,0,.2,1)',
            },
            containedPrimary: {
              backgroundImage: grad,
              boxShadow: '0 3px 14px rgba(139,92,246,0.30)',
              '&:hover': { backgroundImage: grad, transform: 'translateY(-1.5px)', boxShadow: '0 7px 22px rgba(236,72,153,0.42)' },
              '&:active': { transform: 'translateY(0) scale(.99)' },
            },
            outlined: {
              borderWidth: 1,
              '&:hover': { borderWidth: 1, transform: 'translateY(-1px)' },
            },
            sizeLarge: { paddingBlock: 9, fontSize: '0.9rem', borderRadius: 13 },
            sizeSmall: { paddingInline: 11, paddingBlock: 3, borderRadius: 10, fontSize: '0.76rem' },
          },
        },
        MuiCard: {
          defaultProps: { elevation: 0 },
          styleOverrides: {
            root: {
              borderRadius: 18,
              border: `1px solid ${p.border}`,
              background: p.paperGlass,
              backdropFilter: 'blur(22px) saturate(1.25)',
              WebkitBackdropFilter: 'blur(22px) saturate(1.25)',
              boxShadow: p.shadow,
              transition: 'box-shadow .25s ease, transform .25s ease, border-color .25s ease',
            },
          },
        },
        MuiPaper: {
          defaultProps: { elevation: 0 },
          styleOverrides: { root: { backgroundImage: 'none' }, rounded: { borderRadius: 15 } },
        },
        MuiAppBar: {
          styleOverrides: {
            root: { backdropFilter: 'blur(22px) saturate(1.35)', WebkitBackdropFilter: 'blur(22px) saturate(1.35)' },
          },
        },
        MuiChip: {
          styleOverrides: {
            root: { fontWeight: 600, borderRadius: 999, fontSize: '0.72rem' },
            sizeSmall: { height: 21 },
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
                backgroundColor: dark ? 'rgba(255,255,255,0.07)' : '#ffffff',
                boxShadow: `0 0 0 3.5px ${p.focusRing}`,
              },
              '& fieldset': { borderColor: p.divider },
              '&:hover fieldset': { borderColor: dark ? 'rgba(244,114,182,0.45)' : 'rgba(236,72,153,0.40)' },
              '&.Mui-focused fieldset': { borderColor: dark ? BRAND.tealLight : BRAND.teal, borderWidth: 1 },
            },
            input: { fontSize: '0.85rem' },
          },
        },
        MuiInputLabel: { styleOverrides: { root: { fontWeight: 500, fontSize: '0.80rem' } } },
        MuiAlert: {
          defaultProps: { variant: 'outlined' },
          styleOverrides: {
            root: { borderRadius: 13, borderWidth: 1, backdropFilter: 'blur(10px)', alignItems: 'center', fontSize: '0.78rem' },
          },
        },
        MuiDialog: {
          styleOverrides: {
            paper: {
              borderRadius: 22,
              background: dark ? 'rgba(24,17,54,0.94)' : 'rgba(255,255,255,0.96)',
              backdropFilter: 'blur(26px)',
              boxShadow: '0 30px 80px rgba(30,10,60,0.35)',
              animation: 'popIn .22s cubic-bezier(.4,0,.2,1)',
            },
          },
        },
        MuiTooltip: {
          styleOverrides: { tooltip: { borderRadius: 9, fontWeight: 600, fontSize: '0.68rem' } },
        },
        MuiTableCell: {
          styleOverrides: {
            head: {
              fontWeight: 650,
              fontSize: '0.70rem',
              background: dark ? 'rgba(244,114,182,0.06)' : 'rgba(236,72,153,0.045)',
              color: dark ? BRAND.mint : BRAND.tealDark,
              whiteSpace: 'nowrap',
              borderBottomWidth: 1.5,
              borderBottomColor: p.border,
            },
            root: { borderColor: p.divider, fontSize: '0.78rem', paddingBlock: 8 },
          },
        },
        MuiTableContainer: {
          styleOverrides: {
            root: {
              borderRadius: 15,
              border: `1px solid ${p.border}`,
              background: p.paperGlass,
              backdropFilter: 'blur(14px)',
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
              paddingBlock: 6,
              transition: 'all .18s ease',
              '&.Mui-selected': {
                background: `linear-gradient(120deg, ${dark ? 'rgba(244,114,182,0.16)' : 'rgba(236,72,153,0.11)'}, ${dark ? 'rgba(168,85,247,0.10)' : 'rgba(147,51,234,0.08)'})`,
                borderInlineStart: '3px solid',
                borderImageSlice: 1,
                borderImageSource: grad,
                '&:hover': { background: p.selectedBg },
                '& .MuiListItemIcon-root': { color: dark ? BRAND.tealLight : BRAND.teal },
                '& .MuiListItemText-primary': { fontWeight: 650, color: p.selectedInk },
              },
              '&:hover': { background: p.rowHover, transform: 'translateX(-2px)' },
            },
          },
        },
        MuiPagination: {
          styleOverrides: { ul: { '& .MuiPaginationItem-root': { borderRadius: 10, fontWeight: 650 } } },
        },
        MuiLinearProgress: { styleOverrides: { root: { borderRadius: 8 } } },
        MuiMenu: {
          styleOverrides: {
            paper: {
              borderRadius: 14,
              border: `1px solid ${p.border}`,
              background: dark ? 'rgba(26,19,60,0.97)' : '#ffffff',
              boxShadow: '0 16px 48px rgba(30,10,60,0.22)',
              animation: 'popIn .18s cubic-bezier(.4,0,.2,1)',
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
        MuiBadge: { styleOverrides: { badge: { fontWeight: 700, fontSize: '0.60rem' } } },
        MuiAccordion: {
          styleOverrides: {
            root: {
              borderRadius: 15,
              border: `1px solid ${p.border}`,
              background: p.paperGlass,
              backdropFilter: 'blur(14px)',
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
