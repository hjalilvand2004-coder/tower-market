/** قالب‌بندی فارسی: مبلغ (تومان)، تاریخ شمسی و برچسب وضعیت‌ها */

export function toman(rials: number | null | undefined): string {
  if (rials == null) return '—'
  return `${(rials / 10).toLocaleString('fa-IR')} تومان`
}

export function faDate(iso: string | null | undefined, withTime = true): string {
  if (!iso) return '—'
  try {
    const d = new Date(iso)
    return new Intl.DateTimeFormat('fa-IR', {
      dateStyle: 'medium',
      ...(withTime ? { timeStyle: 'short' } : {}),
    }).format(d)
  } catch {
    return iso
  }
}

export const DELIVERY_METHOD_LABELS: Record<string, string> = {
  door: 'تحویل درب واحد',
  lobby: 'لابی برج',
  pickup: 'دریافت از فروشنده',
  agent: 'تحویل توسط نماینده',
}

export const SUPPLY_SOURCE_LABELS: Record<string, string> = {
  seller_own: 'موجودی شخصی فروشنده',
  supply_chain: 'تأمین از زنجیرهٔ تأمین',
}

export const STATUS_LABELS: Record<string, string> = {
  // عضویت
  pending: 'در انتظار بررسی',
  active: 'فعال',
  rejected: 'ردشده',
  suspended: 'تعلیق‌شده',
  terminated: 'خاتمه‌یافته',
  // عرضه
  draft: 'پیش‌نویس',
  pending_review: 'در انتظار تأیید',
  approved: 'تأییدشده',
  paused: 'توقف موقت',
  ended: 'پایان عرضه',
  // سفارش
  pending_payment: 'در انتظار پرداخت',
  paid: 'پرداخت‌شده',
  processing: 'در حال انجام',
  completed: 'تکمیل‌شده',
  cancelled: 'لغوشده',
  expired: 'منقضی‌شده',
  // زیرسفارش
  pending_accept: 'در انتظار پذیرش فروشنده',
  accepted: 'پذیرفته‌شده',
  preparing: 'در حال آماده‌سازی',
  ready: 'آمادهٔ تحویل',
  delivered: 'تحویل‌شده',
  // پرداخت
  success: 'موفق',
  failed: 'ناموفق',
  partially_refunded: 'بازپرداخت جزئی',
  refunded: 'بازپرداخت‌شده',
  // تحویل
  assigned: 'تخصیص‌یافته',
  picked: 'دریافت‌شده',
  // تسویه/شکایت/تأمین
  settled: 'تسویه‌شده',
  open: 'باز',
  resolved: 'رسیدگی‌شده',
  auto_reserve: 'رزرو از موجودی فروشنده',
  pending_supply: 'در انتظار تأمین',
  supplied: 'تأمین‌شده',
  // اعلان‌ها/نقش‌ها
  buyer: 'خریدار',
  seller: 'فروشنده',
  market_admin: 'مدیر برج',
  delivery_agent: 'نمایندهٔ تحویل',
}

export function statusLabel(s: string | null | undefined): string {
  if (!s) return '—'
  return STATUS_LABELS[s] ?? s
}

export const STATUS_COLORS: Record<string, 'default' | 'primary' | 'secondary' | 'success' | 'error' | 'info' | 'warning'> = {
  pending: 'warning',
  pending_payment: 'warning',
  pending_accept: 'warning',
  pending_review: 'warning',
  pending_supply: 'warning',
  draft: 'default',
  rejected: 'error',
  failed: 'error',
  suspended: 'error',
  terminated: 'error',
  cancelled: 'error',
  expired: 'error',
  active: 'success',
  success: 'success',
  delivered: 'success',
  completed: 'success',
  settled: 'success',
  approved: 'success',
  paid: 'success',
  ready: 'info',
  assigned: 'info',
  preparing: 'info',
  accepted: 'info',
  paused: 'secondary',
  ended: 'default',
  refunded: 'secondary',
  partially_refunded: 'secondary',
  supplied: 'success',
}
