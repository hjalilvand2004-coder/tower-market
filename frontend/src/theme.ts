import { createTheme } from '@mui/material/styles'
import { faIR } from '@mui/material/locale'

/** سیستم طراحی «بازار برج» — مدرن، نرم و برندمحور (راست‌به‌چپ از ابتدا)
 *  زبان بصری هماهنگ با صفحهٔ ورود Aurora: teal/کهرامایی روی سطوح روشن نرم */

export const BRAND = {
  teal: '#0f766e',
  tealDark: '#115e59',
  tealLight: '#14b8a6',
  mint: '#5eead4',
  amber: '#d97706',
  ink: '#0f2e28',
  gradientPrimary: 'linear-gradient(135deg, #0d9488 0%, #0f766e 60%, #115e59 100%)',
  gradientSoft: 'linear-gradient(135deg, rgba(20,184,166,0.12) 0%, rgba(217,119,6,0.06) 100%)',
}

export const theme = createTheme(
  {
    direction: 'rtl',
    palette: {
      mode: 'light',
      primary: { main: BRAND.teal, dark: BRAND.tealDark, light: BRAND.tealLight, contrastText: '#ffffff' },
      secondary: { main: BRAND.amber },
      text: { primary: BRAND.ink, secondary: '#5b726b' },
      background: { default: '#eef4f2', paper: '#ffffff' },
      error: { main: '#dc2626' },
      success: { main: '#059669' },
      warning: { main: '#d97706' },
      info: { main: '#0284c7' },
      divider: 'rgba(15,46,40,0.09)',
    },
    typography: {
      fontFamily: '"Vazirmatn", "Segoe UI", Tahoma, sans-serif',
      h4: { fontWeight: 800, letterSpacing: -0.5 },
      h5: { fontWeight: 800 },
      h6: { fontWeight: 800, letterSpacing: -0.2 },
      subtitle1: { fontWeight: 700 },
      subtitle2: { fontWeight: 700 },
      body2: { lineHeight: 1.85 },
      button: { fontWeight: 700, textTransform: 'none' },
      overline: { fontWeight: 800, letterSpacing: 1.5 },
    },
    shape: { borderRadius: 14 },
    components: {
      MuiCssBaseline: {
        styleOverrides: {
          body: {
            background: [
              'radial-gradient(900px 480px at 88% -8%, rgba(20,184,166,0.14) 0%, rgba(20,184,166,0) 60%)',
              'radial-gradient(760px 420px at -10% 30%, rgba(217,119,6,0.07) 0%, rgba(217,119,6,0) 60%)',
              'linear-gradient(180deg, #eef4f2 0%, #e9f1ee 100%)',
            ].join(', '),
            backgroundAttachment: 'fixed',
            '& ::selection': { background: 'rgba(20,184,166,0.25)' },
          },
        },
      },
      MuiButton: {
        defaultProps: { disableElevation: true },
        styleOverrides: {
          root: { borderRadius: 12, paddingInline: 20, paddingBlock: 8, transition: 'all .18s ease' },
          containedPrimary: {
            backgroundImage: BRAND.gradientPrimary,
            boxShadow: '0 6px 18px rgba(15,118,110,0.28)',
            '&:hover': {
              backgroundImage: BRAND.gradientPrimary,
              transform: 'translateY(-1px)',
              boxShadow: '0 10px 26px rgba(15,118,110,0.36)',
            },
            '&:active': { transform: 'translateY(0)' },
          },
          outlined: { borderWidth: 1.5, '&:hover': { borderWidth: 1.5 } },
          sizeLarge: { paddingBlock: 11, fontSize: '1rem' },
        },
      },
      MuiCard: {
        defaultProps: { elevation: 0 },
        styleOverrides: {
          root: {
            borderRadius: 18,
            border: '1px solid rgba(15,46,40,0.08)',
            boxShadow: '0 3px 18px rgba(13,60,50,0.05)',
            backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.9) 0%, #ffffff 40px)',
          },
        },
      },
      MuiPaper: {
        defaultProps: { elevation: 0 },
        styleOverrides: { root: { backgroundImage: 'none' } },
      },
      MuiAppBar: {
        styleOverrides: {
          root: { backdropFilter: 'blur(14px) saturate(1.4)', WebkitBackdropFilter: 'blur(14px) saturate(1.4)' },
        },
      },
      MuiChip: {
        styleOverrides: {
          root: { fontWeight: 700, borderRadius: 9 },
          sizeSmall: { height: 24 },
        },
      },
      MuiOutlinedInput: {
        styleOverrides: {
          root: {
            borderRadius: 12,
            backgroundColor: 'rgba(15,118,110,0.035)',
            transition: 'background .18s ease',
            '&:hover': { backgroundColor: 'rgba(15,118,110,0.06)' },
            '&.Mui-focused': { backgroundColor: '#ffffff' },
            '& fieldset': { borderColor: 'rgba(15,46,40,0.16)' },
            '&:hover fieldset': { borderColor: 'rgba(15,118,110,0.45)' },
            '&.Mui-focused fieldset': { borderColor: BRAND.teal, borderWidth: 1.5 },
          },
        },
      },
      MuiInputLabel: { styleOverrides: { root: { fontWeight: 600 } } },
      MuiAlert: { styleOverrides: { root: { borderRadius: 14, borderWidth: 1 } }, defaultProps: { variant: 'outlined' } },
      MuiDialog: { styleOverrides: { paper: { borderRadius: 22 } } },
      MuiTooltip: { styleOverrides: { tooltip: { borderRadius: 10, fontWeight: 600, fontSize: '0.72rem' } } },
      MuiTableCell: {
        styleOverrides: {
          head: { fontWeight: 800, background: 'rgba(15,118,110,0.05)', color: BRAND.tealDark, whiteSpace: 'nowrap' },
          root: { borderColor: 'rgba(15,46,40,0.07)' },
        },
      },
      MuiTableContainer: { styleOverrides: { root: { borderRadius: 16, border: '1px solid rgba(15,46,40,0.08)' } } },
      MuiListItemButton: {
        styleOverrides: {
          root: {
            borderRadius: 12,
            marginInline: 8,
            paddingBlock: 8,
            '&.Mui-selected': {
              background: 'rgba(15,118,110,0.10)',
              borderInlineStart: `3px solid ${BRAND.teal}`,
              '&:hover': { background: 'rgba(15,118,110,0.14)' },
              '& .MuiListItemIcon-root': { color: BRAND.teal },
            },
          },
        },
      },
      MuiPagination: { styleOverrides: { ul: { '& .MuiPaginationItem-root': { borderRadius: 10, fontWeight: 700 } } } },
      MuiLinearProgress: { styleOverrides: { root: { borderRadius: 8 } } },
      MuiToggleButtonGroup: { styleOverrides: { root: { backgroundColor: '#fff' } } },
    },
  },
  faIR,
)
