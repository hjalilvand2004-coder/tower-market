import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Container from '@mui/material/Container'
import Typography from '@mui/material/Typography'
import { createBrowserRouter, Navigate, useLocation } from 'react-router-dom'
import { useAuth } from './state/auth'
import Layout from './components/Layout'
import { EmptyBox, LoadingBox, PageContainer } from './components/common'

import LoginPage from './pages/auth/LoginPage'
import JoinPage from './pages/auth/JoinPage'

import MarketHome from './pages/buyer/MarketHome'
import OfferDetail from './pages/buyer/OfferDetail'
import SellerPage from './pages/buyer/SellerPage'
import CartPage from './pages/buyer/CartPage'
import OrdersPage from './pages/buyer/OrdersPage'
import OrderDetail from './pages/buyer/OrderDetail'
import NotificationsPage from './pages/buyer/NotificationsPage'
import ProfilePage from './pages/buyer/ProfilePage'

import SellerPanel from './pages/seller/SellerPanel'
import ApplyPage from './pages/seller/ApplyPage'
import SellerOffersPage from './pages/seller/SellerOffersPage'
import OfferFormPage from './pages/seller/OfferFormPage'
import SellerOrdersPage from './pages/seller/SellerOrdersPage'
import SellerSettlementsPage from './pages/seller/SellerSettlementsPage'

import AdminDashboard from './pages/admin/AdminDashboard'
import AdminMembershipsPage from './pages/admin/AdminMembershipsPage'
import AdminApprovalsPage from './pages/admin/AdminApprovalsPage'
import AdminOrdersPage from './pages/admin/AdminOrdersPage'
import AdminDisputesPage from './pages/admin/AdminDisputesPage'
import AdminRulesPage from './pages/admin/AdminRulesPage'
import AdminAuditPage from './pages/admin/AdminAuditPage'

import SuperMarketsPage from './pages/super/SuperMarketsPage'
import SuperIntegrationsPage from './pages/super/SuperIntegrationsPage'

function Guard({ children, role }: { children: React.ReactNode; role?: string }) {
  const { user, loading, activeMarket, rolesForMarket, memberships } = useAuth()
  const location = useLocation()

  if (!user) {
    if (loading) return <LoadingBox />
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  if (loading) return <LoadingBox />

  if (role === 'super') {
    return user.is_super_admin
      ? <>{children}</>
      : <PageContainer><EmptyBox title="دسترسی مخصوص ابرمدیر سامانه است" /></PageContainer>
  }

  if (!activeMarket) {
    return memberships.length === 0
      ? <Navigate to="/join" replace />
      : <Navigate to="/join" replace />
  }

  if (role && !rolesForMarket(activeMarket.market_id).includes(role)) {
    return (
      <PageContainer>
        <EmptyBox title="این بخش برای نقش فعال شما فعال نیست" hint="نقش‌ها پس از تأیید مدیریت برج به شما اضافه می‌شود." />
      </PageContainer>
    )
  }
  return <>{children}</>
}

function HomeRedirect() {
  const { user, loading, memberships, activeMarketId } = useAuth()
  if (!loading && !user) return <Navigate to="/login" replace />
  if (!loading) {
    const active = memberships.some((m) => m.market_id === activeMarketId && m.status === 'active')
    return <Navigate to={active ? '/market' : '/join'} replace />
  }
  return <LoadingBox />
}

function Denied({ message }: { message?: string }) {
  return (
    <PageContainer maxWidth="sm">
      <Box sx={{ textAlign: 'center', py: 6 }}>
        <Typography variant="h6" sx={{ mb: 1 }}>{message ?? 'ابتدا وارد شوید'}</Typography>
        <Button variant="contained" href="/login">ورود</Button>
      </Box>
    </PageContainer>
  )
}

export const router = createBrowserRouter([
  {
    path: '/login',
    element: <LoginPage />,
  },
  {
    element: <Guard><Layout /></Guard>,
    children: [
      { path: '/', element: <HomeRedirect /> },
      { path: '/join', element: <JoinPage /> },
      { path: '/profile', element: <ProfilePage /> },
      { path: '/notifications', element: <NotificationsPage /> },

      // خریدار
      { path: '/market', element: <Guard><MarketHome /></Guard> },
      { path: '/offers/:offerId', element: <Guard><OfferDetail /></Guard> },
      { path: '/sellers/:sellerId', element: <Guard><SellerPage /></Guard> },
      { path: '/cart', element: <Guard><CartPage /></Guard> },
      { path: '/orders', element: <Guard><OrdersPage /></Guard> },
      { path: '/orders/:orderId', element: <Guard><OrderDetail /></Guard> },

      // فروشنده
      { path: '/seller', element: <Guard role="seller"><SellerPanel /></Guard> },
      { path: '/apply', element: <ApplyPage /> },
      { path: '/seller-offers', element: <Guard role="seller"><SellerOffersPage /></Guard> },
      { path: '/seller-offers/new', element: <Guard role="seller"><OfferFormPage /></Guard> },
      { path: '/seller-orders', element: <Guard role="seller"><SellerOrdersPage /></Guard> },
      { path: '/seller-settlements', element: <Guard role="seller"><SellerSettlementsPage /></Guard> },
      { path: '/agent', element: <Guard role="delivery_agent"><SellerOrdersPage agent /></Guard> },

      // مدیر برج
      { path: '/admin', element: <Guard role="market_admin"><AdminDashboard /></Guard> },
      { path: '/admin-memberships', element: <Guard role="market_admin"><AdminMembershipsPage /></Guard> },
      { path: '/admin-approvals', element: <Guard role="market_admin"><AdminApprovalsPage /></Guard> },
      { path: '/admin-orders', element: <Guard role="market_admin"><AdminOrdersPage /></Guard> },
      { path: '/admin-disputes', element: <Guard role="market_admin"><AdminDisputesPage /></Guard> },
      { path: '/admin-rules', element: <Guard role="market_admin"><AdminRulesPage /></Guard> },
      { path: '/admin-audit', element: <Guard role="market_admin"><AdminAuditPage /></Guard> },

      // ابرمدیر
      { path: '/super', element: <Guard role="super"><SuperMarketsPage /></Guard> },
      { path: '/super-integrations', element: <Guard role="super"><SuperIntegrationsPage /></Guard> },
    ],
  },
  {
    path: '*',
    element: <Denied message="صفحه پیدا نشد" />,
  },
])
