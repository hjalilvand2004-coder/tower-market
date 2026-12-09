import { CacheProvider } from '@emotion/react'
import createCache from '@emotion/cache'
import rtlPlugin from 'stylis-plugin-rtl'
import ReactDOM from 'react-dom/client'
import { Component, type ReactNode } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider } from 'react-router-dom'
import { ThemeModeProvider } from './state/themeMode'
import { AuthProvider } from './state/auth'
import { router } from './App'
import AssistantWidget from './components/AssistantWidget'

/** خطای غیرمنتظرهٔ رندر را با پیام دوستانه می‌گیرد — به‌جای صفحهٔ سفید؛ «تلاش دوباره» رفرش کامل می‌کند (v1.12) */
class ErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null as Error | null }
  static getDerivedStateFromError(error: Error) { return { error } }
  render() {
    if (this.state.error) {
      return (
        <div dir="rtl" style={{
          minHeight: '100dvh', display: 'grid', placeItems: 'center', padding: 24, textAlign: 'center',
          fontFamily: 'Vazirmatn, sans-serif', background: 'radial-gradient(900px 600px at 70% -10%, #1a1342 0%, #0f0c29 55%, #050514 100%)',
          color: '#fff',
        }}>
          <div>
            <div style={{ fontSize: 40, marginBottom: 8 }}>🌤️</div>
            <h2 style={{ fontWeight: 800, margin: '0 0 8px' }}>یک لحظه! چیزی خراب شد</h2>
            <p style={{ opacity: 0.85, margin: '0 0 18px' }}>
              بارگذاری صفحه با مشکل مواجه شد — احتمالاً نسخهٔ سامانه به‌تازگی به‌روز شده است.
            </p>
            <button onClick={() => window.location.reload()} style={{
              background: 'linear-gradient(135deg, #8b5cf6 0%, #d946ef 55%, #f472b6 100%)',
              color: '#fff', border: 'none', borderRadius: 14, padding: '12px 28px',
              fontSize: 15, fontWeight: 800, cursor: 'pointer',
            }}>
              تلاش دوباره
            </button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}

// کش RTL برای MUI/emotion
const rtlCache = createCache({
  key: 'muirtl',
  stylisPlugins: [rtlPlugin],
})

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false, staleTime: 15_000 },
  },
})

ReactDOM.createRoot(document.getElementById('root')!).render(
  <CacheProvider value={rtlCache}>
    <ThemeModeProvider>
      <QueryClientProvider client={queryClient}>
        <ErrorBoundary>
          <AuthProvider>
            <RouterProvider router={router} />
            <AssistantWidget />
          </AuthProvider>
        </ErrorBoundary>
      </QueryClientProvider>
    </ThemeModeProvider>
  </CacheProvider>,
)
