import { createTheme } from '@mui/material/styles'
import { faIR } from '@mui/material/locale'

/** سیستم طراحی «بازار برج» v2 — لوکس زمردی: گلس، گرادیان‌های عمیق، گلو، انیمیشن‌های ظریف
 *  هماهنگ با صفحهٔ ورود Aurora؛ راست‌به‌چپ از ابتدا */

export const BRAND = {
  teal: '#0d9488',
  tealDark: '#047857',
  tealDeep: '#065f46',
  tealLight: '#2dd4bf',
  mint: '#5eead4',
  amber: '#d97706',
  amberLight: '#f59e0b',
  ink: '#0b2922',
  gradientPrimary: 'linear-gradient(135deg, #14b8a6 0%, #0d9488 45%, #047857 100%)',
  gradientHero: 'linear-gradient(128deg, #0f766e 0%, #047857 55%, #064e3b 100%)',
  gradientAmber: 'linear-gradient(135deg, #fbbf24 0%, #d97706 100%)',
  gradientSoft: 'linear-gradient(135deg, rgba(45,212,191,0.16) 0%, rgba(251,191,36,0.07) 100%)',
  glow: '0 10px 30px rgba(13,148,136,0.35)',
  glowHover: '0 14px 40px rgba(13,148,136,0.45)',
  cardShadow: '0 6px 26px rgba(6,78,59,0.07)',
  cardShadowHover: '0 18px 44px rgba(6,78,59,0.14)',
}

/** متن گرادیانی — برای اعداد و عناوین شاخص */
export const gradientText = {
  background: BRAND.gradientPrimary,
  WebkitBackgroundClip: 'text',
  backgroundClip: 'text',
  color: 'transparent',
  WebkitTextFillColor: 'transparent',
} as const

export const theme = createTheme(
  {
    direction: 'rtl',
    palette: {
      mode: 'light',
      primary: { main: BRAND.teal, dark: BRAND.tealDark, light: BRAND.tealLight, contrastText: '#ffffff' },
      secondary: { main: BRAND.amber },
      text: { primary: BRAND.ink, secondary: '#54706a' },
      background: { default: '#edf4f1', paper: '#ffffff' },
      error: { main: '#dc2626' },
      success: { main: '#059669' },
      warning: { main: '#d97706' },
      info: { main: '#0284c7' },
      divider: 'rgba(11,41,34,0.08)',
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
    shape: { borderRadius: 16 },
    components: {
      MuiCssBaseline: {
        styleOverrides: {
          body: {
            background: [
              'radial-gradient(1000px 520px at 90% -10%, rgba(45,212,191,0.16) 0%, rgba(45,212,191,0) 62%)',
              'radial-gradient(820px 460px at -8% 32%, rgba(251,191,36,0.09) 0%, rgba(251,191,36,0) 60%)',
              'radial-gradient(700px 500px at 60% 108%, rgba(13,148,136,0.10) 0%, rgba(13,148,136,0) 58%)',
              'linear-gradient(180deg, #eef5f2 0%, #e8f0ec 100%)',
            ].join(', '),
            backgroundAttachment: 'fixed',
            '& ::selection': { background: 'rgba(45,212,191,0.28)' },
            '& ::-webkit-scrollbar': { width: 10, height: 10 },
            '& ::-webkit-scrollbar-thumb': {
              background: 'rgba(13,148,136,0.28)', borderRadius: 8,
              border: '2px solid transparent', backgroundClip: 'content-box',
            },
            '& ::-webkit-scrollbar-thumb:hover': { background: 'rgba(13,148,136,0.45)', backgroundClip: 'content-box' },
            '& ::-webkit-scrollbar-track': { background: 'transparent' },
          },
          '@keyframes fadeUp': {
            from: { opacity: 0, transform: 'translateY(14px)' },
            to: { opacity: 1, transform: 'translateY(0)' },
          },
          '@keyframes popIn': {
            from: { opacity: 0, transform: 'scale(.94)' },
            to: { opacity: 1, transform: 'scale(1)' },
          },
          '@keyframes shimmer': {
            from: { backgroundPosition: '200% 0' },
            to: { backgroundPosition: '-200% 0' },
          },
        },
      },
      MuiButton: {
        defaultProps: { disableElevation: true },
        styleOverrides: {
          root: { borderRadius: 13, paddingInline: 22, paddingBlock: 9, transition: 'all .2s cubic-bezier(.4,0,.2,1)' },
          containedPrimary: {
            backgroundImage: BRAND.gradientPrimary,
            boxShadow: BRAND.glow,
            '&:hover': {
              backgroundImage: BRAND.gradientPrimary,
              transform: 'translateY(-2px)',
              boxShadow: BRAND.glowHover,
            },
            '&:active': { transform: 'translateY(0) scale(.99)' },
          },
          outlined: { borderWidth: 1.5, '&:hover': { borderWidth: 1.5 } },
          outlinedPrimary: {
            '&:hover': { backgroundColor: 'rgba(13,148,136,0.07)', boxShadow: '0 6px 18px rgba(13,148,136,0.18)' },
          },
          sizeLarge: { paddingBlock: 12, fontSize: '1.02rem', borderRadius: 15 },
          sizeSmall: { paddingInline: 14, paddingBlock: 5, borderRadius: 10 },
        },
      },
      MuiCard: {
        defaultProps: { elevation: 0 },
        styleOverrides: {
          root: {
            borderRadius: 22,
            border: '1px solid rgba(255,255,255,0.65)',
            background: 'rgba(255,255,255,0.80)',
            backdropFilter: 'blur(12px)',
            WebkitBackdropFilter: 'blur(12px)',
            boxShadow: BRAND.cardShadow,
          },
        },
      },
      MuiPaper: {
        defaultProps: { elevation: 0 },
        styleOverrides: {
          root: { backgroundImage: 'none' },
          rounded: { borderRadius: 18 },
        },
      },
      MuiAppBar: {
        styleOverrides: {
          root: {
            backdropFilter: 'blur(18px) saturate(1.5)',
            WebkitBackdropFilter: 'blur(18px) saturate(1.5)',
          },
        },
      },
      MuiChip: {
        styleOverrides: {
          root: { fontWeight: 700, borderRadius: 10 },
          sizeSmall: { height: 24 },
          filledPrimary: { backgroundImage: BRAND.gradientPrimary, color: '#fff' },
          outlined: { backgroundColor: 'rgba(255,255,255,0.7)' },
        },
      },
      MuiOutlinedInput: {
        styleOverrides: {
          root: {
            borderRadius: 13,
            backgroundColor: 'rgba(255,255,255,0.62)',
            transition: 'all .18s ease',
            '&:hover': { backgroundColor: 'rgba(255,255,255,0.9)' },
            '&.Mui-focused': { backgroundColor: '#ffffff', boxShadow: '0 0 0 4px rgba(45,212,191,0.13)' },
            '& fieldset': { borderColor: 'rgba(11,41,34,0.14)' },
            '&:hover fieldset': { borderColor: 'rgba(13,148,136,0.5)' },
            '&.Mui-focused fieldset': { borderColor: BRAND.teal, borderWidth: 1.5 },
          },
        },
      },
      MuiInputLabel: { styleOverrides: { root: { fontWeight: 600, fontSize: '0.9rem' } } },
      MuiAlert: {
        defaultProps: { variant: 'outlined' },
        styleOverrides: {
          root: { borderRadius: 16, borderWidth: 1, backdropFilter: 'blur(8px)', alignItems: 'center' },
          outlinedSuccess: { borderColor: 'rgba(5,150,105,0.35)', backgroundColor: 'rgba(236,253,245,0.85)' },
          outlinedError: { borderColor: 'rgba(220,38,38,0.3)', backgroundColor: 'rgba(254,242,242,0.85)' },
          outlinedWarning: { borderColor: 'rgba(217,119,6,0.32)', backgroundColor: 'rgba(255,251,235,0.85)' },
          outlinedInfo: { borderColor: 'rgba(2,132,199,0.3)', backgroundColor: 'rgba(240,249,255,0.85)' },
        },
      },
      MuiDialog: {
        styleOverrides: {
          paper: { borderRadius: 26, background: 'rgba(255,255,255,0.92)', backdropFilter: 'blur(20px)', boxShadow: '0 30px 80px rgba(4,47,38,0.28)' },
        },
      },
      MuiTooltip: {
        styleOverrides: {
          tooltip: { borderRadius: 10, fontWeight: 600, fontSize: '0.72rem', backdropFilter: 'blur(6px)' },
        },
      },
      MuiTableCell: {
        styleOverrides: {
          head: {
            fontWeight: 800, background: 'rgba(13,148,136,0.07)', color: BRAND.tealDeep,
            whiteSpace: 'nowrap', borderBottomWidth: 2, borderBottomColor: 'rgba(13,148,136,0.15)',
          },
          root: { borderColor: 'rgba(11,41,34,0.06)' },
        },
      },
      MuiTableContainer: {
        styleOverrides: {
          root: {
            borderRadius: 18, border: '1px solid rgba(255,255,255,0.65)',
            background: 'rgba(255,255,255,0.75)', backdropFilter: 'blur(10px)',
            boxShadow: BRAND.cardShadow,
          },
        },
      },
      MuiTableRow: {
        styleOverrides: {
          root: { transition: 'background .15s ease', '&:hover': { background: 'rgba(13,148,136,0.045)' } },
        },
      },
      MuiListItemButton: {
        styleOverrides: {
          root: {
            borderRadius: 13,
            marginInline: 10,
            paddingBlock: 8.5,
            transition: 'all .18s ease',
            '&.Mui-selected': {
              background: 'rgba(13,148,136,0.11)',
              borderInlineStart: '3.5px solid',
              borderImageSlice: 1,
              borderImageSource: BRAND.gradientPrimary,
              '&:hover': { background: 'rgba(13,148,136,0.15)' },
              '& .MuiListItemIcon-root': { color: BRAND.tealDark, transform: 'scale(1.08)' },
              '& .MuiListItemText-primary': { fontWeight: 800, color: BRAND.tealDeep },
            },
            '&:hover': { background: 'rgba(13,148,136,0.06)', transform: 'translateX(-2px)' },
          },
        },
      },
      MuiPagination: {
        styleOverrides: {
          ul: { '& .MuiPaginationItem-root': { borderRadius: 12, fontWeight: 800 } },
        },
      },
      MuiLinearProgress: { styleOverrides: { root: { borderRadius: 8 } } },
      MuiMenu: { styleOverrides: { paper: { borderRadius: 16, boxShadow: '0 16px 44px rgba(4,47,38,0.18)', border: '1px solid rgba(255,255,255,0.7)' } } },
      MuiDivider: { styleOverrides: { root: { borderColor: 'rgba(11,41,34,0.07)' } } },
      MuiSkeleton: { styleOverrides: { root: { borderRadius: 12 } } },
      MuiToggleButtonGroup: { styleOverrides: { root: { backgroundColor: 'rgba(255,255,255,0.85)' } } },
      MuiFab: { styleOverrides: { primary: { backgroundImage: BRAND.gradientPrimary, boxShadow: BRAND.glow } } },
      MuiBadge: { styleOverrides: { badge: { fontWeight: 800, fontSize: '0.65rem' } } },
      MuiSwitch: { styleOverrides: { root: { '& .MuiSwitch-switchBase.Mui-checked': { color: BRAND.teal } } } },
    },
  },
  faIR,
)
