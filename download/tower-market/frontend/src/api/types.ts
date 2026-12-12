/** انواع قرارداد با بک‌اند */

export interface User {
  id: number
  phone: string
  full_name: string | null
  is_super_admin: boolean
}

export interface RoleInfo {
  market_id: number | null
  role: 'buyer' | 'seller' | 'market_admin' | 'delivery_agent'
}

export interface MarketRules {
  commission_percent: number
  payment_deadline_minutes: number
  allow_reviews: boolean
  allow_supply_chain: boolean
  offer_edit_requires_reapproval: boolean
  delivery_methods: string[]
  currency: string
}

export interface Market {
  id: number
  code: string
  name: string
  address: string | null
  rules: MarketRules | null
  active_members?: number
}

export interface Membership {
  id: number
  market_id: number
  market_name: string
  market_code: string
  status: 'pending' | 'active' | 'rejected' | 'suspended' | 'terminated'
  unit_number: string | null
  full_name: string | null
  alias?: string | null
  requested_at: string
  note: string | null
}

export interface Offer {
  id: number
  market_id: number
  product_id: number
  title: string
  brand: string | null
  unit_label: string | null
  images: string[]
  variant_id: number | null
  variant_label: string | null
  description: string | null
  price_rials: number
  compare_at_price_rials: number | null
  min_order_qty: number
  max_order_qty: number | null
  supply_source: 'seller_own' | 'supply_chain'
  available_qty: number
  prep_hours: number
  delivery_methods: string[]
  delivery_fee_rials: number
  free_delivery_over_rials: number | null
  storage_conditions: string | null
  expiry_note: string | null
  status: string
  category_id: number | null
  seller: { id: number; display_name: string } | null
  seller_rating?: { avg: number; count: number } | null
  published_at: string | null
}

export interface Category {
  id: number
  name: string
  is_allowed: boolean
  parent_id: number | null
  sort: number
}

export interface CartSellerGroup {
  seller_profile_id: number
  items: {
    cart_item_id: number
    offer_id: number
    qty: number
    unit_price_rials: number
    total_price_rials: number
    in_stock: boolean
    available_qty: number
    supply_source: string
  }[]
  subtotal_rials: number
  delivery_fee_rials: number
}

export interface CartSummary {
  cart_id: number
  sellers: CartSellerGroup[]
  total_rials: number
}

export interface OrderItem {
  id: number
  offer_id: number
  title: string
  variant_label: string | null
  unit_label: string | null
  image_url: string | null
  qty: number
  unit_price_rials: number
  total_price_rials: number
  supply_source: string
  supply_status: string
  supply_external_ref: string | null
}

export interface DeliveryInfo {
  id: number
  method: string
  status: string
  address_text: string | null
  unit_number: string | null
  contact_name: string | null
  contact_phone: string | null
  slot: string | null
  delivery_code: string | null
  attempts: number
  fail_reason: string | null
}

export interface SellerOrder {
  id: number
  order_id: number
  has_review?: boolean
  order_number: string | null
  sub_number: string
  status: string
  items_total_rials: number
  delivery_fee_rials: number
  total_rials: number
  buyer_id: number | null
  buyer_note: string | null
  seller: { id: number; display_name: string } | null
  items: OrderItem[]
  delivery: DeliveryInfo | null
  groups?: FulfillmentGroup[]
  accepted_at: string | null
  ready_at: string | null
  delivered_at: string | null
  close_reason: string | null
  created_at: string
  warnings?: string[]
}

export interface FulfillmentGroup {
  id: number
  seller_order_id: number
  service: string
  seq: number
  status: string
  node: { id: number; name: string; location_text: string | null; open_hours: Record<string, string> | null; is_active?: boolean } | null
  window?: { id: number; starts_at: string; ends_at: string; note: string | null; due_at: string | null } | null
  items: { order_item_id: number; title: string; qty: number; total_price_rials: number }[]
  fee_rials: number
  fee_payer: string | null
  pickup_code: string | null
  due_at: string | null
  ready_at: string | null
  delivered_at: string | null
  cancel_reason: string | null
  created_at: string
}

export interface PaymentInfo {
  id: number
  status: string
  amount_rials: number
  provider: string
  expires_at: string
}

export interface Order {
  id: number
  market_id: number
  order_number: string
  status: string
  subtotal_rials: number
  delivery_total_rials: number
  node_fee_total_rials?: number
  total_rials: number
  buyer_note: string | null
  buyer?: { id: number; phone: string; full_name: string | null; is_super_admin: boolean } | null
  payment: PaymentInfo | null
  seller_orders: SellerOrder[]
  paid_at: string | null
  created_at: string
}

export interface SellerPublic {
  id: number
  display_name: string
  description: string | null
  working_hours: Record<string, string> | null
  categories: string[]
  offers?: Offer[]
}

export interface Notification {
  id: number
  type: string
  title: string
  body: string | null
  payload: Record<string, unknown> | null
  read: boolean
  created_at: string
}

export interface Approval {
  id: number
  type: 'seller_application' | 'offer' | 'offer_change'
  status: string
  payload: Record<string, unknown> | null
  offer: Offer | null
  seller: {
    id: number
    display_name: string
    user: User
    proposed_categories: string[] | null
    description: string | null
    working_hours: Record<string, string> | null
  } | null
  requested_at: string
  note: string | null
}

export interface Settlement {
  id: number
  seller_order_id: number
  gross_rials: number
  commission_rials: number
  net_rials: number
  status: 'pending' | 'settled'
  period_label: string | null
  settled_at: string | null
  created_at: string
}

export interface Dispute {
  id: number
  order_id: number
  seller_order_id: number | null
  title: string
  description: string | null
  status: 'open' | 'resolved' | 'rejected'
  resolution: string | null
  against_seller: { id: number; display_name: string } | null
  created_at: string
}

export interface Paged<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  unread?: number
}

export interface Product {
  id: number
  title: string
  brand: string | null
  unit_label: string | null
  source: string
  external_product_id: string | null
  category_id: number | null
  images: string[]
}

export interface CatalogItem {
  external_product_id: string
  title: string
  category: string | null
  unit: string | null
  base_price_rials: number
  available_qty: number
  lead_time_hours: number
}

export interface Review {
  id: number
  rating: number
  text: string | null
  offer_id?: number
  product_id?: number
  buyer_name: string
  created_at: string
}
