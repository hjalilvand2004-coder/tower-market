"""سرویس کیف پول و اعتبار خرید — تبدیل پول به اعتبار، خرید نقدی/اعتباری، بازپرداخت.

قواعد سند مالی:
- شارژ کیف پول (topup) وجه ساکن را از «حساب بیرونی/درگاه» به «وجوه متعلق به خریداران»
  می‌برد — این پول هرگز درآمد برج نیست و جدا از وجوه فروشندگان نگه داشته می‌شود.
- پرداخت سفارش با کیف پول از همان مسیر استاندارد Payment→verify می‌گذرد تا دفتر مالی
  (buyer_funds → escrow)، رخداد حسابداری، اعلان‌ها و ممیزی دقیقاً مثل پرداخت درگاه باشد.
- خرید اعتباری = مصرف سقف تعیین‌شده توسط مدیریت برج؛ موجودی نقدی هرگز منفی نمی‌شود.
- بازگشت وجهِ پرداخت‌های کیف‌پولی: ابتدا اعتبار مصرف‌شده جبران، باقی به موجودی نقدی.
- هر تراکنش ماندهٔ پس از عملیات را ثبت می‌کند (قابلیت بازتولید و ممیزی).
"""
import secrets
from datetime import timedelta

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.errors import Conflict, Gone, NotFound, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (IntegrationDirection, IntegrationEvent, IntegrationEventStatus,
                        LedgerAccount, Membership, MembershipStatus, Order, OrderStatus,
                        Payment, PaymentStatus, TopupStatus, User, WalletAccount, WalletStatus,
                        WalletTopup, WalletTransaction, WalletTxKind)
from app.services import audit_service, notification_service, payment_service

MIN_TOPUP_RIALS = 50_000        # حداقل شارژ هر بار
MAX_TOPUP_RIALS = 500_000_000   # حداکثر شارژ هر بار
TOPUP_DEADLINE_MINUTES = 30

KIND_LABELS_FA = {
    WalletTxKind.topup: "شارژ کیف پول",
    WalletTxKind.purchase: "خرید از موجودی",
    WalletTxKind.credit_purchase: "خرید اعتباری",
    WalletTxKind.repay: "بازپرداخت اعتبار",
    WalletTxKind.refund_in: "بازگشت وجه به کیف پول",
    WalletTxKind.charge: "پرداخت شارژ ساختمان",
    WalletTxKind.admin_adjust: "اصلاح دستی مدیر",
}


def get_or_create_wallet(db: Session, market_id: int, user_id: int) -> WalletAccount:
    """کیف پول عضو فعال — در نخستین نیاز خودکار ساخته می‌شود (سقف اعتبار: صفر)."""
    w = db.query(WalletAccount).filter(
        WalletAccount.market_id == market_id, WalletAccount.user_id == user_id).first()
    if w is not None:
        return w
    m = db.query(Membership).filter(
        Membership.market_id == market_id, Membership.user_id == user_id,
        Membership.status == MembershipStatus.active).first()
    if m is None:
        raise PermissionDenied("کیف پول فقط برای عضو فعال برج ساخته می‌شود")
    w = WalletAccount(market_id=market_id, user_id=user_id)
    db.add(w)
    db.flush()
    return w


def available_credit(wallet: WalletAccount) -> int:
    """اعتبار در دسترس = سقف تعیین‌شده − مصرف جاری (حد قابل استفادهٔ خرید اعتباری)."""
    return max(wallet.credit_limit_rials - wallet.credit_used_rials, 0)


# ── شارژ کیف پول: تبدیل پول به اعتبار قابل‌خرید ──

def create_topup(db: Session, market_id: int, user: User, *, amount_rials: int) -> WalletTopup:
    if not (MIN_TOPUP_RIALS <= amount_rials <= MAX_TOPUP_RIALS):
        raise ValidationError(f"مبلغ شارژ باید بین {MIN_TOPUP_RIALS:,} تا {MAX_TOPUP_RIALS:,} ریال باشد")
    get_or_create_wallet(db, market_id, user.id)
    t = WalletTopup(
        market_id=market_id, user_id=user.id, amount_rials=amount_rials,
        provider="mock",  # درگاه واقعی: redirect به درگاه + authority
        provider_ref=f"WALLET-{secrets.token_hex(8).upper()}",
        expires_at=now_utc() + timedelta(minutes=TOPUP_DEADLINE_MINUTES),
    )
    db.add(t)
    db.flush()
    audit_service.log_action(db, action="wallet.topup_create", market_id=market_id, actor=user,
                             entity_type="wallet_topup", entity_id=t.id,
                             after={"amount_rials": amount_rials})
    return t


def verify_topup(db: Session, topup: WalletTopup, *, simulate: str | None = None,
                 ip: str | None = None) -> dict:
    """تأیید شارژ — کاملاً idempotent؛ callback تکراری پاسخ قبلی را برمی‌گرداند."""
    topup.callback_count += 1
    if topup.status == TopupStatus.success:
        return {"status": "already_processed", "topup_id": topup.id,
                "topup_status": TopupStatus.success}
    if topup.status == TopupStatus.expired:
        raise Gone("مهلت پرداخت شارژ گذشته است")
    if topup.status == TopupStatus.failed:
        raise Conflict("این شارژ قبلاً ناموفق بوده؛ درخواست جدید بدهید")
    if topup.expires_at < now_utc():
        topup.status = TopupStatus.expired
        raise Gone("مهلت پرداخت شارژ گذشته است")
    if simulate == "fail":
        topup.status = TopupStatus.failed
        topup.error_note = "شبیه‌سازی پرداخت ناموفق"
        raise Conflict("پرداخت شارژ ناموفق بود")

    wallet = get_or_create_wallet(db, topup.market_id, topup.user_id)
    if wallet.status != WalletStatus.active:
        topup.status = TopupStatus.failed
        topup.error_note = "کیف پول در وضعیت انجماد است"
        raise Conflict("کیف پول شما موقتاً منجمد است؛ با مدیریت برج تماس بگیرید")

    # قفل اتمیک وضعیت — فقط نخستین فراخوانی pending → success
    res = db.execute(
        update(WalletTopup)
        .where(WalletTopup.id == topup.id, WalletTopup.status == TopupStatus.pending)
        .values(status=TopupStatus.success, paid_at=now_utc())
    )
    if res.rowcount == 0:
        db.flush()
        return {"status": "already_processed", "topup_id": topup.id,
                "topup_status": db.get(WalletTopup, topup.id).status}

    wallet.balance_rials += topup.amount_rials
    db.add(WalletTransaction(
        market_id=topup.market_id, wallet_id=wallet.id, kind=WalletTxKind.topup,
        direction="in", amount_rials=topup.amount_rials,
        balance_after=wallet.balance_rials, credit_used_after=wallet.credit_used_rials,
        topup_id=topup.id, note=f"شارژ از درگاه {topup.provider} — شناسهٔ {topup.provider_ref}"))
    # دفتر مالی جدا: پول از حساب بیرونی (درگاه) → وجوه متعلق به خریداران (نه درآمد برج)
    db.flush()
    db.add(IntegrationEvent(
        provider=topup.provider, direction=IntegrationDirection.outbound,
        event_type="wallet.topup.captured", ref_id=topup.id,
        payload={"topup_id": topup.id, "user_id": topup.user_id,
                 "amount_rials": topup.amount_rials, "provider_ref": topup.provider_ref},
        status=IntegrationEventStatus.pending, created_at=now_utc()))
    from app.services import governance_service
    governance_service.post_entry(
        db, topup.market_id, group=f"wallet-topup:{topup.provider_ref}",
        from_account=LedgerAccount.external_bank, to_account=LedgerAccount.buyer_funds,
        amount=topup.amount_rials, note="شارژ کیف پول ساکن",
        entity_type="wallet_topup", entity_id=topup.id)
    notification_service.notify(
        db, topup.user_id, type="wallet.topup", market_id=topup.market_id,
        title="شارژ کیف پول موفق",
        body=f"مبلغ {topup.amount_rials:,} ریال به اعتبار کیف پول شما اضافه شد.")
    audit_service.log_action(db, action="wallet.topup_verify", market_id=topup.market_id,
                             entity_type="wallet_topup", entity_id=topup.id,
                             after={"amount_rials": topup.amount_rials}, ip=ip)
    db.flush()
    return {"status": "success", "topup_id": topup.id, "topup_status": TopupStatus.success,
            "balance_rials": wallet.balance_rials}


# ── پرداخت سفارش با کیف پول (نقدی + اعتباری) ──

def pay_order(db: Session, order: Order, *, actor: User, ip: str | None = None) -> dict:
    """پرداخت سفارش از کیف پول — ابتدا موجودی نقدی، مابه‌التفاوت از سقف اعتبار.

    کل عملیات با یک UPDATE اتمیک انجام می‌شود؛ اگر موجودی/اعتبار کافی نباشد هیچ
    تغییری ثبت نمی‌شود. اثر مالی سفارش از مسیر استاندارد verify_payment می‌گذرد.
    """
    if order.status != OrderStatus.pending_payment:
        raise Conflict("این سفارش در وضعیت پرداخت نیست")
    if order.buyer_id != actor.id:
        raise PermissionDenied("فقط خریدار می‌تواند سفارش را بپردازد")
    wallet = get_or_create_wallet(db, order.market_id, actor.id)
    if wallet.status != WalletStatus.active:
        raise Conflict("کیف پول شما موقتاً منجمد است؛ با مدیریت برج تماس بگیرید")

    total = order.total_rials
    if total <= 0:
        raise Conflict("مبلغ سفارش نامعتبر است")
    use_balance = min(wallet.balance_rials, total)
    use_credit = total - use_balance
    if use_credit > available_credit(wallet):
        raise Conflict("موجودی و اعتبار در دسترس کیف پول کافی نیست — ابتدا کیف پول را شارژ کنید یا سقف اعتبار را از مدیریت بخواهید")

    # بدهی اتمیک: موجودی کافی + سقف اعتبار کافی — وگرنه هیچ رکوردی تغییر نمی‌کند
    res = db.execute(
        update(WalletAccount)
        .where(WalletAccount.id == wallet.id,
               WalletAccount.balance_rials >= use_balance,
               (WalletAccount.credit_limit_rials - WalletAccount.credit_used_rials) >= use_credit,
               WalletAccount.status == WalletStatus.active)
        .values(balance_rials=WalletAccount.balance_rials - use_balance,
                credit_used_rials=WalletAccount.credit_used_rials + use_credit)
    )
    db.flush()
    if res.rowcount == 0:
        raise Conflict("موجودی و اعتبار در دسترس کافی نیست")

    db.refresh(wallet)
    # پرداخت‌های درگاهِ در انتظار همین سفارش منقضی می‌شوند (روش پرداخت تعویض می‌شود)
    db.execute(
        update(Payment)
        .where(Payment.order_id == order.id, Payment.status == PaymentStatus.pending)
        .values(status=PaymentStatus.expired,
                error_note="جایگزین‌شده با پرداخت از کیف پول"))

    payment = Payment(
        order_id=order.id, provider="wallet",
        provider_ref=f"WTX-{secrets.token_hex(8).upper()}",
        amount_rials=total, status=PaymentStatus.pending,
        expires_at=now_utc() + timedelta(minutes=5))
    db.add(payment)
    db.flush()
    result = payment_service.verify_payment(db, payment, ip=ip)

    note = ("پرداخت سفارش با کیف پول"
            if use_credit == 0
            else f"پرداخت سفارش — نقدی {use_balance:,} + اعتباری {use_credit:,} ریال")
    db.add(WalletTransaction(
        market_id=order.market_id, wallet_id=wallet.id,
        kind=WalletTxKind.credit_purchase if use_credit > 0 else WalletTxKind.purchase,
        direction="out", amount_rials=total,
        balance_after=wallet.balance_rials, credit_used_after=wallet.credit_used_rials,
        order_id=order.id, note=note))
    if use_credit > 0:
        notification_service.notify(
            db, actor.id, type="wallet.credit", market_id=order.market_id,
            title="خرید اعتباری ثبت شد",
            body=f"{use_credit:,} ریال از سقف اعتبار شما مصرف شد؛ "
                 f"باقی‌ماندهٔ قابل مصرف: {available_credit(wallet):,} ریال.")
    db.flush()
    return {"status": "success", "payment_id": payment.id, "order_id": order.id,
            "balance_rials": wallet.balance_rials, "credit_used_rials": wallet.credit_used_rials,
            "used_balance_rials": use_balance, "used_credit_rials": use_credit,
            "order_status": result.get("order_status")}


def receive_refund(db: Session, payment: Payment, amount_rials: int) -> None:
    """بازگشت وجه پرداخت کیف‌پولی — ابتدا جبران اعتبار مصرف‌شده، باقی به موجودی."""
    wallet = db.query(WalletAccount).join(Order, Order.buyer_id == WalletAccount.user_id).filter(
        WalletAccount.market_id == Order.market_id, Order.id == payment.order_id).first()
    if wallet is None:
        return
    to_credit = min(amount_rials, wallet.credit_used_rials)
    to_balance = amount_rials - to_credit
    res = db.execute(
        update(WalletAccount)
        .where(WalletAccount.id == wallet.id,
               WalletAccount.credit_used_rials >= to_credit)
        .values(credit_used_rials=WalletAccount.credit_used_rials - to_credit,
                balance_rials=WalletAccount.balance_rials + to_balance)
    )
    if res.rowcount == 0:
        db.flush()
        return
    db.refresh(wallet)
    db.add(WalletTransaction(
        market_id=wallet.market_id, wallet_id=wallet.id, kind=WalletTxKind.refund_in,
        direction="in", amount_rials=amount_rials,
        balance_after=wallet.balance_rials, credit_used_after=wallet.credit_used_rials,
        order_id=payment.order_id,
        note=f"بازگشت وجه سفارش — جبران اعتبار {to_credit:,} + موجودی {to_balance:,} ریال"))
    notification_service.notify(
        db, wallet.user_id, type="wallet.refund", market_id=wallet.market_id,
        title="بازگشت وجه به کیف پول",
        body=f"مبلغ {amount_rials:,} ریال به کیف پول شما بازگشت داده شد.")
    db.flush()


def spend_from_balance(db: Session, market_id: int, actor: User, *, amount_rials: int,
                       kind: str, note: str | None = None) -> dict:
    """برداشت از موجودی نقدی کیف پول (بدون اعتبار) — اتمیک؛ برای پرداخت شارژ و غیره.

    اگر موجودی کافی نباشد یا کیف منجمد باشد هیچ تغییری ثبت نمی‌شود.
    """
    wallet = get_or_create_wallet(db, market_id, actor.id)
    if wallet.status != WalletStatus.active:
        raise Conflict("کیف پول شما موقتاً منجمد است؛ با مدیریت برج تماس بگیرید")
    if amount_rials <= 0:
        raise ValidationError("مبلغ نامعتبر است")
    res = db.execute(
        update(WalletAccount)
        .where(WalletAccount.id == wallet.id,
               WalletAccount.balance_rials >= amount_rials,
               WalletAccount.status == WalletStatus.active)
        .values(balance_rials=WalletAccount.balance_rials - amount_rials)
    )
    db.flush()
    if res.rowcount == 0:
        raise Conflict("موجودی کیف پول کافی نیست — ابتدا شارژ کنید")
    db.refresh(wallet)
    tx = WalletTransaction(
        market_id=market_id, wallet_id=wallet.id, kind=kind, direction="out",
        amount_rials=amount_rials, balance_after=wallet.balance_rials,
        credit_used_after=wallet.credit_used_rials, note=note)
    db.add(tx)
    db.flush()
    audit_service.log_action(db, action=f"wallet.spend.{kind}", market_id=market_id,
                             actor=actor, entity_type="wallet_account", entity_id=wallet.id,
                             after={"amount_rials": amount_rials, "kind": kind, "note": note})
    return {"tx_id": tx.id, "balance_rials": wallet.balance_rials}


# ── بازپرداخت اعتبار از موجودی ──

def repay_credit(db: Session, market_id: int, actor: User, *, amount_rials: int) -> dict:
    wallet = get_or_create_wallet(db, market_id, actor.id)
    if wallet.status != WalletStatus.active:
        raise Conflict("کیف پول شما موقتاً منجمد است")
    if amount_rials <= 0:
        raise ValidationError("مبلغ نامعتبر است")
    if wallet.credit_used_rials <= 0:
        raise Conflict("اعتبار مصرف‌شده‌ای برای بازپرداخت ندارید")
    amount = min(amount_rials, wallet.credit_used_rials)
    if wallet.balance_rials < amount:
        raise Conflict("موجودی کیف پول برای بازپرداخت کافی نیست — ابتدا شارژ کنید")
    res = db.execute(
        update(WalletAccount)
        .where(WalletAccount.id == wallet.id,
               WalletAccount.balance_rials >= amount,
               WalletAccount.credit_used_rials >= amount)
        .values(balance_rials=WalletAccount.balance_rials - amount,
                credit_used_rials=WalletAccount.credit_used_rials - amount)
    )
    db.flush()
    if res.rowcount == 0:
        raise Conflict("موجودی کافی نیست")
    db.refresh(wallet)
    db.add(WalletTransaction(
        market_id=market_id, wallet_id=wallet.id, kind=WalletTxKind.repay,
        direction="out", amount_rials=amount,
        balance_after=wallet.balance_rials, credit_used_after=wallet.credit_used_rials,
        note="بازپرداخت اعتبار از موجودی نقدی"))
    audit_service.log_action(db, action="wallet.repay", market_id=market_id, actor=actor,
                             entity_type="wallet_account", entity_id=wallet.id,
                             after={"amount_rials": amount})
    db.flush()
    return {"repaid_rials": amount, "balance_rials": wallet.balance_rials,
            "credit_used_rials": wallet.credit_used_rials}


# ── مدیریت: سقف اعتبار، انجماد، اصلاح دستی (همه با دلیل و ممیزی) ──

def _require_officer(db: Session, market_id: int, actor: User) -> None:
    from app.models import MarketRole, RoleAssignment
    if actor.is_super_admin:
        return
    ra = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id, RoleAssignment.user_id == actor.id,
        RoleAssignment.role == MarketRole.market_admin,
        RoleAssignment.is_active == True).first()  # noqa: E712
    if ra is None:
        raise PermissionDenied("این عملیات نیازمند نقش مدیر برج است")


def set_credit_limit(db: Session, market_id: int, actor: User, *, user_id: int,
                     limit_rials: int, reason: str) -> WalletAccount:
    """تعیین سقف خرید اعتباری — تصمیم مستند مدیریت برج؛ سقف بزرگ‌تر = ریسک اعتباری برج."""
    _require_officer(db, market_id, actor)
    if limit_rials < 0 or limit_rials > 2_000_000_000:
        raise ValidationError("سقف اعتبار نامعتبر است (۰ تا ۲ میلیارد ریال)")
    if len(reason.strip()) < 10:
        raise ValidationError("ثبت دلیل تفصیلی تعیین سقف اعتبار الزامی است")
    wallet = get_or_create_wallet(db, market_id, user_id)
    before = wallet.credit_limit_rials
    wallet.credit_limit_rials = limit_rials
    audit_service.log_action(db, action="wallet.set_credit_limit", market_id=market_id,
                             actor=actor, entity_type="wallet_account", entity_id=wallet.id,
                             before={"credit_limit_rials": before},
                             after={"credit_limit_rials": limit_rials, "reason": reason})
    notification_service.notify(
        db, user_id, type="wallet.credit", market_id=market_id,
        title="سقف اعتبار خرید شما تغییر کرد",
        body=f"سقف اعتبار خرید شما به {limit_rials:,} ریال تعیین شد. دلیل: {reason.strip()[:200]}")
    db.flush()
    return wallet


def set_status(db: Session, market_id: int, actor: User, *, user_id: int,
               status: WalletStatus, reason: str) -> WalletAccount:
    """انجماد/رفع انجماد — موجودی و اعتبار حفظ می‌شود؛ فقط عملیات جدید مسدود می‌شود."""
    _require_officer(db, market_id, actor)
    if len(reason.strip()) < 10:
        raise ValidationError("ثبت دلیل انجماد/رفع انجماد الزامی است")
    wallet = get_or_create_wallet(db, market_id, user_id)
    before = wallet.status
    wallet.status = str(status)
    wallet.status_note = reason.strip()[:300]
    audit_service.log_action(db, action=f"wallet.{status}", market_id=market_id,
                             actor=actor, entity_type="wallet_account", entity_id=wallet.id,
                             before={"status": before}, after={"status": str(status), "reason": reason})
    db.flush()
    return wallet


def admin_adjust(db: Session, market_id: int, actor: User, *, user_id: int,
                 amount_rials: int, direction: str, reason: str) -> WalletAccount:
    """اصلاح دستی موجودی — فقط با دلیل مستند و ممیزی کامل؛ هیچ اصلاح بی‌دلیل نیست."""
    _require_officer(db, market_id, actor)
    if direction not in ("in", "out"):
        raise ValidationError("جهت اصلاح نامعتبر است")
    if amount_rials <= 0:
        raise ValidationError("مبلغ اصلاح باید مثبت باشد")
    if len(reason.strip()) < 10:
        raise ValidationError("ثبت دلیل تفصیلی اصلاح دستی الزامی است")
    wallet = get_or_create_wallet(db, market_id, user_id)
    if direction == "out" and wallet.balance_rials < amount_rials:
        raise Conflict("موجودی کیف پول برای کسر کافی نیست")
    res = db.execute(
        update(WalletAccount)
        .where(WalletAccount.id == wallet.id,
               WalletAccount.balance_rials >= (amount_rials if direction == "out" else 0))
        .values(balance_rials=WalletAccount.balance_rials + (amount_rials if direction == "in" else -amount_rials))
    )
    db.flush()
    if res.rowcount == 0:
        raise Conflict("اصلاح انجام نشد — موجودی کافی نیست")
    db.refresh(wallet)
    db.add(WalletTransaction(
        market_id=market_id, wallet_id=wallet.id, kind=WalletTxKind.admin_adjust,
        direction=direction, amount_rials=amount_rials,
        balance_after=wallet.balance_rials, credit_used_after=wallet.credit_used_rials,
        note=f"اصلاح دستی مدیر — {reason.strip()[:200]}", created_by_id=actor.id))
    audit_service.log_action(db, action="wallet.admin_adjust", market_id=market_id,
                             actor=actor, entity_type="wallet_account", entity_id=wallet.id,
                             after={"direction": direction, "amount_rials": amount_rials,
                                    "reason": reason})
    db.flush()
    return wallet


def list_transactions(db: Session, market_id: int, wallet_id: int, *, page: int = 1,
                      page_size: int = 20) -> list[WalletTransaction]:
    return db.query(WalletTransaction).filter(
        WalletTransaction.market_id == market_id,
        WalletTransaction.wallet_id == wallet_id,
    ).order_by(WalletTransaction.id.desc()).offset((page - 1) * page_size).limit(page_size).all()


def serialize_wallet(wallet: WalletAccount) -> dict:
    return {
        "id": wallet.id, "market_id": wallet.market_id, "user_id": wallet.user_id,
        "balance_rials": wallet.balance_rials,
        "credit_limit_rials": wallet.credit_limit_rials,
        "credit_used_rials": wallet.credit_used_rials,
        "credit_available_rials": available_credit(wallet),
        "status": wallet.status, "status_note": wallet.status_note,
        "updated_at": wallet.updated_at.isoformat(),
    }


def serialize_transaction(t: WalletTransaction) -> dict:
    return {
        "id": t.id, "kind": t.kind, "kind_label": KIND_LABELS_FA.get(t.kind, t.kind),
        "direction": t.direction, "amount_rials": t.amount_rials,
        "balance_after": t.balance_after, "credit_used_after": t.credit_used_after,
        "order_id": t.order_id, "note": t.note,
        "created_at": t.created_at.isoformat(),
    }
