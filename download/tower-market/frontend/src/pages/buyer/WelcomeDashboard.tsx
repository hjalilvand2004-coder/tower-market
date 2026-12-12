/**
 * صفحهٔ خوش‌آمد — نمایش اول پس از ورود، برای همهٔ نقش‌ها (v1.14)
 * بر پایهٔ طرح پیوست «TowerBorj»: هرو برج با تصویر، مسیرهای اطراف برج،
 * کارت‌های خدماتی نقش‌محور با آمار واقعی سامانه، ویجت‌های آماری و فووتر مزایا.
 *
 * نکات درخواستی کاربر:
 *  ۱) هر آمار با نقش و کاربر واقعی پر می‌شود (از /me/dashboard).
 *  ۲) سایدبار همان سایدبار سامانه است و چیزی از آن حذف نمی‌شود؛ کارت‌ها به همان مسیرها می‌روند.
 *  ۳) هر بخش با هاور یا لمس پررنگ‌تر می‌شود (lift + active state).
 *  ۴) نام کاربر از سامانه (useAuth) می‌آید.
 *  ۵) نام برج از برج ثبت‌شده در سامانه می‌آید؛ اگر نبود «برج ارکیده».
 */
import Avatar from '@mui/material/Avatar'
import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import AccountBalanceWalletRounded from '@mui/icons-material/AccountBalanceWalletRounded'
import AdminPanelSettingsRounded from '@mui/icons-material/AdminPanelSettingsRounded'
import AltRouteRounded from '@mui/icons-material/AltRouteRounded'
import ApprovalRounded from '@mui/icons-material/ApprovalRounded'
import AutoModeRounded from '@mui/icons-material/AutoModeRounded'
import Balance from '@mui/icons-material/Balance'
import CheckCircleRounded from '@mui/icons-material/CheckCircleRounded'
import Dashboard from '@mui/icons-material/Dashboard'
import Gavel from '@mui/icons-material/Gavel'
import GroupsRounded from '@mui/icons-material/GroupsRounded'
import HandshakeRounded from '@mui/icons-material/HandshakeRounded'
import HowToVoteRounded from '@mui/icons-material/HowToVoteRounded'
import InsightsRounded from '@mui/icons-material/InsightsRounded'
import Inventory2Rounded from '@mui/icons-material/Inventory2Rounded'
import LocalShippingRounded from '@mui/icons-material/LocalShippingRounded'
import MilitaryTechRounded from '@mui/icons-material/MilitaryTechRounded'
import PendingActionsRounded from '@mui/icons-material/PendingActionsRounded'
import PinDropRounded from '@mui/icons-material/PinDropRounded'
import PollRounded from '@mui/icons-material/PollRounded'
import PriceCheckRounded from '@mui/icons-material/PriceCheckRounded'
import ReceiptLongRounded from '@mui/icons-material/ReceiptLongRounded'
import ReportProblemRounded from '@mui/icons-material/ReportProblemRounded'
import RequestPageRounded from '@mui/icons-material/RequestPageRounded'
import RocketLaunchRounded from '@mui/icons-material/RocketLaunchRounded'
import ScheduleRounded from '@mui/icons-material/ScheduleRounded'
import ShieldRounded from '@mui/icons-material/ShieldRounded'
import ShoppingBag from '@mui/icons-material/ShoppingBag'
import Storefront from '@mui/icons-material/Storefront'
import TodayRounded from '@mui/icons-material/TodayRounded'
import VerifiedUser from '@mui/icons-material/VerifiedUser'
import VolunteerActivism from '@mui/icons-material/VolunteerActivism'
import WbSunnyRounded from '@mui/icons-material/WbSunnyRounded'
import Workspaces from '@mui/icons-material/Workspaces'
import ManageAccountsRounded from '@mui/icons-material/ManageAccountsRounded'
import HistoryEduRounded from '@mui/icons-material/HistoryEduRounded'
import AccountTreeRounded from '@mui/icons-material/AccountTreeRounded'
import { useQuery } from '@tanstack/react-query'
import { Link as RouterLink } from 'react-router-dom'
import { api } from '../../api/client'
import { useAuth } from '../../state/auth'
import { useThemeMode } from '../../state/themeMode'
import { EmptyBox, LoadingBox, StatusChip } from '../../components/common'
import { toman, faDate, statusLabel } from '../../lib/format'

/* ── انواع دادهٔ /me/dashboard ── */
interface OrderRow {
  id: number; order_number?: string; sub_number?: string
  status: string; total_rials: number; created_at: string | null
  first_item_title: string | null; first_item_image?: string | null
  seller_name: string | null
}
interface DashboardData {
  version: string
  tower: { name: string; address: string | null }
  user: { full_name: string | null; display_name: string; first_name: string; initials: string; unit: string | null; is_super_admin: boolean }
  market_id: number | null
  notifications_unread: number
  wallet: { balance_rials: number; credit_limit_rials: number; credit_used_rials: number } | null
  buyer: null | {
    orders_total: number; orders_open: number; status_counts: Record<string, number>
    pickup_ready_count: number; recent: OrderRow[]
    tracking: { id: number; order_number: string; status: string; total_rials: number; created_at: string | null } | null
  }
  my_charges?: { unpaid_count: number; remaining_rials: number }
  my_cases_open?: number
  seller: null | {
    shop_name: string; offers_active: number; offers_pending_review: number
    orders_open: number; orders_total: number; completion_rate: number | null
    status_counts: Record<string, number>; recent: OrderRow[]
  }
  operator: null | {
    nodes: { id: number; name: string; location_text: string | null }[]
    queues: Record<string, number>; open_groups: number
    in_transit_count: number; discrepancy_count: number
  }
  admin: null | {
    memberships: { pending: number; active: number }
    sellers: { pending_applications: number; approved: number }
    approvals_pending: number; offers_active: number
    orders: Record<string, number>
    revenue: { paid_rials: number }
    settlements: { pending_count: number }
    disputes_open: number; recent: OrderRow[]
  }
  finance: null | { unpaid_count: number; unpaid_remaining_rials: number; paid_count: number; assessments_total: number }
  open_surveys?: number
  active_campaigns?: number
  latest_campaign?: { title: string; status: string; min_quota: number; unit_price_rials: number } | null
  donut: { kind: string | null; label: string; total: number; segments: { key: string; count: number }[] }
  /* «امروز در برج» (v1.15) — کارت‌های اقدام واقعی بالای داشبورد */
  today?: {
    date: string
    actions: {
      kind: string; icon: string; title: string; message: string
      route: string; urgency: 'urgent' | 'action' | 'info'
      deadline_at: string | null; count: number | null
    }[]
  }
}

/* آیکون هر کارت اقدام — وضعیت‌ها هرگز فقط با رنگ نشان داده نمی‌شوند؛ برچسب + آیکون دارند */
const TODAY_ICONS: Record<string, React.ReactNode> = {
  inventory_2: <Inventory2Rounded />,
  alt_route: <AltRouteRounded />,
  groups: <GroupsRounded />,
  how_to_vote: <HowToVoteRounded />,
  receipt_long: <ReceiptLongRounded />,
  pending_actions: <PendingActionsRounded />,
  storefront: <Storefront />,
  local_shipping: <LocalShippingRounded />,
  handshake: <HandshakeRounded />,
  schedule: <ScheduleRounded />,
  report_problem: <ReportProblemRounded />,
  approval: <ApprovalRounded />,
  gavel: <Gavel />,
}
const URGENT_LABEL: Record<string, string> = {
  urgent: 'نیازمند اقدام فوری',
  action: 'اقدام امروز',
  info: 'اطلاع',
}

/* برچسب مراحل پیگیری سفارش خریدار — مطابق وضعیت‌های واقعی Order */
const TRACKING_STEPS = [
  { label: 'ثبت سفارش', hint: 'سفارش شما با موفقیت ثبت شد' },
  { label: 'پرداخت', hint: 'پرداخت سفارش انجام شد' },
  { label: 'آماده‌سازی', hint: 'فروشنده سفارش را آماده می‌کند' },
  { label: 'تحویل‌شده', hint: 'تحویل با کد دریافت انجام شد' },
]
function trackingStepIndex(status: string): number {
  if (status === 'pending_payment') return 0
  if (status === 'paid') return 1
  if (status === 'processing') return 2
  return 3
}

/* پالت دونات — ثابت و خوانا در روز/شب */
const DONUT_COLORS = ['#187e82', '#f56455', '#b9c6c9', '#e5a54d', '#663b91', '#12746e', '#a47645']

/* استایل مشترک «برجسته‌شدن با هاور و لمس» — درخواست ۳ کاربر */
function useLift() {
  const { brand } = useThemeMode()
  return {
    transition: 'transform .18s ease, box-shadow .18s ease, background-color .18s ease, border-color .18s ease',
    '&:hover': {
      transform: 'translateY(-3px)',
      boxShadow: '0 10px 26px rgba(10,50,80,0.16)',
    },
    '&:active': { transform: 'scale(0.985)', bgcolor: brand.rowHover },
  } as const
}

export default function WelcomeDashboard() {
  const { user, activeMarket } = useAuth()
  // mode برای انتخاب تصویر برج بر اساس تم (روز/شب)
  const { brand, mode } = useThemeMode()
  const lift = useLift()

  const q = useQuery({
    queryKey: ['welcome-dashboard', activeMarket?.market_id],
    queryFn: () => api<DashboardData>(`/me/dashboard${activeMarket?.market_id ? `?market_id=${activeMarket.market_id}` : ''}`),
    enabled: !!user,
  })
  const d = q.data

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <EmptyBox title="داشبورد در دسترس نیست" hint="مجدداً تلاش کنید یا با پشتیبانی تماس بگیرید." />

  const tower = d?.tower?.name || activeMarket?.market_name || 'برج ارکیده'
  const firstName = d?.user?.first_name || user?.full_name?.split(' ')[0] || 'همسایه'
  const initials = d?.user?.initials || '؟'
  const unit = d?.user?.unit

  /* نقش‌محور بودن کارت‌ها از دادهٔ واقعی /me/dashboard تعیین می‌شود */
  const isAdmin = !!d?.admin
  const isSeller = !!d?.seller
  const isOperator = !!d?.operator
  const isFinance = !!d?.finance

  /* ── کارت‌های خدماتی نقش‌محور — هر کارت به مسیر واقعی سایدبار می‌رود ── */
  type Card = { to: string; title: string; desc: string; icon: React.ReactNode; tint: string; accent: string; stat?: string; privacy?: boolean }
  const cards: Card[] = []

  if (isOperator && d?.operator) {
    cards.push({ to: '/node-ops', title: 'عملیات فروشگاه برج', desc: 'صف‌های دریافت، آماده‌سازی و مغایرت گرهٔ شما', icon: <Storefront />, tint: '#fae0d6', accent: '#a8543b', stat: `${d.operator.open_groups.toLocaleString('fa-IR')} گروه باز · ${d.operator.in_transit_count.toLocaleString('fa-IR')} در مسیر` })
  }
  if (isSeller && d?.seller) {
    cards.push({ to: '/seller', title: `پنل فروشنده — ${d.seller.shop_name}`, desc: 'مدیریت فروشگاه، عرضه‌ها و سفارش‌های دریافتی', icon: <Storefront />, tint: '#deefe6', accent: '#103e56', stat: `${d.seller.orders_open.toLocaleString('fa-IR')} سفارش باز` })
    cards.push({ to: '/seller-offers', title: 'عرضه‌های من', desc: 'کالاهای فعال و در انتظار تأیید شما', icon: <ShoppingBag />, tint: '#e6f1e3', accent: '#12746e', stat: `${d.seller.offers_active.toLocaleString('fa-IR')} فعال · ${d.seller.offers_pending_review.toLocaleString('fa-IR')} در انتظار تأیید` })
    cards.push({ to: '/seller-orders', title: 'سفارش‌های دریافتی', desc: 'پذیرش، آماده‌سازی و تحویل با کد', icon: <LocalShippingRounded />, tint: '#deedf6', accent: '#175c96', stat: `${d.seller.orders_open.toLocaleString('fa-IR')} باز از ${d.seller.orders_total.toLocaleString('fa-IR')} سفارش` })
    cards.push({ to: '/seller-settlements', title: 'گزارش فروش و تسویه', desc: d.seller.completion_rate != null ? `تحویل‌شده‌های شما در انتظار تسویه — نرخ تکمیل ${d.seller.completion_rate.toLocaleString('fa-IR')}٪` : 'گزارش فروش، کارمزد و تسویه', icon: <InsightsRounded />, tint: '#f7eddb', accent: '#966633' })
    cards.push({ to: '/seller-nodes', title: 'گره‌های همکاری', desc: 'تحویل و نگهداری اختیاری در فروشگاه برج', icon: <Storefront />, tint: '#efe6f4', accent: '#663b91' })
    cards.push({ to: '/progression', title: 'مسیر رشد و ارتقا', desc: 'مرحلهٔ فعلی و شرایط ارتقای فروشندگی', icon: <MilitaryTechRounded />, tint: '#e6f1e3', accent: '#12746e' })
  }
  if (isAdmin && d?.admin) {
    const openOrders = Object.entries(d.admin.orders ?? {})
      .filter(([s]) => !['completed', 'cancelled', 'expired'].includes(s))
      .reduce((a, [, n]) => a + n, 0)
    cards.push({ to: '/admin', title: 'داشبورد مدیریت', desc: `درآمد پرداخت‌شدهٔ بازار: ${toman(d.admin.revenue?.paid_rials ?? 0)}`, icon: <Dashboard />, tint: '#deefe6', accent: '#103e56', stat: `${d.admin.memberships?.active.toLocaleString('fa-IR')} عضو فعال · ${d.admin.sellers?.approved.toLocaleString('fa-IR')} فروشندهٔ تأییدشده` })
    cards.push({ to: '/admin-memberships', title: 'بررسی عضویت‌ها', desc: 'درخواست‌های عضویت ساکنان', icon: <VerifiedUser />, tint: '#deedf6', accent: '#175c96', stat: `${d.admin.memberships?.pending.toLocaleString('fa-IR')} در انتظار بررسی` })
    cards.push({ to: '/admin-approvals', title: 'تأیید فروشندگان و محصولات', desc: 'مجوز فروش و عرضه‌های در صف بررسی', icon: <AdminPanelSettingsRounded />, tint: '#f7eddb', accent: '#966633', stat: `${d.admin.approvals_pending.toLocaleString('fa-IR')} مورد در صف تأیید` })
    cards.push({ to: '/admin-orders', title: 'سفارش‌های بازار', desc: 'پیگیری سفارش‌ها و زیرسفارش‌های فروشندگان', icon: <ShoppingBag />, tint: '#e6f1e3', accent: '#12746e', stat: `${openOrders.toLocaleString('fa-IR')} سفارش در جریان` })
    cards.push({ to: '/admin-disputes', title: 'شکایات و رسیدگی', desc: 'پرونده‌های باز مرکز اختلاف', icon: <Balance />, tint: '#fae0d6', accent: '#a8543b', stat: `${d.admin.disputes_open.toLocaleString('fa-IR')} پروندهٔ باز` })
    cards.push({ to: '/admin-nodes', title: 'گره‌های عملیاتی', desc: 'فروشگاه برج به‌عنوان مکان تحویل/نگهداری اختیاری', icon: <Storefront />, tint: '#efe6f4', accent: '#663b91' })
  }
  if (isFinance && d?.finance) {
    cards.push({ to: '/finance', title: 'مالی برج', desc: 'دفتر کل، سرفصل‌ها و گزارش بستانکاری/بدهکاری', icon: <AccountTreeRounded />, tint: '#deefe8', accent: '#16727a', stat: `${d.finance.unpaid_count.toLocaleString('fa-IR')} قبض باز · ${toman(d.finance.unpaid_remaining_rials)}` })
    cards.push({ to: '/charges-admin', title: 'شارژ ماهانهٔ برج', desc: 'صدور قبض‌ها و پیگیری پرداخت واحدها', icon: <AutoModeRounded />, tint: '#f7eddb', accent: '#966633', stat: `${d.finance.paid_count.toLocaleString('fa-IR')} قبض تسویه‌شده از ${d.finance.assessments_total.toLocaleString('fa-IR')}` })
  }

  /* کارت‌های اصلی همهٔ ساکنان */
  if (d?.buyer) {
    cards.push({ to: '/orders', title: 'سفارش‌های من', desc: 'پیگیری وضعیت سفارش‌ها و تاریخچهٔ خرید', icon: <ShoppingBag />, tint: '#f7eddb', accent: '#966633', stat: d.buyer.orders_total ? `${d.buyer.orders_open.toLocaleString('fa-IR')} باز از ${d.buyer.orders_total.toLocaleString('fa-IR')} سفارش` : 'اولین سفارش شما را ثبت کنید' })
    cards.push({ to: '/orders', title: 'تحویل از فروشگاه برج', desc: 'بسته‌های آمادهٔ دریافت حضوری (اختیاری)', icon: <Storefront />, tint: '#fae0d6', accent: '#a8543b', stat: d.buyer.pickup_ready_count ? `${d.buyer.pickup_ready_count.toLocaleString('fa-IR')} بسته آمادهٔ دریافت` : undefined })
    if (d.my_charges) {
      cards.push({ to: '/my-charges', title: 'شارژ ماهانهٔ من', desc: d.my_charges.unpaid_count ? 'قبض‌های باز واحد شما' : 'قبض بازی ندارید — تسویهٔ کامل', icon: <RequestPageRounded />, tint: '#deefe8', accent: '#16727a', stat: d.my_charges.unpaid_count ? `${d.my_charges.unpaid_count.toLocaleString('fa-IR')} قبض · ${toman(d.my_charges.remaining_rials)}` : 'تسویهٔ کامل' })
    }
  }
  cards.push({ to: '/wallet', title: 'کیف پول و اعتبار', desc: 'موجودی نقدی و اعتبار خرید شما', icon: <AccountBalanceWalletRounded />, tint: '#deefe8', accent: '#16727a', stat: d?.wallet ? `موجودی: ${toman(d.wallet.balance_rials)}` : undefined })
  cards.push({ to: '/market', title: 'فروشگاه برج', desc: 'خرید و فروش کالا و خدمات بین ساکنین برج', icon: <ShoppingBag />, tint: '#deefe6', accent: '#103e56' })
  cards.push({ to: '/welfare', title: 'مرکز رفاه و خرید تجمیعی', desc: d?.latest_campaign ? `کارزار فعال: ${d.latest_campaign.title}` : 'خرید گروهی، تخفیف بیشتر و قدرت خرید جمعی', icon: <VolunteerActivism />, tint: '#e6f1e3', accent: '#12746e', stat: d?.active_campaigns ? `${d.active_campaigns.toLocaleString('fa-IR')} کارزار فعال` : undefined })
  cards.push({ to: '/surveys', title: 'نظرسنجی و مشارکت', desc: 'نظر شما برای تصمیم‌های بهتر برج مهم است', icon: <PollRounded />, tint: '#efe6f4', accent: '#663b91', stat: d?.open_surveys ? `${d.open_surveys.toLocaleString('fa-IR')} نظرسنجی باز` : undefined })
  cards.push({ to: '/disputes', title: 'مرکز اختلاف', desc: 'رسیدگی مستقل به مغایرت و اختلاف', icon: <Balance />, tint: '#fae0d6', accent: '#a8543b', stat: d?.my_cases_open ? `${d.my_cases_open.toLocaleString('fa-IR')} پروندهٔ باز شما` : undefined })
  cards.push({ to: '/reputation', title: 'اعتبار من', desc: 'اعتبار چندبعدی شما در بازار برج', icon: <InsightsRounded />, tint: '#deedf6', accent: '#175c96' })
  cards.push({ to: '/charter', title: 'منشور و مقررات', desc: 'قواعد بازار، حریم خصوصی و مسیر رسیدگی', icon: <Gavel />, tint: '#f7eddb', accent: '#966633' })
  cards.push({ to: '/charter', title: 'امنیت و حریم خصوصی', desc: '', icon: <ShieldRounded />, tint: '#faf5eb', accent: '#272d2c', privacy: true })
  if (user?.is_super_admin) {
    cards.push({ to: '/super', title: 'برج‌ها و مدیران', desc: 'مدیریت بازارهای ثبت‌شده در سامانه', icon: <Workspaces />, tint: '#deefe6', accent: '#103e56' })
    cards.push({ to: '/super-users', title: 'مدیریت کاربران', desc: 'کاربران، نقش‌ها و وضعیت دسترسی', icon: <ManageAccountsRounded />, tint: '#deedf6', accent: '#175c96' })
    cards.push({ to: '/super-auth-logs', title: 'لاگ ورود و خروج', desc: 'رصد نشست‌ها و رخدادهای احراز هویت', icon: <HistoryEduRounded />, tint: '#f7eddb', accent: '#966633' })
  }

  /* ── ویجت میانی: پیگیری / صف گره / صف فروشنده / وضعیت برج ── */
  const openOrdersOf = (counts: Record<string, number> | undefined) =>
    Object.entries(counts ?? {}).filter(([s]) => !['completed', 'cancelled', 'expired', 'delivered', 'rejected'].includes(s)).reduce((a, [, n]) => a + n, 0)

  let trackTitle = 'پیگیری سفارش'
  let trackBody: React.ReactNode = <EmptyBox title="سفارش فعالی برای پیگیری ندارید" hint="پس از ثبت اولین سفارش، مسیر آن همین‌جا نمایش داده می‌شود." />
  const t = d?.buyer?.tracking
  if (isOperator && d?.operator) {
    trackTitle = 'صف‌های فروشگاه برج'
    trackBody = (
      <Stack spacing={1}>
        {[['در انتظار اجرا', d.operator.queues.pending], ['در حال آماده‌سازی', d.operator.queues.preparing], ['آمادهٔ تحویل', d.operator.queues.ready], ['تحویل‌شده', d.operator.queues.delivered], ['در مسیر (ارسال به گره)', d.operator.in_transit_count], ['مغایرت برای بررسی', d.operator.discrepancy_count]].map(([label, n]) => (
          <Stack key={String(label)} direction="row" alignItems="center" justifyContent="space-between"
            sx={{ px: 1.4, py: 0.9, border: '1px solid ' + brand.divider, borderRadius: 2, ...lift, cursor: 'pointer' }}
            component={RouterLink} to="/node-ops" style={{ textDecoration: 'none', color: 'inherit' }}>
            <Typography variant="body2" fontWeight={700}>{label}</Typography>
            <Chip size="small" label={Number(n).toLocaleString('fa-IR')} sx={{ fontWeight: 800, bgcolor: brand.selectedBg, color: brand.selectedInk }} />
          </Stack>
        ))}
      </Stack>
    )
  } else if (isSeller && d?.seller) {
    trackTitle = 'صف سفارش‌های دریافتی'
    trackBody = (
      <Stack spacing={1}>
        {Object.entries(d.seller.status_counts).length === 0 && <EmptyBox title="هنوز سفارشی دریافت نکرده‌اید" />}
        {Object.entries(d.seller.status_counts).map(([s, n]) => (
          <Stack key={s} direction="row" alignItems="center" justifyContent="space-between"
            sx={{ px: 1.4, py: 0.9, border: '1px solid ' + brand.divider, borderRadius: 2, ...lift, cursor: 'pointer' }}
            component={RouterLink} to="/seller-orders" style={{ textDecoration: 'none', color: 'inherit' }}>
            <Typography variant="body2" fontWeight={700}>{statusLabel(s)}</Typography>
            <Chip size="small" label={Number(n).toLocaleString('fa-IR')} sx={{ fontWeight: 800, bgcolor: brand.selectedBg, color: brand.selectedInk }} />
          </Stack>
        ))}
      </Stack>
    )
  } else if (isAdmin && d?.admin) {
    trackTitle = 'وضعیت برج'
    trackBody = (
      <Stack spacing={1}>
        {[['اعضای فعال', d.admin.memberships.active], ['درخواست عضویت', d.admin.memberships.pending], ['در صف تأیید', d.admin.approvals_pending], ['سفارش در جریان', openOrdersOf(d.admin.orders)], ['پروندهٔ باز', d.admin.disputes_open], ['تسویهٔ در انتظار', d.admin.settlements.pending_count]].map(([label, n]) => (
          <Stack key={String(label)} direction="row" alignItems="center" justifyContent="space-between"
            sx={{ px: 1.4, py: 0.9, border: '1px solid ' + brand.divider, borderRadius: 2, ...lift, cursor: 'pointer' }}
            component={RouterLink} to="/admin" style={{ textDecoration: 'none', color: 'inherit' }}>
            <Typography variant="body2" fontWeight={700}>{label}</Typography>
            <Chip size="small" label={Number(n).toLocaleString('fa-IR')} sx={{ fontWeight: 800, bgcolor: brand.selectedBg, color: brand.selectedInk }} />
          </Stack>
        ))}
      </Stack>
    )
  } else if (t) {
    const idx = trackingStepIndex(t.status)
    trackBody = (
      <Stack sx={{ position: 'relative', gap: 0.5, pl: 1 }}>
        {/* خط زمان */}
        <Box sx={{ position: 'absolute', right: 9, top: 14, bottom: 14, borderRight: '2px solid #c3d4d1' }} />
        {TRACKING_STEPS.map((step, i) => {
          const state = i < idx ? 'done' : i === idx ? 'current' : 'pending'
          return (
            <Stack key={step.label} direction="row" spacing={1.4} alignItems="center"
              sx={{ position: 'relative', py: 0.7, px: 1, borderRadius: 2, ...(state === 'current' ? { bgcolor: brand.selectedBg } : {}), ...lift, cursor: 'pointer' }}
              component={RouterLink} to={`/orders/${t.id}`} style={{ textDecoration: 'none', color: 'inherit' }}>
              <Box sx={{
                zIndex: 1, width: 16, height: 16, borderRadius: '50%', flexShrink: 0,
                bgcolor: state === 'done' ? '#187e82' : '#fff',
                border: state === 'current' ? '4px solid #187e82' : '2px solid #b8c5c4',
              }} />
              <Box sx={{ flex: 1, minWidth: 0 }}>
                <Typography variant="body2" fontWeight={800}>{step.label}</Typography>
                <Typography variant="caption" color="text.secondary">{step.hint}</Typography>
              </Box>
              <Typography variant="caption" color="text.secondary">{faDate(t.created_at, false)}</Typography>
            </Stack>
          )
        })}
      </Stack>
    )
  }

  /* ── دونات نقش‌محور ── */
  const donut = d?.donut
  const total = donut?.total ?? 0
  let acc = 0
  const donutSegments = (donut?.segments ?? [])
    .filter((s) => s.count > 0)
    .map((s, i) => {
      const from = total ? (acc * 100) / total : 0
      acc += s.count
      const to = total ? (acc * 100) / total : 0
      return { ...s, color: DONUT_COLORS[i % DONUT_COLORS.length], from, to }
    })
  const donutBg = donutSegments.length
    ? `conic-gradient(${donutSegments.map((s) => `${s.color} ${s.from}% ${s.to}%`).join(', ')})`
    : '#dfe6e3'
  const legendItems: { key: string; count: number; color: string; from?: number; to?: number }[] =
    donutSegments.length
      ? donutSegments
      : (donut?.segments ?? []).map((s, i) => ({ ...s, color: DONUT_COLORS[i % DONUT_COLORS.length] }))

  /* ── ویجت آخرین سفارش‌ها ── */
  const recentSource = isOperator && d?.operator ? null
    : isSeller && d?.seller ? { rows: d.seller.recent, link: '/seller-orders' }
      : isAdmin && d?.admin ? { rows: d.admin.recent, link: '/admin-orders' }
        : d?.buyer ? { rows: d.buyer.recent, link: '/orders' } : null

  return (
    <Box sx={{ px: { xs: 1.2, md: 2.5 }, py: 1.5, maxWidth: 1400, mx: 'auto' }}>
      {/* ── هرو: سلام، برج و مسیرهای اطراف آن ── */}
      <Paper elevation={0} sx={{ position: 'relative', overflow: 'hidden', border: '1px solid ' + brand.divider, borderRadius: 4, minHeight: { xs: 'auto', md: 320 }, background: 'radial-gradient(ellipse at 50% 60%, rgba(24,126,130,0.08), transparent 60%)' }}>
        <Box sx={{ position: 'relative', zIndex: 2, pt: { xs: 2, md: 2.5 }, px: { xs: 2, md: 4 }, display: 'flex', flexWrap: 'wrap', gap: 1.5, alignItems: 'center', justifyContent: 'space-between' }}>
          <Box>
            <Typography sx={{ fontWeight: 900, fontSize: { xs: '1.05rem', md: '1.45rem' } }}>
              سلام {firstName} جان، خوش آمدی!
            </Typography>
            <Stack direction="row" alignItems="center" spacing={0.8} sx={{ color: 'text.secondary', mt: 0.4 }}>
              <WbSunnyRounded sx={{ fontSize: 20, color: '#ed6852' }} />
              <Typography variant="body2">{tower}، همیشه کنار هم</Typography>
            </Stack>
          </Box>
          <Stack direction="row" spacing={1.4} alignItems="center">
            {d?.wallet && (
              <Box component={RouterLink} to="/wallet" sx={{ display: 'flex', alignItems: 'center', gap: 1, textDecoration: 'none', color: 'inherit', px: 1.4, py: 0.8, borderRadius: 3, border: '1px solid ' + brand.divider, ...lift, cursor: 'pointer' }}>
                <Avatar sx={{ width: 34, height: 34, bgcolor: '#deeee8', color: '#16727a' }}><AccountBalanceWalletRounded sx={{ fontSize: 19 }} /></Avatar>
                <Box>
                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>کیف پول</Typography>
                  <Typography variant="body2" fontWeight={800}>{toman(d.wallet.balance_rials)}</Typography>
                </Box>
              </Box>
            )}
            <Box component={RouterLink} to="/profile" sx={{ display: 'flex', alignItems: 'center', gap: 1, textDecoration: 'none', color: 'inherit', ...lift, cursor: 'pointer' }}>
              <Box sx={{ textAlign: 'end' }}>
                <Typography variant="body2" fontWeight={800}>{d?.user?.display_name || user?.full_name}</Typography>
                <Typography variant="caption" color="text.secondary">{unit ? `واحد ${unit}` : 'ساکن برج'}</Typography>
              </Box>
              <Avatar sx={{ width: 42, height: 42, bgcolor: brand.selectedBg, color: brand.selectedInk, fontWeight: 900 }}>{initials}</Avatar>
            </Box>
          </Stack>
        </Box>

        {/* تصویر برج + مسیرهای اطراف — تصویر وابسته به تم: روز imageborj، شب imageborj2 */}
        <Box sx={{ position: 'relative', minHeight: { xs: 250, md: 250 }, mt: { xs: 1, md: -2 }, display: 'grid', alignItems: 'end', justifyItems: 'center' }}>
          <Box component="img" src={mode === 'night' ? '/imageborj2.png' : '/imageborj.png'} alt={`تصویر ${tower}`}
            sx={{
              width: { xs: '72%', md: '34%' }, maxWidth: 400, display: 'block',
              maskImage: 'radial-gradient(ellipse at 50% 62%, black 62%, transparent 78%)',
              WebkitMaskImage: 'radial-gradient(ellipse at 50% 62%, black 62%, transparent 78%)',
              pointerEvents: 'none', userSelect: 'none',
            }} />
          {/* مسیرهای east (فروشندگان/زنجیره) و west (همسایه‌ها/فروشگاه) */}
          {([
            { to: '/market', label: 'فروشندگان محلی', hint: 'تأمین محصولات با بهترین قیمت', icon: <ShoppingBag />, token: '#a47645', side: 'east', row: 0 },
            { to: '/orders', label: 'زنجیرهٔ تأمین و ارسال', hint: 'ارسال سریع و مطمئن تا درب واحد شما', icon: <LocalShippingRounded />, token: '#167b80', side: 'east', row: 1 },
            { to: '/market', label: 'همسایه‌ها', hint: 'خرید و فروش بین ساکنین', icon: <GroupsRounded />, token: '#526775', side: 'west', row: 0 },
            { to: isOperator ? '/node-ops' : '/market', label: 'فروشگاه برج', hint: 'تحویل حضوری و نگهداری موقت', icon: <Storefront />, token: '#bb644c', side: 'west', row: 1 },
          ] as const).map((lnk) => (
            <Box key={lnk.label}
              component={RouterLink}
              to={lnk.to}
              sx={{
                display: { xs: 'none', md: 'flex' }, alignItems: 'center', gap: 1.4, width: 232,
                position: 'absolute', textDecoration: 'none', color: 'inherit', ...lift, cursor: 'pointer',
                [lnk.side === 'east' ? 'right' : 'left']: { md: '4%', lg: '8%' },
                top: lnk.row === 0 ? '32%' : '66%',
                flexDirection: lnk.side === 'east' ? 'row' : 'row-reverse',
                textAlign: lnk.side === 'east' ? 'right' : 'left',
              }}>
              <Box sx={{ width: 54, height: 54, flexShrink: 0, borderRadius: '50%', border: '1px solid ' + brand.divider, boxShadow: '0 2px 8px rgba(20,40,60,0.10)', display: 'grid', placeItems: 'center', color: lnk.token, bgcolor: 'background.paper' }}>
                {lnk.icon}
              </Box>
              <Box>
                <Typography variant="body2" fontWeight={800}>{lnk.label}</Typography>
                <Typography variant="caption" color="text.secondary">{lnk.hint}</Typography>
              </Box>
            </Box>
          ))}
          {/* مسیرها در موبایل: ردیف افقی قابل لمس */}
          <Box sx={{ display: { xs: 'grid', md: 'none' }, gridTemplateColumns: '1fr 1fr', gap: 1, width: '100%', px: 1.4, pb: 1 }}>
            {([
              { to: '/market', label: 'فروشندگان محلی', icon: <ShoppingBag /> },
              { to: '/orders', label: 'زنجیرهٔ تأمین و ارسال', icon: <LocalShippingRounded /> },
              { to: '/market', label: 'همسایه‌ها', icon: <GroupsRounded /> },
              { to: isOperator ? '/node-ops' : '/market', label: 'فروشگاه برج', icon: <Storefront /> },
            ] as const).map((lnk) => (
              <Box key={lnk.label} component={RouterLink} to={lnk.to}
                sx={{ display: 'flex', alignItems: 'center', gap: 1, p: 1, borderRadius: 2.5, border: '1px solid ' + brand.divider, textDecoration: 'none', color: 'inherit', ...lift, cursor: 'pointer' }}>
                <Box sx={{ color: brand.selectedInk }}>{lnk.icon}</Box>
                <Typography variant="caption" fontWeight={800}>{lnk.label}</Typography>
              </Box>
            ))}
          </Box>
          <Box component={RouterLink} to="/charter"
            sx={{ position: 'relative', display: 'inline-flex', alignItems: 'center', gap: 0.8, mb: 1.4, px: 1.8, py: 0.7, borderRadius: 9, color: '#fff', bgcolor: '#093b49', textDecoration: 'none', fontSize: '0.8rem', fontWeight: 700, ...lift, cursor: 'pointer' }}>
            <PinDropRounded sx={{ fontSize: 16 }} />
            {tower}{d?.tower?.address ? ` — ${d.tower.address}` : ' — بازار خصوصی ساکنان'}
          </Box>
        </Box>
      </Paper>

      {/* ── «امروز در برج» — کارت‌های اقدام واقعی (v1.15) ──
          هویت بصری: سرمه‌ای عمیق + تصویر شب برج؛ اقدام اصلی: فیروزه‌ای روشن؛ موعد: کهربایی */}
      {!!d?.today?.actions?.length && (
        <Paper elevation={0} sx={{
          position: 'relative', overflow: 'hidden', mt: 1.6, borderRadius: 4,
          background: 'linear-gradient(135deg, #0d2b45 0%, #103e56 55%, #14506b 100%)',
          color: '#ffffff',
        }}>
          {/* تصویر شب برج — هویت بصری سربرگ */}
          <Box component="img" src="/imageborj2.png" alt=""
            sx={{
              position: 'absolute', left: -30, bottom: -40, width: { xs: 180, md: 260 },
              opacity: 0.22, pointerEvents: 'none', userSelect: 'none',
              maskImage: 'radial-gradient(ellipse at center, black 40%, transparent 72%)',
              WebkitMaskImage: 'radial-gradient(ellipse at center, black 40%, transparent 72%)',
            }} />
          <Box sx={{ position: 'relative', zIndex: 1, p: { xs: 1.8, md: 2.2 } }}>
            <Stack direction="row" alignItems="center" spacing={1} sx={{ mb: 1.2 }}>
              <TodayRounded sx={{ color: '#3fd4d9' }} />
              <Typography sx={{ fontWeight: 900, fontSize: { xs: '1rem', md: '1.15rem' } }}>
                امروز در برج
              </Typography>
              <Typography variant="caption" sx={{ color: 'rgba(255,255,255,0.75)' }}>
                آنچه امروز منتظر شماست — از دادهٔ واقعی سامانه
              </Typography>
            </Stack>
            <Box sx={{
              display: 'grid', gap: 1.1,
              gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', lg: 'repeat(auto-fit, minmax(300px, 1fr))' },
            }}>
              {d.today.actions.map((a, i) => (
                <Box key={`${a.kind}-${i}`} component={RouterLink} to={a.route}
                  sx={{
                    display: 'flex', gap: 1.2, alignItems: 'flex-start', p: 1.4,
                    borderRadius: 3, textDecoration: 'none', color: 'inherit',
                    bgcolor: 'rgba(255,255,255,0.08)',
                    border: '1px solid ' + (a.urgency === 'urgent' ? 'rgba(229,165,77,0.75)' : 'rgba(63,212,217,0.35)'),
                    transition: 'all .18s ease', cursor: 'pointer',
                    '&:hover': { transform: 'translateY(-2px)', bgcolor: 'rgba(255,255,255,0.14)' },
                    '&:active': { transform: 'scale(0.99)' },
                  }}>
                  <Box sx={{
                    width: 42, height: 42, flexShrink: 0, borderRadius: '50%', display: 'grid',
                    placeItems: 'center', bgcolor: 'rgba(63,212,217,0.18)', color: '#3fd4d9',
                    border: '1px solid rgba(63,212,217,0.45)',
                  }}>
                    {TODAY_ICONS[a.icon] ?? <PendingActionsRounded />}
                  </Box>
                  <Box sx={{ flex: 1, minWidth: 0 }}>
                    <Stack direction="row" alignItems="center" spacing={0.8} sx={{ flexWrap: 'wrap' }}>
                      <Typography sx={{ fontWeight: 800, fontSize: '0.92rem' }}>{a.title}</Typography>
                      <Chip size="small" icon={a.urgency === 'urgent'
                        ? <ReportProblemRounded sx={{ fontSize: 13 }} />
                        : <CheckCircleRounded sx={{ fontSize: 13 }} />}
                        label={URGENT_LABEL[a.urgency] ?? URGENT_LABEL.info}
                        sx={{
                          height: 20, fontSize: '0.62rem', fontWeight: 800,
                          bgcolor: a.urgency === 'urgent' ? 'rgba(229,165,77,0.95)' : 'rgba(63,212,217,0.9)',
                          color: a.urgency === 'urgent' ? '#3a2704' : '#062a2d',
                          '& .MuiChip-icon': { color: 'inherit' },
                        }} />
                    </Stack>
                    <Typography variant="caption" sx={{ display: 'block', mt: 0.4, color: 'rgba(255,255,255,0.88)', lineHeight: 1.8 }}>
                      {a.message}
                    </Typography>
                    <Stack direction="row" alignItems="center" spacing={1} sx={{ mt: 0.7, flexWrap: 'wrap' }}>
                      <Box component="span" sx={{
                        display: 'inline-flex', alignItems: 'center', gap: 0.4, px: 1.1, py: 0.3,
                        borderRadius: 9, bgcolor: '#3fd4d9', color: '#062a2d',
                        fontSize: '0.72rem', fontWeight: 800,
                      }}>
                        مشاهده و اقدام
                      </Box>
                      {a.deadline_at && (
                        <Chip size="small" icon={<ScheduleRounded sx={{ fontSize: 13 }} />}
                          label={`موعد: ${faDate(a.deadline_at, true)}`}
                          sx={{
                            height: 20, fontSize: '0.62rem', fontWeight: 700,
                            bgcolor: 'rgba(229,165,77,0.18)', color: '#ffd28a',
                            border: '1px solid rgba(229,165,77,0.5)',
                            '& .MuiChip-icon': { color: '#ffd28a' },
                          }} />
                      )}
                    </Stack>
                  </Box>
                </Box>
              ))}
            </Box>
          </Box>
        </Paper>
      )}

      {/* ── کارت‌های خدماتی نقش‌محور ── */}
      <Box sx={{ display: 'grid', gap: 1.2, mt: 1.6, gridTemplateColumns: { xs: '1fr 1fr', md: 'repeat(4, 1fr)' } }}>
        {cards.map((c) => (
          <Paper key={c.title} elevation={0} component={RouterLink} to={c.to}
            sx={{
              display: 'flex', flexDirection: 'column', gap: 0.8, p: 1.6, textDecoration: 'none', color: 'inherit',
              border: '1px solid ' + brand.divider, borderRadius: 3, minHeight: 128, bgcolor: c.privacy ? '#faf5eb' : 'background.paper',
              ...lift, cursor: 'pointer',
            }}>
            <Stack direction="row" spacing={1.2} alignItems="flex-start">
              <Box sx={{ width: 46, height: 46, flexShrink: 0, borderRadius: '50%', display: 'grid', placeItems: 'center', bgcolor: c.privacy ? 'transparent' : c.tint, color: c.accent }}>
                {c.icon}
              </Box>
              <Box sx={{ minWidth: 0 }}>
                <Typography sx={{ fontWeight: 800, fontSize: '0.92rem', lineHeight: 1.55 }}>{c.title}</Typography>
                {c.privacy ? (
                  <Stack sx={{ mt: 0.5 }} spacing={0.3}>
                    {['حداقل دسترسی به اطلاعات', 'کنترل پرداخت و تحویل', 'بازار ویژه اعضای برج'].map((li) => (
                      <Stack key={li} direction="row" spacing={0.5} alignItems="center">
                        <CheckCircleRounded sx={{ fontSize: 13, color: '#147b69' }} />
                        <Typography variant="caption" color="text.secondary">{li}</Typography>
                      </Stack>
                    ))}
                  </Stack>
                ) : (
                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.4 }}>{c.desc}</Typography>
                )}
              </Box>
            </Stack>
            {(c.stat || !c.privacy) && (
              <Typography variant="caption" sx={{ mt: 'auto', alignSelf: 'flex-end', color: '#11656d', fontWeight: 700 }}>
                {c.stat || 'مشاهده'} ←
              </Typography>
            )}
          </Paper>
        ))}
      </Box>

      {/* ── ویجت‌های آماری ── */}
      <Box sx={{ display: 'grid', gap: 1.2, mt: 1.6, gridTemplateColumns: { xs: '1fr', md: '0.97fr 1.04fr 1.04fr' } }}>
        {/* آخرین سفارش‌ها */}
        <Paper elevation={0} sx={{ p: 1.6, border: '1px solid ' + brand.divider, borderRadius: 3, minHeight: 280, display: 'flex', flexDirection: 'column', gap: 1 }}>
          <Stack direction="row" spacing={1} alignItems="center">
            <InsightsRounded sx={{ fontSize: 19 }} />
            <Typography sx={{ fontWeight: 800, fontSize: '0.95rem' }}>آخرین سفارش‌ها</Typography>
          </Stack>
          {!recentSource || recentSource.rows.length === 0 ? (
            <EmptyBox title="هنوز سفارشی ثبت نشده" hint="از فروشگاه برج شروع کنید." />
          ) : (
            <Stack spacing={0.8}>
              {recentSource.rows.map((o) => (
                <Box key={`${o.id}-${o.sub_number ?? ''}`} component={RouterLink} to={`${recentSource.link}/${o.id}`}
                  sx={{ display: 'grid', gridTemplateColumns: '40px 1fr auto', gap: 1, alignItems: 'center', p: 0.8, border: '1px solid ' + brand.divider, borderRadius: 2.5, textDecoration: 'none', color: 'inherit', ...lift, cursor: 'pointer' }}>
                  <Box sx={{ height: 38, borderRadius: 1.5, bgcolor: '#f4eee3', display: 'grid', placeItems: 'center', overflow: 'hidden' }}>
                    {o.first_item_image ? <Box component="img" src={o.first_item_image} sx={{ width: '100%', height: '100%', objectFit: 'cover' }} /> : <ShoppingBag sx={{ fontSize: 20, color: '#a47645' }} />}
                  </Box>
                  <Box sx={{ minWidth: 0 }}>
                    <Typography variant="caption" fontWeight={800} sx={{ display: 'block', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {o.first_item_title || o.order_number || o.sub_number}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">{o.seller_name || faDate(o.created_at, false)}</Typography>
                  </Box>
                  <Stack alignItems="center" spacing={0.4}>
                    <StatusChip status={o.status} small />
                    <Typography variant="caption" color="text.secondary">{toman(o.total_rials)}</Typography>
                  </Stack>
                </Box>
              ))}
            </Stack>
          )}
          <Box component={RouterLink} to={recentSource?.link ?? '/orders'} sx={{ mt: 'auto', alignSelf: 'flex-end', color: '#11656d', fontWeight: 700, textDecoration: 'none', fontSize: '0.8rem', ...lift, cursor: 'pointer' }}>
            مشاهده همه ←
          </Box>
        </Paper>

        {/* پیگیری / صف‌ها */}
        <Paper elevation={0} sx={{ p: 1.6, border: '1px solid ' + brand.divider, borderRadius: 3, minHeight: 280, display: 'flex', flexDirection: 'column', gap: 1 }}>
          <Stack direction="row" spacing={1} alignItems="center">
            <LocalShippingRounded sx={{ fontSize: 19 }} />
            <Typography sx={{ fontWeight: 800, fontSize: '0.95rem' }}>{trackTitle}</Typography>
          </Stack>
          {trackBody}
          <Box component={RouterLink} to={d?.buyer?.tracking ? `/orders/${d.buyer.tracking.id}` : isOperator ? '/node-ops' : isSeller ? '/seller-orders' : '/orders'}
            sx={{ mt: 'auto', alignSelf: 'flex-end', color: '#11656d', fontWeight: 700, textDecoration: 'none', fontSize: '0.8rem', ...lift, cursor: 'pointer' }}>
            مشاهده جزئیات ←
          </Box>
        </Paper>

        {/* دونات نقش‌محور */}
        <Paper elevation={0} sx={{ p: 1.6, border: '1px solid ' + brand.divider, borderRadius: 3, minHeight: 280, display: 'flex', flexDirection: 'column', gap: 1 }}>
          <Stack direction="row" spacing={1} alignItems="center">
            <GroupsRounded sx={{ fontSize: 19 }} />
            <Typography sx={{ fontWeight: 800, fontSize: '0.95rem' }}>{donut?.label || 'وضعیت'} شما</Typography>
          </Stack>
          <Typography variant="caption" color="text.secondary">
            {donut?.kind === 'node_queues' ? 'وضعیت گروه‌های اجرای گرهٔ شما' : donut?.kind === 'seller_orders' ? 'وضعیت سفارش‌های دریافتی فروشگاه شما' : donut?.kind === 'orders' && isAdmin ? 'وضعیت سفارش‌های کل بازار' : 'وضعیت سفارش‌های شما'}
          </Typography>
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'space-around', gap: 2, flexWrap: 'wrap' }}>
            <Box sx={{
              width: 132, height: 132, borderRadius: '50%', display: 'grid', placeItems: 'center', background: donutBg,
            }}>
              <Box sx={{ width: '62%', height: '62%', borderRadius: '50%', bgcolor: 'background.paper', display: 'grid', placeContent: 'center', textAlign: 'center' }}>
                <Typography sx={{ fontWeight: 900, fontSize: '1.3rem', lineHeight: 1.2 }}>{total.toLocaleString('fa-IR')}</Typography>
                <Typography variant="caption" color="text.secondary">{donut?.label || 'مورد'}</Typography>
              </Box>
            </Box>
            <Stack spacing={1}>
              {legendItems.map((s) => (
                <Stack key={s.key} direction="row" spacing={0.8} alignItems="center">
                  <Box sx={{ width: 8, height: 8, borderRadius: '50%', bgcolor: s.color, flexShrink: 0 }} />
                  <Box>
                    <Typography variant="caption" fontWeight={700}>{statusLabel(s.key)}{s.from !== undefined && s.to !== undefined && total ? ` — ${Math.round(s.to - s.from).toLocaleString('fa-IR')}٪` : ''}</Typography>
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>{Number(s.count).toLocaleString('fa-IR')} مورد</Typography>
                  </Box>
                </Stack>
              ))}
              {total === 0 && <Typography variant="caption" color="text.secondary">هنوز داده‌ای ثبت نشده</Typography>}
            </Stack>
          </Box>
        </Paper>
      </Box>

      {/* ── فووتر مزایا ── */}
      <Paper elevation={0} sx={{ mt: 1.6, mb: 2, p: 1.4, border: '1px solid ' + brand.divider, borderRadius: 3, display: 'grid', gap: 1, gridTemplateColumns: { xs: '1fr 1fr', md: 'repeat(4, 1fr)' } }}>
        {([
          { to: '/market', title: 'حمایت از فروشندگان محلی', hint: 'تقویت اقتصاد محله', icon: <RocketLaunchRounded /> },
          { to: '/charter', title: 'قیمت منصفانه', hint: 'قیمت روشن پیش از خرید', icon: <PriceCheckRounded /> },
          { to: '/orders', title: 'تحویل سریع و مطمئن', hint: 'مسیر تحویل به انتخاب شما', icon: <LocalShippingRounded /> },
          { to: '/disputes', title: 'کیفیت قابل پیگیری', hint: 'شرایط عرضه و مسیر رسیدگی', icon: <ShieldRounded /> },
        ] as const).map((b) => (
          <Box key={b.title} component={RouterLink} to={b.to}
            sx={{ display: 'flex', alignItems: 'center', gap: 1.2, justifyContent: { xs: 'flex-start', md: 'center' }, p: 1, borderRadius: 2.5, textDecoration: 'none', color: 'inherit', ...lift, cursor: 'pointer' }}>
            <Box sx={{ color: '#12556c', '& svg': { fontSize: 28 } }}>{b.icon}</Box>
            <Box>
              <Typography variant="caption" fontWeight={800} sx={{ display: 'block' }}>{b.title}</Typography>
              <Typography variant="caption" color="text.secondary">{b.hint}</Typography>
            </Box>
          </Box>
        ))}
      </Paper>
    </Box>
  )
}
