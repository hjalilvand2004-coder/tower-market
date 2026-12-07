import { CacheProvider } from '@emotion/react'
import createCache from '@emotion/cache'
import rtlPlugin from 'stylis-plugin-rtl'
import ReactDOM from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider } from 'react-router-dom'
import { ThemeModeProvider } from './state/themeMode'
import { AuthProvider } from './state/auth'
import { router } from './App'
import AssistantWidget from './components/AssistantWidget'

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
        <AuthProvider>
          <RouterProvider router={router} />
          <AssistantWidget />
        </AuthProvider>
      </QueryClientProvider>
    </ThemeModeProvider>
  </CacheProvider>,
)
