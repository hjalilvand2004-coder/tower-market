"""سرویس کنترل قابلیت‌ها — محاسبهٔ مجوز مؤثر عملیات‌محور و اعمال آن در هر عملیات (v1.16).

ترتیب قواعد (از پیش مشخص):
۱) محدودیت سراسری ابرمدیر بر تنظیم برج مقدم است؛
۲) در برج: قاعدهٔ نقش‌و‌دسته ← قاعدهٔ نقش یا دسته ← پیش‌فرض برج؛
۳) تداخل هم‌سطح → نتیجهٔ محدودکننده‌تر؛ تداخل مبهم در زمان انتشار رد می‌شود؛
۴) وضعیت پایلوت، تاریخ اعتبار و پیش‌نیازهای عملیاتی کنترل می‌شود.
"""
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.errors import PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (Category, FeatureDefinition, FeatureGlobalConstraint, FeaturePilotEnrollment,
                        FeaturePolicyVersion, FeatureRule, FeatureStatus, FulfillmentGroup,
                        GroupStatus, MarketRole, Offer, OfferStatus, PolicyStatus, RuleScope,
                        WelfareCampaign, WelfareCampaignStatus)

STATUS_ORDER = {  # هرچه بزرگ‌تر، محدودکننده‌تر
    FeatureStatus.active: 0,
    FeatureStatus.pilot_only: 1,
    FeatureStatus.new_ops_paused: 2,
    FeatureStatus.disabled: 3,
}
SCOPE_PRECEDENCE = {  # قاعدهٔ نقش‌و‌دسته قوی‌تر از قاعدهٔ نقش/دستهٔ تنها است
    RuleScope.market_default: 0,
    RuleScope.category: 1,
    RuleScope.role: 1,
    RuleScope.role_category: 2,
}

STATUS_FA = {
    FeatureStatus.active: "فعال",
    FeatureStatus.pilot_only: "فقط پایلوت",
    FeatureStatus.new_ops_paused: "توقف عملیات جدید",
    FeatureStatus.disabled: "غیرفعال",
}

# ── فهرست قابلیت‌ها و عملیات قابل تنظیم (کلید کلی «فروشگاه فعال» کافی نیست) ──
FEATURES: dict[str, dict] = {
    "retail": {
        "title": "فروش خرد",
        "description": "ایجاد و انتشار عرضه و پذیرش خرید جدید",
        "ops": [
            {"key": "create_offer", "title": "ایجاد عرضه", "new_op": True},
            {"key": "submit_for_review", "title": "ارسال برای بررسی", "new_op": True},
            {"key": "publish_offer", "title": "انتشار عرضه", "new_op": True},
            {"key": "accept_new_orders", "title": "پذیرش خرید جدید", "new_op": True},
        ],
    },
    "store": {
        "title": "فروشگاه فیزیکی",
        "description": "رزرو دریافت، نگهداری موقت، فروش حضوری و توزیع کارزار",
        "ops": [
            {"key": "reserve_window", "title": "رزرو بازهٔ دریافت", "new_op": True},
            {"key": "hold_items", "title": "نگهداری موقت اقلام", "new_op": False},
            {"key": "pos_sale", "title": "فروش حضوری", "new_op": True},
            {"key": "campaign_distribution", "title": "توزیع کارزار", "new_op": False},
        ],
    },
    "groupbuy": {
        "title": "خرید تجمیعی",
        "description": "ایجاد کارزار، انتشار، پذیرش تعهد و شروع پرداخت",
        "ops": [
            {"key": "create_campaign", "title": "ایجاد کارزار", "new_op": True},
            {"key": "publish_campaign", "title": "انتشار کارزار", "new_op": True},
            {"key": "accept_commitment", "title": "پذیرش تعهد", "new_op": True},
            {"key": "start_payment", "title": "شروع پرداخت", "new_op": True},
        ],
    },
    "review": {
        "title": "داوری عرضه",
        "description": "ایجاد پروندهٔ جدید، الزام بررسی گروهی، اجازهٔ انتشار پس از تصمیم",
        "ops": [
            {"key": "create_case", "title": "ایجاد پروندهٔ بررسی", "new_op": True},
            {"key": "require_group_review", "title": "الزام بررسی گروهی دسته", "new_op": False},
            {"key": "publish_after_decision", "title": "انتشار پس از تصمیم", "new_op": False},
        ],
    },
    "pricing": {
        "title": "قیمت بیرونی",
        "description": "ثبت لینک، واکشی خودکار، نمایش به داور و نمایش به خریدار",
        "ops": [
            {"key": "submit_link", "title": "ثبت لینک شاهد", "new_op": True},
            {"key": "auto_fetch", "title": "واکشی خودکار", "new_op": True},
            {"key": "show_to_reviewer", "title": "نمایش به داور", "new_op": False},
            {"key": "show_to_buyer", "title": "نمایش به خریدار", "new_op": False},
        ],
    },
    "participation": {
        "title": "مشارکت",
        "description": "ایجاد نظرسنجی مشورتی و انتشار فراخوان جدید",
        "ops": [
            {"key": "create_survey", "title": "ایجاد نظرسنجی مشورتی", "new_op": True},
            {"key": "create_callout", "title": "انتشار فراخوان جدید", "new_op": True},
        ],
    },
}

TEMPLATES: dict[str, dict] = {
    "basic": {
        "title": "راه‌اندازی پایه",
        "note": "فروش کالاهای کم‌ریسک، تأیید فعلی مدیر و تحویل مستقیم؛ فروشگاه، خرید تجمیعی و قیمت بیرونی خاموش.",
        "rules": [
            {"feature": "store", "ops": None, "status": FeatureStatus.disabled},
            {"feature": "groupbuy", "ops": None, "status": FeatureStatus.disabled},
            {"feature": "pricing", "ops": None, "status": FeatureStatus.disabled},
        ],
        "pilots": [],
    },
    "pilot": {
        "title": "پایلوت کنترل‌شده",
        "note": "فروشگاه برج با فروشندگان داوطلب و ظرفیت محدود؛ داوری گروهی برای برخی دسته‌ها؛ ثبت لینک قیمت فعال.",
        "rules": [
            {"feature": "store", "ops": None, "status": FeatureStatus.pilot_only},
            {"feature": "groupbuy", "ops": ["create_campaign", "publish_campaign"],
             "status": FeatureStatus.pilot_only},
            {"feature": "pricing", "ops": ["submit_link", "show_to_reviewer"],
             "status": FeatureStatus.pilot_only},
            {"feature": "pricing", "ops": ["auto_fetch", "show_to_buyer"],
             "status": FeatureStatus.disabled},
        ],
        "pilots": ["store", "groupbuy", "pricing"],
    },
    "full": {
        "title": "بهره‌برداری گسترده",
        "note": "فروش امانی، خرید تجمیعی و مقایسهٔ بیرونی فعال؛ پیش‌نیازهای عملیاتی هر مسیر کنترل می‌شود.",
        "rules": [
            {"feature": "store", "ops": None, "status": FeatureStatus.active},
            {"feature": "groupbuy", "ops": None, "status": FeatureStatus.active},
            {"feature": "review", "ops": ["require_group_review"], "status": FeatureStatus.pilot_only},
            {"feature": "pricing", "ops": None, "status": FeatureStatus.active},
        ],
        "pilots": ["review"],
    },
}


def ensure_definitions(db: Session) -> None:
    """ثبت تعریف قابلیت‌ها (idempotent) — در init_db فراخوانی می‌شود."""
    for key, spec in FEATURES.items():
        row = db.query(FeatureDefinition).filter(FeatureDefinition.key == key).first()
        if row is None:
            db.add(FeatureDefinition(key=key, title=spec["title"],
                                     description=spec["description"], ops=spec["ops"]))
        else:
            row.title, row.ops = spec["title"], spec["ops"]


def _rule_in_window(rule: FeatureRule, at) -> bool:
    if rule.starts_at is not None and at < rule.starts_at:
        return False
    if rule.ends_at is not None and at > rule.ends_at:
        return False
    return True


def _published_version(db: Session, market_id: int) -> FeaturePolicyVersion | None:
    return db.query(FeaturePolicyVersion).filter(
        FeaturePolicyVersion.market_id == market_id,
        FeaturePolicyVersion.status == PolicyStatus.published,
    ).order_by(FeaturePolicyVersion.version_no.desc()).first()


def _global_constraint(db: Session, feature_key: str) -> FeatureGlobalConstraint | None:
    return db.query(FeatureGlobalConstraint).filter(
        FeatureGlobalConstraint.feature_key == feature_key,
        FeatureGlobalConstraint.is_active == True,  # noqa: E712
    ).order_by(FeatureGlobalConstraint.id.desc()).first()


def _pilot_active(db: Session, market_id: int, feature_key: str, at) -> bool:
    row = db.query(FeaturePilotEnrollment).filter(
        FeaturePilotEnrollment.market_id == market_id,
        FeaturePilotEnrollment.feature_key == feature_key,
        FeaturePilotEnrollment.is_active == True,  # noqa: E712
        FeaturePilotEnrollment.starts_at <= at,
    ).order_by(FeaturePilotEnrollment.id.desc()).first()
    if row is None:
        return False
    if row.ends_at is not None and at > row.ends_at:
        return False  # انقضای پایلوت = توقف عملیات جدید
    return True


def _normalize_op(feature_key: str | None, op_key: str) -> tuple[str, str]:
    """پذیرش هر دو شکل «feature.op» و op خام — کلیدهای فراخوانی یکدست می‌شوند."""
    if "." in op_key:
        f, op = op_key.split(".", 1)
        if feature_key is not None and f != feature_key:
            raise ValidationError("عملیات به این قابلیت تعلق ندارد")
        return f, op
    if feature_key is None:
        raise ValidationError("قابلیت نامعتبر است")
    return feature_key, op_key


def effective_status(db: Session, market_id: int, feature_key: str, op_key: str,
                     role: str | None = None, category_id: int | None = None,
                     at=None) -> tuple[str, str | None]:
    """(وضعیت مؤثر، دلیل فارسی) — کنترل کامل سمت سرور؛ کارت پنهان راه میان‌بر نیست."""
    at = at or now_utc()
    feature_key, op_key = _normalize_op(feature_key, op_key)
    spec = FEATURES.get(feature_key)
    if spec is None or not any(o["key"] == op_key for o in spec["ops"]):
        raise ValidationError("قابلیت یا عملیات نامعتبر است")

    # ۱) محدودیت سراسری — بر تنظیم برج مقدم است
    constraint = _global_constraint(db, feature_key)
    if constraint is not None:
        return constraint.status, f"محدودیت سراسری سامانه: {constraint.reason}"

    # ۲) قواعد نسخهٔ منتشرشدهٔ برج
    version = _published_version(db, market_id)
    if version is not None:
        rules = db.query(FeatureRule).filter(
            FeatureRule.policy_version_id == version.id,
            FeatureRule.feature_key == feature_key,
            FeatureRule.op_key == op_key,
        ).all()
        matching = [r for r in rules if _rule_in_window(r, at) and _rule_matches(r, role, category_id)]
        if matching:
            best_pre = max(SCOPE_PRECEDENCE[r.scope] for r in matching)
            top = [r for r in matching if SCOPE_PRECEDENCE[r.scope] == best_pre]
            # هم‌سطح → محدودکننده‌تر؛ دو قاعدهٔ هم‌سطح با وضعیت متفاوت = تداخل مبهم → محدودکننده‌تر
            status = max(top, key=lambda r: STATUS_ORDER[r.status]).status
            scope_fa = {RuleScope.market_default: "پیش‌فرض برج", RuleScope.role: "قاعدهٔ نقش",
                        RuleScope.category: "قاعدهٔ دستهٔ کالا", RuleScope.role_category: "قاعدهٔ نقش‌و‌دسته"}
            r0 = max(top, key=lambda r: STATUS_ORDER[r.status])
            reason = f"سیاست نسخهٔ {version.version_no} برج ({scope_fa.get(r0.scope, r0.scope)})"
            if r0.note:
                reason += f": {r0.note}"
            return status, reason

    # ۳) پیش‌فرض برج: فعال
    return FeatureStatus.active, None


def _rule_matches(rule: FeatureRule, role: str | None, category_id: int | None) -> bool:
    if rule.scope == RuleScope.market_default:
        return True
    if rule.scope == RuleScope.role:
        return rule.role is not None and rule.role == role
    if rule.scope == RuleScope.category:
        return rule.category_id is not None and rule.category_id == category_id
    if rule.scope == RuleScope.role_category:
        return (rule.role is not None and rule.role == role
                and rule.category_id is not None and rule.category_id == category_id)
    return False


def check_pilot(db: Session, market_id: int, feature_key: str, status: str, at=None) -> str | None:
    """اگر وضعیت pilot_only است و پایلوت فعال/در بازه نیست، دلیل توقف برمی‌گردد."""
    if status != FeatureStatus.pilot_only:
        return None
    at = at or now_utc()
    if _pilot_active(db, market_id, feature_key, at):
        return None
    return "این عملیات فقط در پایلوت فعال است و پایلوت ثبت‌شدهٔ فعالی برای آن وجود ندارد"


def assert_op_allowed(db: Session, market_id: int, op_key: str, role: str | None = None,
                      category_id: int | None = None, detail: str | None = None) -> None:
    """در هر عملیات سمت سرور اعمال می‌شود؛ تعهدات جاری مسیر مستقل خود را دارند."""
    feature_key, _, _ = resolve_op(op_key)
    status, reason = effective_status(db, market_id, feature_key, op_key,
                                      role=role, category_id=category_id)
    blocked_msg = None
    if status == FeatureStatus.disabled:
        blocked_msg = f"این قابلیت در برج غیرفعال است ({op_key})"
        if reason:
            blocked_msg += f" — {reason}"
        if detail:
            blocked_msg += f" ({detail})"
        raise PermissionDenied(blocked_msg)
    if status == FeatureStatus.new_ops_paused:
        op = get_op(feature_key, op_key)
        if op.get("new_op"):
            blocked_msg = f"عملیات جدید این قابلیت موقتاً متوقف است؛ سوابق و تعهدات جاری حفظ می‌شود"
            if reason:
                blocked_msg += f" — {reason}"
            raise PermissionDenied(blocked_msg)
    if status == FeatureStatus.pilot_only:
        pilot_reason = check_pilot(db, market_id, feature_key, status)
        if pilot_reason:
            raise PermissionDenied(f"{pilot_reason}" + (f" — {reason}" if reason else ""))


def resolve_op(op_key: str) -> tuple[str, str, bool]:
    """(feature_key, title, is_new_op) — با شکل «feature.op» یا op خام."""
    if "." in op_key:
        fkey, opkey = op_key.split(".", 1)
        spec = FEATURES.get(fkey)
        if spec is None:
            raise ValidationError("قابلیت نامعتبر است")
        for op in spec["ops"]:
            if op["key"] == opkey:
                return fkey, op["title"], op.get("new_op", False)
        raise ValidationError("عملیات نامعتبر است")
    for fkey, spec in FEATURES.items():
        for op in spec["ops"]:
            if op["key"] == op_key:
                return fkey, op["title"], op.get("new_op", False)
    raise ValidationError("عملیات نامعتبر است")


def get_op(feature_key: str, op_key: str) -> dict:
    fkey, opkey = _normalize_op(feature_key, op_key)
    for op in FEATURES[fkey]["ops"]:
        if op["key"] == opkey:
            return op
    raise ValidationError("عملیات نامعتبر است")


def user_market_role(db: Session, market_id: int, user) -> str:
    """نقش مؤثر کاربر برای سنجش قاعده — کاربرِ چندنقشی، نقشی را می‌گیرد که عملیات می‌خواهد."""
    from app.models import RoleAssignment
    if user.is_super_admin:
        return MarketRole.market_admin
    ras = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id,
        RoleAssignment.user_id == user.id,
        RoleAssignment.is_active == True,  # noqa: E712
    ).all()
    for preferred in (MarketRole.market_admin, "welfare_manager", MarketRole.seller,
                      MarketRole.delivery_agent, MarketRole.buyer):
        if any(ra.role == preferred for ra in ras):
            return preferred
    return MarketRole.buyer


def capabilities_map(db: Session, market_id: int, role: str,
                     category_id: int | None = None) -> dict:
    """قابلیت‌ها و عملیات مؤثر برای کاربر در برج فعال — خوراک کارت‌ها و مسیرهای رابط."""
    at = now_utc()
    features = []
    for fkey, spec in FEATURES.items():
        ops = []
        for op in spec["ops"]:
            status, reason = effective_status(db, market_id, fkey, op["key"],
                                              role=role, category_id=category_id, at=at)
            allowed = status == FeatureStatus.active or (
                status == FeatureStatus.new_ops_paused and not op.get("new_op"))
            if status == FeatureStatus.pilot_only:
                pilot_reason = check_pilot(db, market_id, fkey, status, at=at)
                if pilot_reason:
                    allowed, reason = False, pilot_reason
            ops.append({"key": op["key"], "title": op["title"], "status": status,
                        "status_fa": STATUS_FA.get(status, status),
                        "allowed": allowed, "reason": reason})
        features.append({"key": fkey, "title": spec["title"],
                         "description": spec["description"], "ops": ops})
    return {"market_id": market_id, "role": role, "features": features}


def find_conflicts(db: Session, policy_version_id: int) -> list[dict]:
    """تداخل مبهم در زمان انتشار رد می‌شود: دو قاعدهٔ هم‌پوشانِ هم‌سطح با وضعیت متفاوت."""
    rules = db.query(FeatureRule).filter(
        FeatureRule.policy_version_id == policy_version_id).all()
    conflicts = []
    for i, a in enumerate(rules):
        for b in rules[i + 1:]:
            if a.feature_key != b.feature_key or a.op_key != b.op_key:
                continue
            if a.status == b.status:
                continue
            pa, pb = SCOPE_PRECEDENCE[a.scope], SCOPE_PRECEDENCE[b.scope]
            if pa != pb:
                continue
            # هم‌سطح و هم‌پوشان (شامل جفتِ role↔category که هر دو می‌توانند منطبق شوند)
            overlap = (a.scope == b.scope
                       or (pa == SCOPE_PRECEDENCE[RuleScope.role]
                           and a.scope in (RuleScope.role, RuleScope.category)
                           and b.scope in (RuleScope.role, RuleScope.category)))
            if overlap:
                conflicts.append({
                    "feature_key": a.feature_key, "op_key": a.op_key,
                    "rules": [_rule_label(a), _rule_label(b)],
                    "message": "دو قاعدهٔ هم‌سطح و هم‌پوشان با وضعیت متفاوت — قاعده را با سطح نقش‌و‌دسته دقیق کنید",
                })
    return conflicts


def _rule_label(r: FeatureRule) -> dict:
    return {"id": r.id, "scope": r.scope, "role": r.role, "category_id": r.category_id,
            "status": r.status, "status_fa": STATUS_FA.get(r.status, r.status)}


def affected_live_ops(db: Session, market_id: int) -> dict:
    """اثر بر عملیات جاری برای پیش‌نمایش — «رزرو جدید متوقف می‌شود؛ N بسته آماده تحویل مانده»."""
    active_offers = db.query(Offer).filter(Offer.market_id == market_id,
                                           Offer.status == OfferStatus.active).count()
    ready_packages = db.query(FulfillmentGroup).filter(
        FulfillmentGroup.market_id == market_id,
        FulfillmentGroup.status == GroupStatus.ready).count()
    open_campaigns = db.query(WelfareCampaign).filter(
        WelfareCampaign.market_id == market_id,
        WelfareCampaign.status.notin_([WelfareCampaignStatus.fulfilled,
                                       WelfareCampaignStatus.cancelled])).count()
    return {"active_offers": active_offers, "ready_store_packages": ready_packages,
            "open_campaigns": open_campaigns}


def publish_policy(db: Session, version: FeaturePolicyVersion, admin_id: int) -> None:
    conflicts = find_conflicts(db, version.id)
    if conflicts:
        raise ValidationError("انتشار سیاست به‌دلیل تداخل مبهم قواعد رد شد؛ "
                              "قواعد هم‌سطحِ هم‌پوشان را دقیق کنید",
                              details={"conflicts": conflicts})
    prev = db.query(FeaturePolicyVersion).filter(
        FeaturePolicyVersion.market_id == version.market_id,
        FeaturePolicyVersion.status == PolicyStatus.published,
        FeaturePolicyVersion.id != version.id,
    ).all()
    for p in prev:
        p.status = PolicyStatus.retired
        p.retired_at = now_utc()
    version.status = PolicyStatus.published
    version.published_at = now_utc()
    version.published_by_id = admin_id


def create_rule(db: Session, version: FeaturePolicyVersion, feature_key: str, op_key: str,
                scope: str, status: str, role: str | None = None,
                category_id: int | None = None, starts_at=None, ends_at=None,
                note: str | None = None) -> FeatureRule:
    fkey, _, _ = resolve_op(op_key)          # اعتبارسنجی وجود عملیات
    bare_op = op_key.split(".")[-1]          # قواعد با کلید خام ذخیره می‌شوند
    if fkey != feature_key:
        raise ValidationError("عملیات به این قابلیت تعلق ندارد")
    if scope == RuleScope.role_category and (role is None or category_id is None):
        raise ValidationError("قاعدهٔ نقش‌و‌دسته به هر دو مقدار نقش و دسته نیاز دارد")
    if scope == RuleScope.role and role is None:
        raise ValidationError("قاعدهٔ نقش به مقدار نقش نیاز دارد")
    if scope == RuleScope.category and category_id is None:
        raise ValidationError("قاعدهٔ دسته به شناسهٔ دسته نیاز دارد")
    if scope != RuleScope.market_default and scope not in (RuleScope.role, RuleScope.category,
                                                           RuleScope.role_category):
        raise ValidationError("دامنهٔ قاعده نامعتبر است")
    if status not in STATUS_ORDER:
        raise ValidationError("وضعیت قاعده نامعتبر است")
    if category_id is not None:
        cat = db.get(Category, category_id)
        if cat is None or cat.market_id != version.market_id:
            raise ValidationError("دسته به این برج تعلق ندارد")
    if starts_at and ends_at and starts_at > ends_at:
        raise ValidationError("بازهٔ زمانی قاعده نامعتبر است")
    rule = FeatureRule(policy_version_id=version.id, feature_key=feature_key, op_key=bare_op,
                       scope=scope, role=role, category_id=category_id, status=status,
                       starts_at=starts_at, ends_at=ends_at, note=note)
    db.add(rule)
    db.flush()
    return rule


def apply_template(db: Session, market_id: int, template_key: str, admin_id: int,
                   category_ids: list[int] | None = None) -> FeaturePolicyVersion:
    """الگوها فقط نقطهٔ شروع‌اند — یک نسخهٔ پیش‌نویس + پایلوت‌های ثبت‌شده می‌سازد."""
    tpl = TEMPLATES.get(template_key)
    if tpl is None:
        raise ValidationError("الگوی راه‌اندازی نامعتبر است")
    max_no = db.query(FeaturePolicyVersion.version_no).filter(
        FeaturePolicyVersion.market_id == market_id,
    ).order_by(FeaturePolicyVersion.version_no.desc()).first()
    version = FeaturePolicyVersion(market_id=market_id,
                                   version_no=(max_no[0] if max_no else 0) + 1,
                                   status=PolicyStatus.draft, note=f"الگوی «{tpl['title']}» — {tpl['note']}",
                                   created_by_id=admin_id)
    db.add(version)
    db.flush()
    at = now_utc()
    for r in tpl["rules"]:
        for op in FEATURES[r["feature"]]["ops"]:
            if r["ops"] is not None and op["key"] not in r["ops"]:
                continue
            for cid in (category_ids or [None]):
                create_rule(db, version, r["feature"], op["key"], RuleScope.market_default,
                            r["status"], starts_at=at, note=f"الگوی «{tpl['title']}»")
    for fkey in tpl["pilots"]:
        db.add(FeaturePilotEnrollment(market_id=market_id, feature_key=fkey,
                                      template_key=template_key, starts_at=at,
                                      ends_at=at + timedelta(days=30), created_by_id=admin_id))
    db.flush()
    return version
