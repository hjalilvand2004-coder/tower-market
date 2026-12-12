"""گره انجام سفارش — توافق نسخه‌دار فروشنده با گره، گروه‌های اجرا و زنجیرهٔ نگهداری (v1.13).

قواعد سند نیازمندی‌ها که این سرویس تضمین می‌کند:
- گره اختیاری است؛ هیچ مسیری فروشندگی یا خرید را به گذر از گره وابسته نمی‌کند.
- سه شرط فعال‌شدن هر قابلیت: مجازبودن دسته در گره + رضایت نسخه‌دار فروشنده + دیدن و
  انتخابِ خریدار پیش از پرداخت (با هزینهٔ افشاشده).
- نرخ خدمت در لحظهٔ ثبت معامله ثابت می‌شود (snapshot در گروه)؛ تغییر نرخ فقط برای
  سفارش‌های بعدی اثر دارد.
- لغو/تأخیر یک گروه بقیهٔ گروه‌ها را نمی‌شکند؛ کد دریافت مخصوص همان گروه است.
- جابه‌جایی کالا: مبدا بلافاصله از موجودی قابل‌فروش کم می‌شود؛ مقصد فقط پس از تأیید
  دریافت وارد موقعیت نگهداری می‌شود — کالا هرگز هم‌زمان در دو محل قابل‌فروش نیست.
- کسری به بازهٔ نگهداری مربوط می‌شود (custody_events)، نه خودکار به فروشنده یا خریدار.
- هیچ عملیاتی از گره، امتیاز فروشنده یا خریدار را تغییر نمی‌دهد (ایزولگی اعتبار).
"""
from datetime import datetime, timedelta

from sqlalchemy import func, update
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.core.security import generate_numeric_code, now_utc
from app.models import (AgreementStatus, CustodyEvent, CustodyEventType, CustodyPosition,
                        FulfillmentGroup, FulfillmentItem, FulfillmentNode, GroupStatus,
                        InventoryBalance, LedgerAccount, MarketRole, MovementStatus,
                        MovementType, NodeCapability, NodeOperator, NodePickupWindow,
                        NodeService, NodeWindowReservation, Offer, OfferStatus, Order,
                        OrderItem, Payment, PaymentStatus, RoleAssignment,
                        SellerNodeAgreementVersion, SellerOrder, SellerOrderStatus,
                        SellerProfile, StockMovement, User)
from app.services import (audit_service, governance_service, notification_service,
                          payment_service)


# ────────────────────────────────────────────── گره و ظرفیت
def create_node(db: Session, market_id: int, actor: User, *, name: str,
                location_text: str | None = None, open_hours: dict | None = None,
                max_daily_parcels: int | None = None) -> FulfillmentNode:
    name = (name or "").strip()
    if len(name) < 2:
        raise ValidationError("نام گره الزامی است")
    node = FulfillmentNode(market_id=market_id, name=name, location_text=location_text,
                           open_hours=open_hours, max_daily_parcels=max_daily_parcels,
                           created_by_id=actor.id)
    db.add(node)
    db.flush()
    audit_service.log_action(db, action="fulfillment.node_create", market_id=market_id,
                             actor=actor, entity_type="fulfillment_node", entity_id=node.id,
                             after={"name": name})
    return node


def get_node(db: Session, market_id: int, node_id: int) -> FulfillmentNode:
    node = db.get(FulfillmentNode, node_id)
    if node is None or node.market_id != market_id:
        raise NotFound("گره یافت نشد")
    return node


def update_node(db: Session, node: FulfillmentNode, actor: User, data: dict) -> FulfillmentNode:
    was_active = node.is_active
    for field in ("name", "location_text", "open_hours", "max_daily_parcels", "is_active"):
        if field in data and data[field] is not None:
            setattr(node, field, data[field])
    db.flush()
    if was_active and not node.is_active:
        # تعطیلی گره هیچ‌گاه سفارش را بی‌صدا به مسیر دیگر نمی‌برد (v1.15):
        # خریدار تصمیم می‌گیرد — تحویل مستقیم یا بازپرداخت همان بخش.
        _notify_node_closed(db, node)
    audit_service.log_action(db, action="fulfillment.node_update", market_id=node.market_id,
                             actor=actor, entity_type="fulfillment_node", entity_id=node.id,
                             after={k: data[k] for k in data if k in
                                    ("name", "location_text", "max_daily_parcels", "is_active")})
    return node


def _notify_node_closed(db: Session, node: FulfillmentNode) -> None:
    groups = db.query(FulfillmentGroup).filter(
        FulfillmentGroup.node_id == node.id,
        FulfillmentGroup.status.in_([GroupStatus.pending, GroupStatus.preparing,
                                     GroupStatus.ready])).all()
    for g in groups:
        release_group_reservation(db, g)
        sub = db.get(SellerOrder, g.seller_order_id)
        order = db.get(Order, sub.order_id) if sub else None
        if order is None:
            continue
        notification_service.notify(
            db, order.buyer_id, type="fulfillment.node_closed",
            title=notification_service.order_status_title(),
            body="فروشگاه برج برای یکی از بخش‌های سفارش شما فعال نیست؛ "
                 "در صفحهٔ سفارش انتخاب کنید: تحویل مستقیم یا بازپرداخت همان بخش.",
            market_id=node.market_id,
            payload={"order_id": order.id, "seller_order_id": sub.id, "group_id": g.id,
                     "decision_required": True, "node_id": node.id})
    db.flush()


def upsert_capability(db: Session, node: FulfillmentNode, actor: User, *, service: str,
                      category_id: int | None = None, data: dict | None = None) -> NodeCapability:
    if service not in {s.value for s in NodeService}:
        raise ValidationError("خدمت گره نامعتبر است")
    data = data or {}
    cap = db.query(NodeCapability).filter(
        NodeCapability.node_id == node.id, NodeCapability.service == service,
        NodeCapability.category_id == category_id).first()
    if cap is None:
        cap = NodeCapability(node_id=node.id, service=service, category_id=category_id)
        db.add(cap)
    for field in ("allowed", "capacity_limit", "fee_payer", "fee_mode",
                  "fee_amount_rials", "fee_percent", "fee_cap_rials", "notes"):
        if field in data:
            setattr(cap, field, data[field])
    db.flush()
    audit_service.log_action(db, action="fulfillment.capability_upsert", market_id=node.market_id,
                             actor=actor, entity_type="node_capability", entity_id=cap.id,
                             after={"service": service, "category_id": category_id,
                                    "fee_payer": cap.fee_payer, "fee_mode": cap.fee_mode})
    return cap


def add_operator(db: Session, node: FulfillmentNode, actor: User, *, user_id: int) -> NodeOperator:
    op_row = db.query(NodeOperator).filter(
        NodeOperator.node_id == node.id, NodeOperator.user_id == user_id).first()
    if op_row is not None:
        op_row.is_active = True
        return op_row
    op_row = NodeOperator(node_id=node.id, user_id=user_id, granted_by_id=actor.id)
    db.add(op_row)
    db.flush()
    audit_service.log_action(db, action="fulfillment.operator_grant", market_id=node.market_id,
                             actor=actor, entity_type="node_operator", entity_id=op_row.id,
                             after={"user_id": user_id})
    return op_row


# ────────────────────────────────────────────── توافق نسخه‌دار
def create_agreement_version(db: Session, market_id: int, actor: User, *,
                             seller_profile_id: int, node_id: int, terms: dict) -> SellerNodeAgreementVersion:
    get_node(db, market_id, node_id)
    services = (terms or {}).get("services") or {}
    for svc in services:
        if svc not in {s.value for s in NodeService}:
            raise ValidationError(f"خدمت «{svc}» در توافق نامعتبر است")
    last_no = db.query(func.max(SellerNodeAgreementVersion.version_no)).filter(
        SellerNodeAgreementVersion.seller_profile_id == seller_profile_id,
        SellerNodeAgreementVersion.node_id == node_id).scalar() or 0
    db.query(SellerNodeAgreementVersion).filter(
        SellerNodeAgreementVersion.seller_profile_id == seller_profile_id,
        SellerNodeAgreementVersion.node_id == node_id,
        SellerNodeAgreementVersion.status == AgreementStatus.active,
    ).update({"status": AgreementStatus.superseded}, synchronize_session=False)
    version = SellerNodeAgreementVersion(
        market_id=market_id, seller_profile_id=seller_profile_id, node_id=node_id,
        version_no=last_no + 1, status=AgreementStatus.active, terms=terms or {},
        created_by_id=actor.id)
    db.add(version)
    db.flush()
    audit_service.log_action(db, action="fulfillment.agreement_create", market_id=market_id,
                             actor=actor, entity_type="node_agreement", entity_id=version.id,
                             after={"seller_profile_id": seller_profile_id, "node_id": node_id,
                                    "version_no": version.version_no})
    return version


def accept_agreement(db: Session, version: SellerNodeAgreementVersion, seller_user: User) -> SellerNodeAgreementVersion:
    if version.status != AgreementStatus.active:
        raise Conflict("این نسخه از توافق قابل پذیرش نیست")
    version.accepted_at = now_utc()
    version.accepted_by_id = seller_user.id
    db.flush()
    audit_service.log_action(db, action="fulfillment.agreement_accept", market_id=version.market_id,
                             actor=seller_user, entity_type="node_agreement", entity_id=version.id,
                             after={"version_no": version.version_no})
    return version


def terminate_agreement(db: Session, version: SellerNodeAgreementVersion, actor: User,
                        *, reason: str) -> SellerNodeAgreementVersion:
    if version.status != AgreementStatus.active:
        raise Conflict("این توافق از قبل بسته شده است")
    if len((reason or "").strip()) < 5:
        raise ValidationError("ثبت دلیل توقف توافق الزامی است (حداقل ۵ نویسه)")
    version.status = AgreementStatus.terminated
    version.terminated_at = now_utc()
    version.terminate_reason = reason.strip()[:400]
    version.terminate_by_id = actor.id
    db.flush()
    audit_service.log_action(db, action="fulfillment.agreement_terminate", market_id=version.market_id,
                             actor=actor, entity_type="node_agreement", entity_id=version.id,
                             after={"reason": version.terminate_reason})
    return version


def active_agreement(db: Session, seller_profile_id: int, node_id: int) -> SellerNodeAgreementVersion | None:
    """آخرین نسخهٔ پذیرفته‌شدهٔ فعال — ملاک انتخاب مسیر برای سفارش‌های جدید."""
    return db.query(SellerNodeAgreementVersion).filter(
        SellerNodeAgreementVersion.seller_profile_id == seller_profile_id,
        SellerNodeAgreementVersion.node_id == node_id,
        SellerNodeAgreementVersion.status == AgreementStatus.active,
        SellerNodeAgreementVersion.accepted_at.isnot(None),
    ).order_by(SellerNodeAgreementVersion.version_no.desc()).first()


def agreement_for_open_order(db: Session, seller_profile_id: int, node_id: int) -> SellerNodeAgreementVersion | None:
    """برای سفارش‌ها و موجودی‌های باز حتی توافق متوقف‌شده هم شرایط را تعیین می‌کند."""
    return db.query(SellerNodeAgreementVersion).filter(
        SellerNodeAgreementVersion.seller_profile_id == seller_profile_id,
        SellerNodeAgreementVersion.node_id == node_id,
        SellerNodeAgreementVersion.status.in_([AgreementStatus.active, AgreementStatus.terminated]),
        SellerNodeAgreementVersion.accepted_at.isnot(None),
    ).order_by(SellerNodeAgreementVersion.version_no.desc()).first()


# ────────────────────────────────────────────── گزینه‌های تحویل برای خریدار
def delivery_options(db: Session, offer: Offer, *, items_rials: int | None = None) -> list[dict]:
    """گره‌هایی که برای این عرضه می‌توانند نقطهٔ تحویل باشند — پس از سه شرط سند.

    خروجی برای کارت کالا/تسویه: فروشنده کیست، چه گزینه‌ای هست و هزینهٔ هر گزینه.
    items_rials (v1.15): مبنای واقعی محاسبهٔ نرخ درصدی؛ پیش‌فرض قیمت یک واحد عرضه است تا
    هزینهٔ نمایش‌داده‌شده به خریدار گمراه‌کننده نباشد — نقطهٔ نهایی، snapshot چک‌اوت است.
    """
    if offer.status != OfferStatus.active:
        return []
    base = items_rials if items_rials is not None else offer.price_rials
    rows = db.query(FulfillmentNode, NodeCapability).join(
        NodeCapability, NodeCapability.node_id == FulfillmentNode.id).filter(
        FulfillmentNode.market_id == offer.market_id,
        FulfillmentNode.is_active == True,  # noqa: E712
        NodeCapability.service == NodeService.delivery_point,
        NodeCapability.allowed == True,  # noqa: E712
    ).all()
    options: list[dict] = []
    for node, cap in rows:
        if cap.category_id is not None and cap.category_id != offer.product.category_id:
            continue
        agreement = active_agreement(db, offer.seller_profile_id, node.id)
        if agreement is None:
            continue  # رضایت نسخه‌دار فروشنده شرط است
        terms_service = (agreement.terms or {}).get("services", {}).get("delivery_point") or {}
        fee = _fee_from_terms(terms_service, cap, items_rials=base)
        options.append({
            "node_id": node.id, "name": node.name, "location_text": node.location_text,
            "open_hours": node.open_hours,
            "fee_payer": terms_service.get("fee_payer") or cap.fee_payer,
            "fee_amount_rials": fee,
            "fee_mode": terms_service.get("fee_mode") or cap.fee_mode,
            "agreement_version": agreement.version_no,
            # بازه‌های دریافت آینده با ظرفیت آزاد — وعدهٔ تحویل بر پایهٔ ظرفیت واقعی (v1.15)
            "next_windows": upcoming_windows(db, node.id, limit=3),
        })
    return options


def _fee_from_terms(terms_service: dict, cap: NodeCapability, *, items_rials: int) -> int:
    """نرخ از توافق پذیرفته‌شدهٔ فروشنده می‌آید؛ سقف انتشار گره هم رعایت می‌شود."""
    mode = terms_service.get("fee_mode") or cap.fee_mode
    if mode == "percent":
        percent = int(terms_service.get("fee_percent") or 0)
        fee = round(items_rials * percent / 100)
    else:
        fee = int(terms_service.get("fee_amount_rials") or 0)
    cap_limit = terms_service.get("fee_cap_rials") or cap.fee_cap_rials
    if cap_limit:
        fee = min(fee, int(cap_limit))
    return max(0, fee)


# ────────────────────────────────────────────── ساخت گروه‌ها در چک‌اوت
def create_groups_for_sub(db: Session, sub: SellerOrder, lines: list[dict]) -> int:
    """گروه‌بندی اقلام یک زیرسفارش بر اساس مسیر انتخابی هر قلم.

    lines: [{"offer": Offer, "qty": int, "node_id": int | None, "window_id": int | None}]
    خروجی: مجموع هزینهٔ خدمت گره که پرداخت‌کنندهٔ آن خریدار است (افشا و محاسبه پیش از پرداخت).
    بازهٔ دریافت با ظرفیت واقعی (v1.15): اقلامِ یک گره با بازه‌های متفاوت، گروه‌های مستقل
    می‌سازند؛ موعد هر گروه = پایان بازهٔ انتخابی خریدار.
    """
    by_path: dict[tuple[int, int | None], list[dict]] = {}
    direct: list[dict] = []
    for line in lines:
        if line.get("node_id"):
            by_path.setdefault((int(line["node_id"]),
                                int(line["window_id"]) if line.get("window_id") else None),
                               []).append(line)
        else:
            direct.append(line)

    if not by_path and not direct:
        return 0
    if not by_path:
        return 0  # زیرسفارش تک‌مسیرهٔ مستقیم — جریان قدیم بدون گروه

    buyer_fee_total = 0
    seq = 1
    for (node_id, window_id) in sorted(by_path, key=lambda k: (k[0], k[1] or 0)):
        node = db.get(FulfillmentNode, node_id)
        if node is None or not node.is_active or node.market_id != sub.market_id:
            raise ValidationError("گره انتخابی برای یکی از اقلام فعال نیست")
        node_lines = by_path[(node_id, window_id)]
        offer0 = node_lines[0]["offer"]
        cap = _capability_for_offer(db, node_id, NodeService.delivery_point, offer0)
        if cap is None:
            raise ValidationError(f"گره «{node.name}» برای دستهٔ یکی از اقلام مجاز نیست")
        agreement = active_agreement(db, sub.seller_profile_id, node_id)
        if agreement is None:
            raise ValidationError(
                f"توافق نسخه‌دار فروشنده با گره «{node.name}» برای سفارش‌های جدید معتبر نیست")
        terms_service = (agreement.terms or {}).get("services", {}).get("delivery_point") or {}
        if not terms_service:
            raise ValidationError("شروط توافق برای خدمت نقطهٔ تحویل کامل نیست")

        items_total = sum(l["offer"].price_rials * l["qty"] for l in node_lines)
        fee = _fee_from_terms(terms_service, cap, items_rials=items_total)
        fee_payer = terms_service.get("fee_payer") or cap.fee_payer
        if fee_payer == "buyer":
            buyer_fee_total += fee

        group = FulfillmentGroup(
            seller_order_id=sub.id, market_id=sub.market_id, node_id=node_id,
            service=NodeService.delivery_point, seq=seq, status=GroupStatus.pending,
            fee_rials=fee, fee_payer=fee_payer,
            fee_breakdown={"items_rials": items_total, "mode": terms_service.get("fee_mode") or cap.fee_mode,
                           "agreement_version": agreement.version_no,
                           "fee_cap_rials": cap.fee_cap_rials},
            due_at=now_utc() + timedelta(days=1),
        )
        db.add(group)
        db.flush()  # شناسهٔ گروه برای رزرو بازه لازم است
        if window_id:
            _reserve_window(db, group, node_id, int(window_id))
        for line in node_lines:
            db.add(FulfillmentItem(group_id=group.id, order_item_id=line["item_id"],
                                   qty=line["qty"]))
        seq += 1

    if direct:
        group = FulfillmentGroup(
            seller_order_id=sub.id, market_id=sub.market_id, node_id=None,
            service="direct", seq=seq, status=GroupStatus.pending,
            fee_rials=0, fee_payer=None,
            due_at=now_utc() + timedelta(days=1),
        )
        db.add(group)
        db.flush()
        for line in direct:
            db.add(FulfillmentItem(group_id=group.id, order_item_id=line["item_id"],
                                   qty=line["qty"]))
    return buyer_fee_total


def _reserve_window(db: Session, group: FulfillmentGroup, node_id: int, window_id: int) -> None:
    """رزرو جایگاه بازهٔ دریافت با کنترل ظرفیت واقعی — پر بودن = خطای شفاف پیش از پرداخت."""
    # توقف رزرو جدید با سیاست قابلیت‌ها؛ تحویل/عودت/بازپرداخت اقلام موجود مسیر مستقل دارد (v1.16)
    from app.services import feature_service
    feature_service.assert_op_allowed(db, group.market_id, "store.reserve_window", role="buyer")
    window = db.get(NodePickupWindow, window_id)
    if window is None or window.node_id != node_id:
        raise ValidationError("بازهٔ دریافت انتخابی با گره اقلام هم‌خوان نیست")
    if not window.is_active:
        raise ValidationError("بازهٔ دریافت انتخابی دیگر فعال نیست")
    if window.ends_at <= now_utc():
        raise ValidationError("بازهٔ دریافت انتخابی گذشته است؛ بازهٔ دیگری را انتخاب کنید")
    # قفل ردیف بازه برای جلوگیری از فروش بیش از ظرفیت در هم‌زمانی (PostgreSQL)
    locked = db.query(NodePickupWindow).filter(
        NodePickupWindow.id == window.id).with_for_update().first()
    if _capacity_left(db, locked or window) <= 0:
        raise Conflict("ظرفیت بازهٔ «دریافت از فروشگاه برج» پر شده است؛ "
                       "بازهٔ دیگری انتخاب کنید یا مسیر مستقیم را برگزینید")
    group.window_id = window.id
    group.due_at = window.ends_at  # وعدهٔ تحویل = پایان بازهٔ وعده‌داده‌شده
    db.add(NodeWindowReservation(window_id=window.id, group_id=group.id))
    db.flush()


def release_group_reservation(db: Session, group: FulfillmentGroup) -> None:
    """آزادسازی جایگاه بازه در لغو/شکست گروه — ظرفیت برای ساکن دیگر باز می‌گردد."""
    res = db.query(NodeWindowReservation).filter(
        NodeWindowReservation.group_id == group.id,
        NodeWindowReservation.released_at.is_(None)).first()
    if res is not None:
        res.released_at = now_utc()
        db.flush()


def _capability_for_offer(db: Session, node_id: int, service: NodeService, offer: Offer) -> NodeCapability | None:
    cap = db.query(NodeCapability).filter(
        NodeCapability.node_id == node_id, NodeCapability.service == service,
        NodeCapability.allowed == True,  # noqa: E712
    ).first()
    if cap is None:
        return None
    specific = db.query(NodeCapability).filter(
        NodeCapability.node_id == node_id, NodeCapability.service == service,
        NodeCapability.category_id == offer.product.category_id).first()
    if specific is not None:
        return specific if specific.allowed else None
    if cap.category_id is not None:  # فقط ردیف دستهٔ خاص مجاز است و این عرضه در آن نیست
        return None
    return cap


# ────────────────────────────────────────────── وضعیت گروه‌ها
def groups_of_sub(db: Session, seller_order_id: int) -> list[FulfillmentGroup]:
    return db.query(FulfillmentGroup).filter(
        FulfillmentGroup.seller_order_id == seller_order_id).order_by(FulfillmentGroup.seq).all()


def _sync_sub_from_groups(db: Session, sub: SellerOrder) -> None:
    """زیرسفارش چندمسیره: تحویل همهٔ گروه‌ها = تحویل زیرسفارش؛ لغو همه = لغو زیرسفارش."""
    groups = groups_of_sub(db, sub.id)
    if not groups:
        return
    if all(g.status == GroupStatus.delivered for g in groups):
        if sub.status != SellerOrderStatus.delivered:
            sub.status = SellerOrderStatus.delivered
            sub.delivered_at = now_utc()
    elif all(g.status in (GroupStatus.cancelled, GroupStatus.failed) for g in groups):
        if sub.status not in (SellerOrderStatus.cancelled, SellerOrderStatus.rejected):
            sub.status = SellerOrderStatus.cancelled
            sub.closed_at = now_utc()
            sub.close_reason = "همهٔ گروه‌های اجرا بسته شدند"


def group_ready(db: Session, group: FulfillmentGroup, actor: User) -> FulfillmentGroup:
    if group.status not in (GroupStatus.pending, GroupStatus.preparing):
        raise Conflict("این گروه در وضعیت قابل آماده‌سازی نیست")
    if group.service == "direct":
        raise Conflict("گروه مستقیم با وضعیت خودِ زیرسفارش مدیریت می‌شود")
    if group.status == GroupStatus.pending:
        group.status = GroupStatus.preparing
    else:
        group.status = GroupStatus.ready
        group.ready_at = now_utc()
        if group.pickup_code is None:
            group.pickup_code = generate_numeric_code(6)  # کد دریافتِ همین تحویل — نه کل سفارش
    db.flush()
    audit_service.log_action(db, action="fulfillment.group_ready", market_id=group.market_id,
                             actor=actor, entity_type="fulfillment_group", entity_id=group.id,
                             after={"status": group.status, "node_id": group.node_id})
    return group


def confirm_group_delivery(db: Session, group: FulfillmentGroup, *, code: str,
                           actor: User) -> FulfillmentGroup:
    if group.status != GroupStatus.ready:
        raise Conflict("گروه آمادهٔ دریافت نیست")
    group.attempts += 1
    if group.attempts > 10:
        raise Conflict("سقف تلاش کد دریافت پر شده است")
    if not code or code.strip() != (group.pickup_code or ""):
        raise Conflict("کد دریافت نادرست است")
    group.status = GroupStatus.delivered
    group.delivered_at = now_utc()
    group.delivered_by_id = actor.id

    _post_node_fee_entry(db, group)
    sub = db.get(SellerOrder, group.seller_order_id)
    _deliver_out_position(db, group)
    _sync_sub_from_groups(db, sub)

    order = db.get(Order, sub.order_id) if sub else None
    if order is not None:
        notification_service.notify(
            db, order.buyer_id, type="fulfillment.delivered", title="تحویل گروه انجام شد",
            body=f"تحویل از گره برای بخشی از سفارش {order.order_number} با کد دریافت تأیید شد.",
            market_id=group.market_id, payload={"seller_order_id": sub.id, "group_id": group.id})
        if sub.status == SellerOrderStatus.delivered:
            from app.services import order_service
            order_service.maybe_complete_order(db, order)
    db.flush()
    # عمداً بدون قلاب اعتبار: تحویل گره به امتیاز فروشنده/خریدار ربط داده نمی‌شود
    audit_service.log_action(db, action="fulfillment.group_delivered", market_id=group.market_id,
                             actor=actor, entity_type="fulfillment_group", entity_id=group.id,
                             after={"status": "delivered", "code_attempt": group.attempts})
    return group


def report_group_failure(db: Session, group: FulfillmentGroup, actor: User, *, reason: str) -> FulfillmentGroup:
    if group.status not in (GroupStatus.pending, GroupStatus.preparing, GroupStatus.ready):
        raise Conflict("این گروه قابل ثبت شکست نیست")
    group.status = GroupStatus.failed
    group.cancel_reason = reason.strip()[:400] or None
    release_group_reservation(db, group)
    sub = db.get(SellerOrder, group.seller_order_id)
    _sync_sub_from_groups(db, sub)
    order = db.get(Order, sub.order_id) if sub else None
    if order is not None:
        # خریدار باید تصمیم بگیرد، نه اینکه سفارش بی‌صدا جابه‌جا شود (v1.15)
        notification_service.notify(
            db, order.buyer_id, type="fulfillment.group_failed",
            title=notification_service.order_status_title(),
            body="اجرا در فروشگاه برج برای بخشی از سفارش شما انجام نشد؛ "
                 "در صفحهٔ سفارش انتخاب کنید: تحویل مستقیم یا بازپرداخت همان بخش.",
            market_id=group.market_id,
            payload={"order_id": order.id, "seller_order_id": sub.id, "group_id": group.id,
                     "decision_required": True, "reason": reason[:200]})
    db.flush()
    audit_service.log_action(db, action="fulfillment.group_fail", market_id=group.market_id,
                             actor=actor, entity_type="fulfillment_group", entity_id=group.id,
                             after={"reason": reason})
    return group


def reroute_failed_group(db: Session, group: FulfillmentGroup, user: User, *,
                         mode: str) -> dict:
    """تصمیم خریدار پس از شکست/تعطیلی گره: بازپرداخت همان بخش یا تبدیل به تحویل مستقیم.

    سفارش هرگز یک‌جانبه به مسیر گران‌تر منتقل نمی‌شود؛ هزینهٔ خدمتِ پرداخت‌شدهٔ خریدار
    در هر دو حالت جزو بازپرداخت/اصلاح است.
    """
    if group.status == GroupStatus.failed:
        pass  # شکست ثبت‌شده — تصمیم خریدار لازم است
    elif group.status in (GroupStatus.pending, GroupStatus.preparing, GroupStatus.ready):
        node = db.get(FulfillmentNode, group.node_id) if group.node_id else None
        if node is None or node.is_active:
            raise Conflict("این گروه در وضعیت نیاز به تصمیم نیست")
        # گره تعطیل شده اما شکست هنوز ثبت نشده — همان مسیر تصمیم باز است
    else:
        raise Conflict("این گروه در وضعیت نیاز به تصمیم نیست")
    sub = db.get(SellerOrder, group.seller_order_id)
    order = db.get(Order, sub.order_id)
    if order is None or order.buyer_id != user.id:
        raise PermissionDenied("این گروه متعلق به سفارش شما نیست")

    items = _group_order_items(db, group)
    amount = sum(i.total_price_rials for i in items)
    if group.fee_payer == "buyer":
        amount += group.fee_rials

    if mode == "refund":
        group.status = GroupStatus.cancelled
        group.cancelled_at = now_utc()
        group.cancel_reason = "انتخاب بازپرداخت توسط خریدار"
        payment = db.query(Payment).filter(
            Payment.order_id == order.id,
            Payment.status.in_([PaymentStatus.success, PaymentStatus.partially_refunded]),
        ).first()
        if payment is not None and amount > 0:
            payment_service.create_refund(db, payment, seller_order_id=sub.id,
                                          amount_rials=amount,
                                          reason=f"بازپرداخت بخش پس از شکست گره (گروه #{group.id})",
                                          created_by_id=user.id)
        notification_service.notify(
            db, user.id, type="payment.refund",
            title="بازپرداخت بخش سفارش ثبت شد",
            body="بازگشت وجه بخشِ درختی سفارش در جریان است؛ جزئیات در صفحهٔ سفارش.",
            market_id=group.market_id, payload={"order_id": order.id, "group_id": group.id})
    elif mode == "direct":
        group.status = GroupStatus.cancelled
        group.cancelled_at = now_utc()
        group.cancel_reason = "انتخاب تحویل مستقیم توسط خریدار"
        direct = FulfillmentGroup(
            seller_order_id=sub.id, market_id=sub.market_id, node_id=None,
            service="direct", seq=group.seq, status=GroupStatus.pending,
            fee_rials=0, fee_payer=None,
            due_at=now_utc() + timedelta(days=1),
            fee_breakdown={"switched_from_group": group.id, "node_fee_refunded": group.fee_payer == "buyer"},
        )
        db.add(direct)
        db.flush()
        for item in db.query(FulfillmentItem).filter(FulfillmentItem.group_id == group.id).all():
            item.group_id = direct.id
        notification_service.notify(
            db, user.id, type="fulfillment.rerouted_direct",
            title=notification_service.order_status_title(),
            body="بخش درختی سفارش به تحویل مستقیم فروشنده منتقل شد؛ هماهنگی توسط فروشنده انجام می‌شود.",
            market_id=group.market_id, payload={"order_id": order.id, "group_id": direct.id})
    else:
        raise ValidationError("حالت تصمیم باید «refund» یا «direct» باشد")

    _sync_sub_from_groups(db, sub)
    if sub.status == SellerOrderStatus.delivered and order is not None:
        from app.services import order_service
        order_service.maybe_complete_order(db, order)
    db.flush()
    audit_service.log_action(db, action="fulfillment.group_reroute", market_id=group.market_id,
                             actor=user, entity_type="fulfillment_group", entity_id=group.id,
                             after={"mode": mode, "amount_rials": amount})
    return {"group_id": group.id, "mode": mode, "amount_rials": amount,
            "sub_status": sub.status}


def cancel_group_by_buyer(db: Session, group: FulfillmentGroup, user: User,
                          *, reason: str | None) -> FulfillmentGroup:
    if group.status not in (GroupStatus.pending, GroupStatus.preparing):
        raise Conflict("این گروه در وضعیت فعلی قابل لغو نیست")
    group.status = GroupStatus.cancelled
    group.cancelled_at = now_utc()
    group.cancel_reason = (reason or "لغو توسط خریدار")[:400]
    release_group_reservation(db, group)
    sub = db.get(SellerOrder, group.seller_order_id)
    order = db.get(Order, sub.order_id)
    payment = db.query(Payment).filter(
        Payment.order_id == order.id,
        Payment.status.in_([PaymentStatus.success, PaymentStatus.partially_refunded]),
    ).first() if order else None
    if payment is not None:
        amount = sum(i.total_price_rials for i in _group_order_items(db, group))
        if group.fee_payer == "buyer":
            amount += group.fee_rials  # هزینهٔ خدمتی که هنوز انجام نشده اصلاح می‌شود
        if amount > 0:
            payment_service.create_refund(db, payment, seller_order_id=sub.id,
                                          amount_rials=amount,
                                          reason=f"لغو گروه اجرا #{group.id}: {group.cancel_reason}",
                                          created_by_id=user.id)
    _sync_sub_from_groups(db, sub)
    if sub.status == SellerOrderStatus.delivered and order is not None:
        from app.services import order_service
        order_service.maybe_complete_order(db, order)
    db.flush()
    audit_service.log_action(db, action="fulfillment.group_cancel", market_id=group.market_id,
                             actor=user, entity_type="fulfillment_group", entity_id=group.id,
                             after={"reason": group.cancel_reason})
    return group


# ────────────────────────────────────────────── مالی گره
def _post_node_fee_entry(db: Session, group: FulfillmentGroup) -> None:
    """ثبت سهم خدمت گره در دفتر کل موجود — ردیف مستقل از کمیسیون برج و کیف پول.

    payer=buyer: وجه از امانی خریداران (که هزینه را پیشا‌پرداخت داده) به درآمد گره می‌رود.
    payer=seller: از بدهی فروشنده کسر می‌شود و در تسویه لحاظ می‌گردد.
    """
    from app.models import Payment, PaymentStatus
    if group.fee_entry_id or group.fee_rials <= 0:
        return
    sub = db.get(SellerOrder, group.seller_order_id)
    if group.fee_payer == "buyer":
        from_acc = LedgerAccount.escrow
    else:
        from_acc = LedgerAccount.seller_payables
    entry = governance_service.post_entry(
        db, group.market_id, group=f"ffg:{group.id}",
        from_account=from_acc, to_account=LedgerAccount.node_service_revenue,
        amount=group.fee_rials,
        note=f"دستمزد خدمت {group.service} گره #{group.node_id} — سفارش {sub.sub_number if sub else group.seller_order_id}",
        entity_type="fulfillment_group", entity_id=group.id)
    group.fee_entry_id = entry.id
    db.flush()


def seller_paid_node_fees(db: Session, seller_order_id: int) -> int:
    """جمع دستمزد گره‌ای که فروشنده پرداخت‌کننده است و گروهش تحویل شده — کاهندهٔ تسویه."""
    return db.query(func.coalesce(func.sum(FulfillmentGroup.fee_rials), 0)).filter(
        FulfillmentGroup.seller_order_id == seller_order_id,
        FulfillmentGroup.fee_payer == "seller",
        FulfillmentGroup.status == GroupStatus.delivered,
    ).scalar() or 0


def _group_order_items(db: Session, group: FulfillmentGroup) -> list:
    from app.models import FulfillmentItem, OrderItem
    rows = db.query(OrderItem).join(FulfillmentItem,
                                    FulfillmentItem.order_item_id == OrderItem.id).filter(
        FulfillmentItem.group_id == group.id).all()
    return rows


# ────────────────────────────────────────────── موجودی و نگهداری
def send_to_node(db: Session, offer: Offer, node: FulfillmentNode, *, qty: int,
                 actor: User, batch_ref: str | None = None,
                 note: str | None = None) -> StockMovement:
    """ارسال کالا به گره — مالکیت دست‌نخورده؛ مبدا بلافاصله از موجودی قابل‌فروش خارج می‌شود."""
    if qty <= 0:
        raise ValidationError("تعداد ارسال باید مثبت باشد")
    if not node.is_active:
        raise Conflict("این گره فعال نیست")
    agreement = agreement_for_open_order(db, offer.seller_profile_id, node.id)
    if agreement is None:
        raise Conflict("برای ارسال کالا به این گره، توافق نسخه‌دار پذیرفته‌شده لازم است")
    res = db.execute(
        update(InventoryBalance)
        .where(InventoryBalance.offer_id == offer.id,
               InventoryBalance.on_hand >= qty)
        .values(on_hand=InventoryBalance.on_hand - qty)
    )
    if res.rowcount == 0:
        raise Conflict("موجودی قابل ارسال کافی نیست", code="insufficient_stock")
    movement = StockMovement(
        market_id=offer.market_id, offer_id=offer.id,
        owner_seller_profile_id=offer.seller_profile_id, node_id=node.id,
        type=MovementType.send_to_node, qty=qty, status=MovementStatus.in_transit,
        batch_ref=batch_ref, note=note, sent_by_id=actor.id)
    db.add(movement)
    db.flush()
    audit_service.log_action(db, action="fulfillment.stock_send", market_id=offer.market_id,
                             actor=actor, entity_type="stock_movement", entity_id=movement.id,
                             after={"offer_id": offer.id, "node_id": node.id, "qty": qty})
    return movement


def _position(db: Session, node_id: int, owner_seller_profile_id: int, offer_id: int,
              market_id: int) -> CustodyPosition:
    pos = db.query(CustodyPosition).filter(
        CustodyPosition.node_id == node_id,
        CustodyPosition.owner_seller_profile_id == owner_seller_profile_id,
        CustodyPosition.offer_id == offer_id).first()
    if pos is None:
        pos = CustodyPosition(market_id=market_id, node_id=node_id,
                              owner_seller_profile_id=owner_seller_profile_id,
                              offer_id=offer_id, qty=0, quarantined_qty=0)
        db.add(pos)
        db.flush()
    return pos


def _custody_event(db: Session, position: CustodyPosition, *, event_type: CustodyEventType,
                   qty: int, actor: User | None = None, ref_movement_id: int | None = None,
                   ref_group_id: int | None = None, note: str | None = None) -> CustodyEvent:
    ev = CustodyEvent(
        market_id=position.market_id, node_id=position.node_id,
        owner_seller_profile_id=position.owner_seller_profile_id, offer_id=position.offer_id,
        event_type=event_type, qty=qty, position_qty_after=position.qty,
        ref_movement_id=ref_movement_id, ref_group_id=ref_group_id, note=note,
        actor_id=actor.id if actor else None)
    db.add(ev)
    db.flush()
    return ev


def confirm_receipt(db: Session, movement: StockMovement, operator: User, *,
                    qty_received: int, note: str | None = None) -> StockMovement:
    """تأیید دریافت — پیش از این لحظه کالا در هیچ مقصدی قابل‌فروش نبوده است."""
    if movement.status != MovementStatus.in_transit:
        raise Conflict("این ارسال قبلاً نتیجه‌گذاری شده است")
    if qty_received < 0 or qty_received > movement.qty:
        raise ValidationError("تعداد دریافت‌شده نامعتبر است")
    movement.qty_confirmed = qty_received
    movement.shortage_qty = movement.qty - qty_received
    movement.status = MovementStatus.confirmed
    movement.received_by_id = operator.id
    movement.received_at = now_utc()

    position = _position(db, movement.node_id, movement.owner_seller_profile_id,
                         movement.offer_id, movement.market_id)
    if qty_received:
        res = db.execute(update(CustodyPosition)
                         .where(CustodyPosition.id == position.id)
                         .values(qty=CustodyPosition.qty + qty_received))
        db.flush()
        position = db.get(CustodyPosition, position.id)
    _custody_event(db, position, event_type=CustodyEventType.receive, qty=qty_received,
                   actor=operator, ref_movement_id=movement.id, note=note)
    if movement.shortage_qty:
        # کسری به بازهٔ حمل/نگهداری نسبت داده می‌شود؛ بدون جریمه یا امتیاز منفی خودکار
        _custody_event(db, position, event_type=CustodyEventType.shortage,
                       qty=movement.shortage_qty, actor=operator,
                       ref_movement_id=movement.id,
                       note=note or f"کسری دریافت {movement.shortage_qty} از {movement.qty}")
        owner_user_id = db.query(SellerProfile.user_id).filter(
            SellerProfile.id == movement.owner_seller_profile_id).scalar()
        if owner_user_id:
            notification_service.notify(
                db, owner_user_id,
                type="fulfillment.shortage", title="کسری در دریافت گره",
                body=f"در دریافت {movement.qty} عدد عرضه #{movement.offer_id} در گره، "
                     f"{movement.shortage_qty} عدد کسری ثبت شد؛ جهت بررسی انسانی در رویدادهای نگهداری موجود است.",
                market_id=movement.market_id)
    db.flush()
    audit_service.log_action(db, action="fulfillment.stock_receive", market_id=movement.market_id,
                             actor=operator, entity_type="stock_movement", entity_id=movement.id,
                             after={"qty_received": qty_received, "shortage_qty": movement.shortage_qty})
    return movement


def reject_receipt(db: Session, movement: StockMovement, operator: User, *,
                   note: str | None = None) -> StockMovement:
    if movement.status != MovementStatus.in_transit:
        raise Conflict("این ارسال قبلاً نتیجه‌گذاری شده است")
    movement.status = MovementStatus.rejected
    movement.received_by_id = operator.id
    movement.received_at = now_utc()
    res = db.execute(update(InventoryBalance)
                     .where(InventoryBalance.offer_id == movement.offer_id)
                     .values(on_hand=InventoryBalance.on_hand + movement.qty))
    if res.rowcount == 0:
        raise Conflict("موجودی مرجع عرضه یافت نشد")
    db.flush()
    audit_service.log_action(db, action="fulfillment.stock_reject", market_id=movement.market_id,
                             actor=operator, entity_type="stock_movement", entity_id=movement.id,
                             after={"note": note, "qty": movement.qty})
    return movement


def return_to_seller(db: Session, position: CustodyPosition, operator: User, *,
                     qty: int, note: str | None = None) -> StockMovement:
    if qty <= 0:
        raise ValidationError("تعداد عودت باید مثبت باشد")
    res = db.execute(update(CustodyPosition)
                     .where(CustodyPosition.id == position.id,
                            CustodyPosition.qty >= qty,
                            CustodyPosition.quarantined_qty == 0)
                     .values(qty=CustodyPosition.qty - qty))
    if res.rowcount == 0:
        raise Conflict("موجودی نزد گره برای عودت کافی نیست")
    res2 = db.execute(update(InventoryBalance)
                      .where(InventoryBalance.offer_id == position.offer_id)
                      .values(on_hand=InventoryBalance.on_hand + qty))
    if res2.rowcount == 0:
        raise Conflict("موجودی مرجع عرضه یافت نشد")
    movement = StockMovement(
        market_id=position.market_id, offer_id=position.offer_id,
        owner_seller_profile_id=position.owner_seller_profile_id, node_id=position.node_id,
        type=MovementType.return_to_seller, qty=qty, qty_confirmed=qty,
        status=MovementStatus.confirmed, note=note, received_by_id=operator.id,
        received_at=now_utc())
    db.add(movement)
    db.flush()
    position = db.get(CustodyPosition, position.id)
    _custody_event(db, position, event_type=CustodyEventType.return_to_owner, qty=qty,
                   actor=operator, ref_movement_id=movement.id, note=note)
    db.flush()
    audit_service.log_action(db, action="fulfillment.stock_return", market_id=position.market_id,
                             actor=operator, entity_type="stock_movement", entity_id=movement.id,
                             after={"qty": qty, "note": note})
    return movement


def count_position(db: Session, position: CustodyPosition, operator: User, *,
                   counted_qty: int, note: str | None = None) -> CustodyEvent:
    """شمارش دوره‌ای — مغایرت فقط «هشدار برای بررسی انسانی» است؛ بدون جریمهٔ خودکار."""
    if counted_qty < 0 or counted_qty > position.qty + position.quarantined_qty:
        raise ValidationError("تعداد شمارش‌شده نامعتبر است")
    delta = counted_qty - (position.qty + position.quarantined_qty)
    if delta != 0:
        res = db.execute(update(CustodyPosition)
                         .where(CustodyPosition.id == position.id)
                         .values(qty=CustodyPosition.qty + delta))
        db.flush()
        position = db.get(CustodyPosition, position.id)
    return _custody_event(db, position, event_type=CustodyEventType.count, qty=delta,
                          actor=operator, note=note or f"شمارش: {counted_qty} (مغایرت {delta:+d})")


def quarantine(db: Session, position: CustodyPosition, operator: User, *,
               qty: int, note: str | None = None, release: bool = False) -> CustodyEvent:
    if qty <= 0:
        raise ValidationError("تعداد باید مثبت باشد")
    if release:
        res = db.execute(update(CustodyPosition)
                         .where(CustodyPosition.id == position.id,
                                CustodyPosition.quarantined_qty >= qty)
                         .values(quarantined_qty=CustodyPosition.quarantined_qty - qty,
                                 qty=CustodyPosition.qty + qty))
        if res.rowcount == 0:
            raise Conflict("کالای قرنطینه‌شده به این تعداد وجود ندارد")
        event_type = CustodyEventType.release_quarantine
    else:
        res = db.execute(update(CustodyPosition)
                         .where(CustodyPosition.id == position.id,
                                CustodyPosition.qty >= qty)
                         .values(qty=CustodyPosition.qty - qty,
                                 quarantined_qty=CustodyPosition.quarantined_qty + qty))
        if res.rowcount == 0:
            raise Conflict("موجودی سالم برای قرنطینه کافی نیست")
        event_type = CustodyEventType.quarantine
    db.flush()
    position = db.get(CustodyPosition, position.id)
    return _custody_event(db, position, event_type=event_type, qty=qty,
                          actor=operator, note=note or "کالای مشکوک تا بررسی از عرضه خارج شد")


def _deliver_out_position(db: Session, group: FulfillmentGroup) -> None:
    """خروج کالا از موقعیت گره با تحویل خریدار — اگر فروشنده کالا را خودش آورده باشد
    موقعیتی وجود ندارد و این مرحله بی‌اثر است (بدون خطا)."""
    for item in db.query(OrderItem).join(
            FulfillmentItem, FulfillmentItem.order_item_id == OrderItem.id).filter(
            FulfillmentItem.group_id == group.id).all():
        pos = db.query(CustodyPosition).filter(
            CustodyPosition.node_id == group.node_id,
            CustodyPosition.offer_id == item.offer_id).first()
        if pos is None or pos.qty < item.qty:
            continue  # تحویل از موجودی فروشنده، نه از موقعیت گره
        db.execute(update(CustodyPosition)
                   .where(CustodyPosition.id == pos.id, CustodyPosition.qty >= item.qty)
                   .values(qty=CustodyPosition.qty - item.qty))
        db.flush()
        pos = db.get(CustodyPosition, pos.id)
        _custody_event(db, pos, event_type=CustodyEventType.deliver_out, qty=item.qty,
                       ref_group_id=group.id, note="تحویل به خریدار با کد دریافت")


# ────────────────────────────────────────────── ایزولگی اپراتور
def ensure_node_operator(db: Session, node: FulfillmentNode, user: User) -> None:
    """اپراتور گره فقط عملیات همان گره را می‌بیند؛ مدیر برج/ابرمدیر برای پایش و پایلوت مجاز است."""
    if user.is_super_admin:
        return
    op_row = db.query(NodeOperator).filter(
        NodeOperator.node_id == node.id, NodeOperator.user_id == user.id,
        NodeOperator.is_active == True,  # noqa: E712
    ).first()
    if op_row is not None:
        return
    ra = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == node.market_id, RoleAssignment.user_id == user.id,
        RoleAssignment.role == MarketRole.market_admin, RoleAssignment.is_active == True,  # noqa: E712
    ).first()
    if ra is not None:
        return
    raise PermissionDenied("شما اپراتور این گره نیستید")


# ────────────────────────────────────────────── بازهٔ دریافت با ظرفیت واقعی (v1.15)
def create_window(db: Session, node: FulfillmentNode, actor: User, *,
                  starts_at: datetime, ends_at: datetime, capacity: int,
                  note: str | None = None) -> NodePickupWindow:
    """تعریف بازهٔ دریافت عینی (تاریخ‌دار) — وعدهٔ تحویل بر پایهٔ ظرفیت واقعی."""
    if ends_at <= starts_at:
        raise ValidationError("پایان بازه باید پس از شروع آن باشد")
    if capacity < 1:
        raise ValidationError("ظرفیت بازه باید حداقل ۱ باشد")
    window = NodePickupWindow(node_id=node.id, starts_at=starts_at, ends_at=ends_at,
                              capacity=int(capacity), note=(note or None),
                              created_by_id=actor.id)
    db.add(window)
    db.flush()
    audit_service.log_action(db, action="fulfillment.window_create", market_id=node.market_id,
                             actor=actor, entity_type="node_pickup_window", entity_id=window.id,
                             after={"starts_at": window.starts_at.isoformat(),
                                    "ends_at": window.ends_at.isoformat(),
                                    "capacity": window.capacity})
    return window


def update_window(db: Session, window: NodePickupWindow, actor: User, data: dict) -> NodePickupWindow:
    """فعال/غیرفعال‌سازی یا اصلاح ظرفیت — ظرفیت جدید نمی‌تواند کمتر از رزروهای جاری باشد."""
    used = db.query(func.count(NodeWindowReservation.id)).filter(
        NodeWindowReservation.window_id == window.id,
        NodeWindowReservation.released_at.is_(None)).scalar() or 0
    if "capacity" in data and data["capacity"] is not None:
        if int(data["capacity"]) < used:
            raise Conflict(f"ظرفیت نمی‌تواند کمتر از رزروهای جاری ({used}) باشد")
    if "is_active" in data and data["is_active"] is not None and not data["is_active"]:
        for g in db.query(FulfillmentGroup).filter(
                FulfillmentGroup.window_id == window.id,
                FulfillmentGroup.status.in_([GroupStatus.pending, GroupStatus.preparing])).all():
            release_group_reservation(db, g)
    for field in ("starts_at", "ends_at", "capacity", "is_active", "note"):
        if field in data and data[field] is not None:
            setattr(window, field, data[field])
    db.flush()
    audit_service.log_action(db, action="fulfillment.window_update",
                             market_id=db.get(FulfillmentNode, window.node_id).market_id,
                             actor=actor, entity_type="node_pickup_window", entity_id=window.id,
                             after={k: data[k] for k in data if k in ("capacity", "is_active")})
    return window


def _capacity_left(db: Session, window: NodePickupWindow) -> int:
    used = db.query(func.count(NodeWindowReservation.id)).filter(
        NodeWindowReservation.window_id == window.id,
        NodeWindowReservation.released_at.is_(None)).scalar() or 0
    return max(0, int(window.capacity) - int(used))


def serialize_window(w: NodePickupWindow, capacity_left: int) -> dict:
    return {
        "id": w.id, "node_id": w.node_id,
        "starts_at": w.starts_at.isoformat(), "ends_at": w.ends_at.isoformat(),
        "capacity": w.capacity, "capacity_left": capacity_left,
        "is_active": w.is_active, "note": w.note,
    }


def upcoming_windows(db: Session, node_id: int, *, limit: int = 5,
                     now: datetime | None = None) -> list[dict]:
    """بازه‌های آیندهٔ فعال با ظرفیت آزاد — فقط این‌ها به خریدار نشان داده می‌شود."""
    now = now or now_utc()
    rows = db.query(NodePickupWindow).filter(
        NodePickupWindow.node_id == node_id,
        NodePickupWindow.is_active == True,  # noqa: E712
        NodePickupWindow.ends_at > now,
    ).order_by(NodePickupWindow.starts_at).limit(limit * 3).all()
    out = []
    for w in rows:
        left = _capacity_left(db, w)
        if left <= 0:
            continue  # پر — گزینهٔ خریدار نیست؛ دلیل و بازهٔ جایگزین خودش نشان داده می‌شود
        out.append(serialize_window(w, left))
        if len(out) >= limit:
            break
    return out


def windows_all(db: Session, node_id: int, *, include_past: bool = False) -> list[dict]:
    """فهرست کامل برای اپراتور — با شمار رزرو و ظرفیت آزاد."""
    now = now_utc()
    q = db.query(NodePickupWindow).filter(NodePickupWindow.node_id == node_id)
    if not include_past:
        q = q.filter(NodePickupWindow.ends_at > now)
    rows = q.order_by(NodePickupWindow.starts_at).all()
    return [serialize_window(w, _capacity_left(db, w)) for w in rows]


def serialize_group_window(db: Session, group: FulfillmentGroup) -> dict | None:
    """اطلاعات بازهٔ گروه برای رسید و پیگیری — وعدهٔ تحویل قابل‌فهم برای خریدار."""
    if group.window_id is None:
        return None
    w = db.get(NodePickupWindow, group.window_id)
    if w is None:
        return None
    return {"id": w.id, "starts_at": w.starts_at.isoformat(), "ends_at": w.ends_at.isoformat(),
            "note": w.note, "due_at": (group.due_at.isoformat() if group.due_at else None)}


# ────────────────────────────────────────────── رسید شفاف (v1.15)
RESPONSIBLE = {"delivery_point": "فروشگاه برج", "direct": "فروشنده",
               "custody": "فروشگاه برج", "welfare_distribution": "فروشگاه برج",
               "in_person_sales": "فروشگاه برج"}


def group_receipt_row(db: Session, group: FulfillmentGroup) -> dict:
    """ردیف رسید یک گروه اجرا — چه کسی مسئول تحویل است و سهم خدمت چقدر است."""
    items = _group_order_items(db, group)
    node = db.get(FulfillmentNode, group.node_id) if group.node_id else None
    return {
        "group_id": group.id,
        "service": group.service,
        "responsible": RESPONSIBLE.get(str(group.service), "فروشنده"),
        "node_name": node.name if node else None,
        "status": group.status,
        "due_at": (group.due_at.isoformat() if group.due_at else None),
        "window": serialize_group_window(db, group),
        "items": [{"title": i.title, "qty": i.qty, "unit_price_rials": i.unit_price_rials,
                   "total_price_rials": i.total_price_rials} for i in items],
        "items_total_rials": sum(i.total_price_rials for i in items),
        "fee_rials": group.fee_rials if group.fee_payer == "buyer" else 0,
        "fee_payer": group.fee_payer,
        "fee_note": ("هزینهٔ خدمت فروشگاه برج" if group.fee_payer == "buyer" and group.fee_rials
                     else ("هزینهٔ خدمت به عهدهٔ فروشنده است" if group.fee_payer == "seller"
                           else None)),
    }


def sub_receipt(db: Session, sub: SellerOrder) -> dict:
    """رسید شفاف یک زیرسفارش — اقلام، هزینه‌ها و مسئول تحویل هر بخش."""
    profile = db.get(SellerProfile, sub.seller_profile_id)
    groups = [group_receipt_row(db, g) for g in groups_of_sub(db, sub.id)]
    return {
        "seller_order_id": sub.id,
        "sub_number": sub.sub_number,
        "seller_name": profile.display_name if profile else None,
        "status": sub.status,
        "items_total_rials": sub.items_total_rials,
        "delivery_fee_rials": sub.delivery_fee_rials,
        "groups": groups,
        "node_fee_total_rials": sum(g["fee_rials"] for g in groups),
        "total_rials": sub.total_rials,
    }


def order_receipt(db: Session, order: Order) -> dict:
    """رسید شفاف کامل سفارش — خریدار بدون تماس با مدیر باید بفهمد مبلغ نهایی چگونه
    محاسبه شده، مسئول تحویل کیست و برای کسری کجا اقدام کند."""
    subs = db.query(SellerOrder).filter(SellerOrder.order_id == order.id) \
        .order_by(SellerOrder.sub_number).all()
    return {
        "order_id": order.id,
        "order_number": order.order_number,
        "status": order.status,
        "created_at": (order.created_at.isoformat() if order.created_at else None),
        "subtotal_rials": order.subtotal_rials,
        "delivery_total_rials": order.delivery_total_rials,
        "node_fee_total_rials": order.node_fee_total_rials,
        "total_rials": order.total_rials,
        "seller_orders": [sub_receipt(db, s) for s in subs],
        "guidance": {
            "shortage": "برای کسری، عدم تطابق یا دریافت‌نشده‌ی کالا از مرکز اختلاف اقدام کنید.",
            "route": "/disputes",
            "responsible_note": "مسئول تحویل هر بخش کنار همان بخش در رسید مشخص است.",
        },
    }
