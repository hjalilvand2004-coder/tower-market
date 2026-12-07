import { createTheme } from '@mui/material/styles'
import { faIR } from '@mui/material/locale'

/** سیستم طراحی یکپارچه — فارسی و راست‌به‌چپ از ابتدا */
export const theme = createTheme(
  {
    direction: 'rtl',
    palette: {
      mode: 'light',
      primary: { main: '#0e7c66' },      // سبز برجی
      secondary: { main: '#b4632c' },    // مسی
      background: { default: '#f6f7f5', paper: '#ffffff' },
      error: { main: '#c62828' },
    },
    typography: {
      fontFamily: '"Vazirmatn", "Segoe UI", Tahoma, sans-serif',
      h6: { fontWeight: 700 },
      button: { fontWeight: 600 },
    },
    shape: { borderRadius: 10 },
    components: {
      MuiButton: { defaultProps: { disableElevation: true } },
      MuiChip: { styleOverrides: { root: { fontWeight: 600 } } },
      MuiCard: { defaultProps: { elevation: 1 } },
      MuiPaper: { defaultProps: { elevation: 0 } },
    },
  },
  faIR,
)
