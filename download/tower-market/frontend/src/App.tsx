import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Container from '@mui/material/Container'
import Typography from '@mui/material/Typography'
import { useEffect } from 'react'
import { createBrowserRouter, Navigate, useLocation } from 'react-router-dom'
import { useAuth } from './state/auth'
import Layout from './components/Layout'
import { EmptyBox, LoadingBox, PageContainer } from './components/common'

import LoginPage from './pages/auth/LoginPage'
import JoinPage from './pages/auth/JoinPage'

import MarketHome from './pages/buyer/MarketHome'
import WelcomeDashboard from './pages/buyer/WelcomeDashboard'
import OfferDetail from './pages/buyer/OfferDetail'
import SellerPage from './pages/buyer/SellerPage'
import CartPage from './pages/buyer/CartPage'
import OrdersPage from './pages/buyer/OrdersPage'
import OrderDetail from './pages/buyer/OrderDetail'
import NotificationsPage from './pages/buyer/NotificationsPage'
import ProfilePage from './pages/buyer/ProfilePage'
import WalletPage from './pages/buyer/WalletPage'
import MyChargesPage from './pages/finance/MyChargesPage'
import ChargesAdminPage from './pages/finance/ChargesAdminPage'
import FinancePage from './pages/finance/FinancePage'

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
import AdminFeaturesPage from './pages/admin/AdminFeaturesPage'
import OfferReviewPage from './pages/governance/OfferReviewPage'
import AdminAuditPage from './pages/admin/AdminAuditPage'

import SuperMarketsPage from './pages/super/SuperMarketsPage'
import SuperUsersPage from './pages/super/SuperUsersPage'
import SuperAuthLogsPage from './pages/super/SuperAuthLogsPage'
import SuperIntegrationsPage from './pages/super/SuperIntegrationsPage'

/** انتخاب خودکار اولین عضویت فعال — برای نخستین ورود پس از لاگین */
function AutoSelect({ children }: { children: React.ReactNode }) {
  const { memberships, activeMarketId, selectMarket } = useAuth()
  const first = memberships.find((m) => m.status === 'active')
  useEffect(() => {
    if (first && !activeMarketId) selectMarket(first.market_id)
  }, [first, activeMarketId, selectMarket])
  return <>{children}</>
}

function Guard({ children, role, anyRole, requireMarket = false }: {
  children: React.ReactNode; role?: string; anyRole?: string[]; requireMarket?: boolean
}) {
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

  if (requireMarket) {
    // عضو فعال ندارد → صفحهٔ عضویت
    if (!memberships.some((m) => m.status === 'active')) {
      return <Navigate to="/join" replace />
    }
    // عضو فعال دارد ولی هنوز برجی انتخاب نشده → انتخاب خودکار اولین برج و ادامه
    if (!activeMarket) {
      return <AutoSelect><LoadingBox /></AutoSelect>
    }
    const userRoles = rolesForMarket(activeMarket.market_id)
    const roleDenied = role && !userRoles.includes(role)
    const anyRoleDenied = anyRole && !anyRole.some((r) => userRoles.includes(r))
    if (roleDenied || anyRoleDenied) {
      return (
        <PageContainer>
          <EmptyBox title="این بخش برای نقش فعال شما فعال نیست" hint="نقش‌ها پس از تأیید مدیریت برج به شما اضافه می‌شود." />
        </PageContainer>
      )
    }
  }
  return <>{children}</>
}

/** ورودی ریشه: کاربر واردشده → داشبورد خوش‌آمد (v1.14)؛ مهمان → صفحهٔ معرفی جامع (لندینگ) */
function PublicEntry() {
  const { user, loading } = useAuth()
  if (loading) return <LoadingBox />
  if (user) return <Navigate to="/dashboard" replace />
  return <IntroPage />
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

import IntroPage from './pages/public/IntroPage'
import CheckoutPage from './pages/buyer/CheckoutPage'
import CharterPage from './pages/governance/CharterPage'
import DisputeCenter from './pages/governance/DisputeCenter'
import WelfarePage from './pages/governance/WelfarePage'
import AdminGovernancePage from './pages/admin/AdminGovernancePage'

import MyReputationPage from './pages/growth/MyReputationPage'
import ProgressionPage from './pages/growth/ProgressionPage'
import SurveysPage from './pages/growth/SurveysPage'
import AdminGrowthPage from './pages/admin/AdminGrowthPage'
import SellerNodesPage from './pages/seller/SellerNodesPage'
import NodeOpsPage from './pages/buyer/NodeOpsPage'
import AdminNodesPage from './pages/admin/AdminNodesPage'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <PublicEntry />,
  },
  {
    path: '/login',
    element: <LoginPage />,
  },
  {
    path: '/intro',
    element: <IntroPage />,
  },
  {
    element: <Guard><Layout /></Guard>,
    children: [
      { path: '/join', element: <JoinPage /> },
      { path: '/profile', element: <ProfilePage /> },
      { path: '/notifications', element: <NotificationsPage /> },

      // خریدار — همهٔ این‌ها در بافت «برج فعال» معنا دارند
      // داشبورد خوش‌آمد — صفحهٔ اول پس از ورود برای همهٔ نقش‌ها (v1.14)
      { path: '/dashboard', element: <Guard requireMarket><WelcomeDashboard /></Guard> },
      { path: '/market', element: <Guard requireMarket><MarketHome /></Guard> },
      { path: '/offers/:offerId', element: <Guard requireMarket><OfferDetail /></Guard> },
      { path: '/sellers/:sellerId', element: <Guard requireMarket><SellerPage /></Guard> },
      { path: '/cart', element: <Guard requireMarket><CartPage /></Guard> },
      { path: '/checkout', element: <Guard requireMarket><CheckoutPage /></Guard> },
      { path: '/orders', element: <Guard requireMarket><OrdersPage /></Guard> },
      { path: '/orders/:orderId', element: <Guard requireMarket><OrderDetail /></Guard> },
      { path: '/charter', element: <Guard requireMarket><CharterPage /></Guard> },
      { path: '/disputes', element: <Guard requireMarket><DisputeCenter /></Guard> },
      { path: '/welfare', element: <Guard requireMarket><WelfarePage /></Guard> },

      // رشد و مشارکت (نسخهٔ ۱٫۹) — اعتبار چندبعدی، ارتقای نقش، نظرسنجی
      { path: '/reputation', element: <Guard requireMarket><MyReputationPage /></Guard> },
      { path: '/surveys', element: <Guard requireMarket><SurveysPage /></Guard> },
      { path: '/progression', element: <Guard requireMarket><ProgressionPage /></Guard> },

      // کیف پول و اعتبار (نسخهٔ ۱٫۱۰)
      { path: '/wallet', element: <Guard requireMarket><WalletPage /></Guard> },

      // شارژ ماهانهٔ ساختمان و مالی برج (نسخهٔ ۱٫۱۱)
      { path: '/my-charges', element: <Guard requireMarket><MyChargesPage /></Guard> },
      { path: '/charges-admin', element: <Guard requireMarket anyRole={['market_admin', 'finance_officer']}><ChargesAdminPage /></Guard> },
      { path: '/finance', element: <Guard requireMarket anyRole={['market_admin', 'finance_officer']}><FinancePage /></Guard> },

      // فروشنده
      { path: '/seller', element: <Guard role="seller" requireMarket><SellerPanel /></Guard> },
      { path: '/apply', element: <Guard requireMarket><ApplyPage /></Guard> },
      { path: '/seller-offers', element: <Guard role="seller" requireMarket><SellerOffersPage /></Guard> },
      { path: '/seller-offers/new', element: <Guard role="seller" requireMarket><OfferFormPage /></Guard> },
      { path: '/seller-orders', element: <Guard role="seller" requireMarket><SellerOrdersPage /></Guard> },
      { path: '/seller-settlements', element: <Guard role="seller" requireMarket><SellerSettlementsPage /></Guard> },
      { path: '/agent', element: <Guard role="delivery_agent" requireMarket><SellerOrdersPage agent /></Guard> },

      // گره انجام سفارش — فروشگاه برج به‌عنوان مکان عملیاتی اختیاری (v1.13)
      { path: '/seller-nodes', element: <Guard role="seller" requireMarket><SellerNodesPage /></Guard> },
      { path: '/node-ops', element: <Guard requireMarket><NodeOpsPage /></Guard> },

      // مدیر برج
      { path: '/admin', element: <Guard role="market_admin" requireMarket><AdminDashboard /></Guard> },
      { path: '/admin-memberships', element: <Guard role="market_admin" requireMarket><AdminMembershipsPage /></Guard> },
      { path: '/admin-approvals', element: <Guard role="market_admin" requireMarket><AdminApprovalsPage /></Guard> },
      { path: '/admin-orders', element: <Guard role="market_admin" requireMarket><AdminOrdersPage /></Guard> },
      { path: '/admin-disputes', element: <Guard role="market_admin" requireMarket><AdminDisputesPage /></Guard> },
      { path: '/admin-governance', element: <Guard requireMarket><AdminGovernancePage /></Guard> },
      { path: '/admin-growth', element: <Guard role="market_admin" requireMarket><AdminGrowthPage /></Guard> },
      { path: '/admin-rules', element: <Guard role="market_admin" requireMarket><AdminRulesPage /></Guard> },
      // کنترل قابلیت‌ها و داوری عرضه (v1.16)
      { path: '/admin-features', element: <Guard role="market_admin" requireMarket><AdminFeaturesPage /></Guard> },
      { path: '/admin-offer-reviews', element: <Guard role="market_admin" requireMarket><OfferReviewPage /></Guard> },
      { path: '/admin-audit', element: <Guard role="market_admin" requireMarket><AdminAuditPage /></Guard> },
      { path: '/admin-nodes', element: <Guard role="market_admin" requireMarket><AdminNodesPage /></Guard> },

      // ابرمدیر
      { path: '/super', element: <Guard role="super" requireMarket><SuperMarketsPage /></Guard> },
      { path: '/super-integrations', element: <Guard role="super" requireMarket><SuperIntegrationsPage /></Guard> },
      // مدیریت کاربران و لاگ احراز (v1.12)
      { path: '/super-users', element: <Guard role="super" requireMarket><SuperUsersPage /></Guard> },
      { path: '/super-auth-logs', element: <Guard role="super" requireMarket><SuperAuthLogsPage /></Guard> },
    ],
  },
  {
    path: '*',
    element: <Denied message="صفحه پیدا نشد" />,
  },
])
