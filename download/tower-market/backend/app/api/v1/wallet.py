"""API کیف پول و اعتبار — شارژ، تراکنش‌ها، بازپرداخت و کنترل‌های مدیر (همه با ممیزی)."""
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, require_active_member, require_market_admin
from app.core.errors import Conflict, NotFound, PermissionDenied
from app.core.idempotency import run_idempotent
from app.models import TopupStatus, User, WalletAccount, WalletStatus
from app.models.wallet import WalletTopup
from app.services import wallet_service

router = APIRouter(tags=["wallet"])


def _wallet_for(db: Session, market_id: int, user_id: int) -> WalletAccount:
    w = db.query(WalletAccount).filter(
        WalletAccount.market_id == market_id, WalletAccount.user_id == user_id).first()
    if w is None:
        raise NotFound("کیف پولی برای شما ساخته نشده است — با اولین شارژ ساخته می‌شود")
    return w


@router.get("/markets/{market_id}/me/wallet")
def my_wallet(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    """کیف پول من — موجودی، سقف اعتبار، اعتبار در دسترس و آخرین تراکنش‌ها."""
    require_active_member(market_id=market_id, db=db, user=user)
    w = wallet_service.get_or_create_wallet(db, market_id, user.id)
    txs = wallet_service.list_transactions(db, market_id, w.id, page=1, page_size=15)
    return {
        "wallet": wallet_service.serialize_wallet(w),
        "transactions": [wallet_service.serialize_transaction(t) for t in txs],
        "limits": {"min_topup_rials": wallet_service.MIN_TOPUP_RIALS,
                   "max_topup_rials": wallet_service.MAX_TOPUP_RIALS},
        "notes": [
            "شارژ کیف پول یعنی تبدیل پول به اعتبارِ قابل‌خرید؛ این وجه متعلق به شماست و هرگز درآمد برج نیست.",
            "خرید اعتباری فقط تا سقف تعیین‌شدهٔ مدیریت برج ممکن است و بازپرداخت آن از موجودی کیف پول انجام می‌شود.",
        ],
    }


class TopupIn(BaseModel):
    amount_rials: int = Field(gt=0)


@router.post("/markets/{market_id}/me/wallet/topup")
def create_topup(market_id: int, payload: TopupIn, db: Session = Depends(get_db),
                 user: CurrentUser = None):
    """درخواست شارژ کیف پول — درگاه آزمایشی mock؛ در تولید متصل به درگاه واقعی می‌شود."""
    require_active_member(market_id=market_id, db=db, user=user)
    t = wallet_service.create_topup(db, market_id, user, amount_rials=payload.amount_rials)
    db.commit()
    return {"id": t.id, "amount_rials": t.amount_rials, "status": t.status,
            "provider_ref": t.provider_ref,
            "expires_at": t.expires_at.isoformat(),
            "hint": "در حالت توسعه، تأیید با simulate=success انجام می‌شود."}


class VerifyIn(BaseModel):
    simulate: str | None = None


@router.post("/markets/{market_id}/me/wallet/topup/{topup_id}/verify")
def verify_topup(market_id: int, topup_id: int, payload: VerifyIn, request: Request,
                 db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    t = db.get(WalletTopup, topup_id)
    if t is None or t.user_id != user.id or t.market_id != market_id:
        raise NotFound("درخواست شارژ یافت نشد")
    ip = request.client.host if request.client else None

    def _do() -> dict:
        return wallet_service.verify_topup(db, t, simulate=payload.simulate, ip=ip)

    response = run_idempotent(db, key=request.headers.get("Idempotency-Key"),
                              user_id=user.id, endpoint=f"wallet.topup:{topup_id}",
                              execute=_do)
    db.commit()
    return response


@router.get("/markets/{market_id}/me/wallet/transactions")
def my_transactions(market_id: int, page: int = 1, page_size: int = 20,
                    db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    w = wallet_service.get_or_create_wallet(db, market_id, user.id)
    txs = wallet_service.list_transactions(db, market_id, w.id, page=max(page, 1),
                                           page_size=min(max(page_size, 1), 100))
    return {"items": [wallet_service.serialize_transaction(t) for t in txs]}


class RepayIn(BaseModel):
    amount_rials: int = Field(gt=0)


@router.post("/markets/{market_id}/me/wallet/repay")
def repay(market_id: int, payload: RepayIn, db: Session = Depends(get_db),
          user: CurrentUser = None):
    """بازپرداخت اعتبار مصرف‌شده از موجودی نقدی."""
    require_active_member(market_id=market_id, db=db, user=user)
    res = wallet_service.repay_credit(db, market_id, user, amount_rials=payload.amount_rials)
    db.commit()
    return res


# ── پرداخت سفارش با کیف پول (نقدی + اعتباری) ──

class PayWithWalletIn(BaseModel):
    pass  # بدنهٔ خالی برای سازگاری کلاینت‌ها؛ مبلغ از سفارش خوانده می‌شود


@router.post("/markets/{market_id}/orders/{order_id}/pay-with-wallet")
def pay_with_wallet(market_id: int, order_id: int, payload: PayWithWalletIn, request: Request,
                    db: Session = Depends(get_db), user: CurrentUser = None):
    """پرداخت سفارش از کیف پول — ابتدا موجودی نقدی، مابه‌التفاوت از سقف اعتبار خرید."""
    require_active_member(market_id=market_id, db=db, user=user)
    from app.models import Order, OrderStatus
    order = db.get(Order, order_id)
    if order is None or order.market_id != market_id:
        raise NotFound("سفارش یافت نشد")
    if order.buyer_id != user.id:
        raise PermissionDenied("این سفارش متعلق به شما نیست")
    if order.status != OrderStatus.pending_payment:
        raise Conflict("این سفارش در وضعیت پرداخت نیست")
    ip = request.client.host if request.client else None

    def _do() -> dict:
        return wallet_service.pay_order(db, order, actor=user, ip=ip)

    response = run_idempotent(db, key=request.headers.get("Idempotency-Key"),
                              user_id=user.id, endpoint=f"wallet.pay:{order_id}",
                              execute=_do)
    db.commit()
    return response


# ── مدیر برج ──

def _admin_wallet(db: Session, market_id: int, user_id: int) -> WalletAccount:
    w = db.query(WalletAccount).filter(
        WalletAccount.market_id == market_id, WalletAccount.user_id == user_id).first()
    if w is None:
        raise NotFound("کیف پولی برای این عضو ساخته نشده است")
    return w


@router.get("/markets/{market_id}/admin/wallet/{user_id}")
def admin_wallet(market_id: int, user_id: int, db: Session = Depends(get_db),
                 user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    w = _admin_wallet(db, market_id, user_id)
    txs = wallet_service.list_transactions(db, market_id, w.id, page=1, page_size=30)
    return {"wallet": wallet_service.serialize_wallet(w),
            "transactions": [wallet_service.serialize_transaction(t) for t in txs]}


class CreditLimitIn(BaseModel):
    limit_rials: int = Field(ge=0)
    reason: str


@router.post("/markets/{market_id}/admin/wallet/{user_id}/credit-limit")
def admin_set_limit(market_id: int, user_id: int, payload: CreditLimitIn,
                    db: Session = Depends(get_db), user: CurrentUser = None,
                    _a: None = Depends(require_market_admin)):
    w = wallet_service.set_credit_limit(db, market_id, user, user_id=user_id,
                                        limit_rials=payload.limit_rials, reason=payload.reason)
    db.commit()
    return wallet_service.serialize_wallet(w)


class StatusIn(BaseModel):
    status: str
    reason: str


@router.post("/markets/{market_id}/admin/wallet/{user_id}/status")
def admin_set_status(market_id: int, user_id: int, payload: StatusIn,
                     db: Session = Depends(get_db), user: CurrentUser = None,
                     _a: None = Depends(require_market_admin)):
    if payload.status not in (WalletStatus.active, WalletStatus.frozen):
        raise NotFound("وضعیت نامعتبر است")
    w = wallet_service.set_status(db, market_id, user, user_id=user_id,
                                  status=WalletStatus(payload.status), reason=payload.reason)
    db.commit()
    return wallet_service.serialize_wallet(w)


class AdjustIn(BaseModel):
    amount_rials: int = Field(gt=0)
    direction: str = Field(pattern="^(in|out)$")
    reason: str


@router.post("/markets/{market_id}/admin/wallet/{user_id}/adjust")
def admin_adjust(market_id: int, user_id: int, payload: AdjustIn,
                 db: Session = Depends(get_db), user: CurrentUser = None,
                 _a: None = Depends(require_market_admin)):
    w = wallet_service.admin_adjust(db, market_id, user, user_id=user_id,
                                    amount_rials=payload.amount_rials,
                                    direction=payload.direction, reason=payload.reason)
    db.commit()
    return wallet_service.serialize_wallet(w)
