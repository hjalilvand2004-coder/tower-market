"""دادهٔ دمو — اجرا:  python -m app.seed   (idempotent است)

حساب‌های نمونه (ورود با OTP؛ در حالت توسعه کد در پاسخ API برمی‌گردد):
  09120000000  ابرمدیر سامانه (PIN مدیر: 123456)
  09120000001  مدیر برج «نگین»
  09120000002  ساکن فروشنده (تأییدشده)
  09120000003  ساکن خریدار
  09120000004  ساکن خریدار دوم
  09120000005  نمایندهٔ تحویل

کد عضویت برج برای ثبت‌نام ساکنان جدید: NGIN100
"""
from datetime import datetime, timedelta, timezone

from app.core.db import SessionLocal, init_db
from app.core.security import hash_secret, now_utc
from app.models import (AgreementStatus, Category, DeliveryMethod, ExternalCatalogCache,
                        FulfillmentNode, InventoryBalance,
                        Market, MarketRole, MarketRules, Membership, MembershipStatus,
                        NodeCapability, NodeOperator, NodeService, Offer, OfferStatus, Product,
                        ProductSource, RoleAssignment, SellerNodeAgreementVersion,
                        SellerPermission, SellerProfile, SellerProfileStatus, SupplySource,
                        TrainingCompletion, Unit, User)


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        market = db.query(Market).filter(Market.code == "NGIN100").first()
        if market is not None:
            print("دادهٔ دمو از قبل وجود دارد؛ کاری انجام نشد.")
            return

        # ---------- کاربران ----------
        def user(phone: str, name: str, *, super_admin: bool = False) -> User:
            u = db.query(User).filter(User.phone == phone).first()
            if u is None:
                u = User(phone=phone, full_name=name, is_super_admin=super_admin)
                db.add(u)
                db.flush()
            return u

        superadmin = user("09120000000", "ابرمدیر سامانه", super_admin=True)
        superadmin.admin_pin_hash = hash_secret("123456")
        tower_admin = user("09120000001", "مدیر برج نگین")
        seller_user = user("09120000002", "سارا محمدی")
        buyer1 = user("09120000003", "علی رضایی")
        buyer2 = user("09120000004", "مریم کریمی")
        agent_user = user("09120000005", "نمایندهٔ تحویل")

        # ---------- بازار ----------
        market = Market(name="برج نگین", code="NGIN100", address="تهران، خیابان نگین، پلاک ۱۲",
                        created_by_id=superadmin.id)
        db.add(market)
        db.flush()
        db.add(MarketRules(market_id=market.id, commission_percent=5,
                           payment_deadline_minutes=30, allow_reviews=True,
                           allow_supply_chain=True, offer_edit_requires_reapproval=False,
                           delivery_methods=[DeliveryMethod.door, DeliveryMethod.lobby,
                                             DeliveryMethod.pickup, DeliveryMethod.agent]))

        for u, role in ((tower_admin, MarketRole.market_admin), (seller_user, MarketRole.buyer),
                        (buyer1, MarketRole.buyer), (buyer2, MarketRole.buyer),
                        (agent_user, MarketRole.delivery_agent)):
            db.add(RoleAssignment(market_id=market.id, user_id=u.id, role=role,
                                  granted_by_id=superadmin.id, created_at=now_utc()))
        for u in (seller_user, buyer1, buyer2):
            db.add(Membership(market_id=market.id, user_id=u.id, full_name=u.full_name,
                              status=MembershipStatus.active, requested_at=now_utc()))
        for u in (tower_admin, agent_user):
            db.add(Membership(market_id=market.id, user_id=u.id, full_name=u.full_name,
                              status=MembershipStatus.active, requested_at=now_utc()))

        # ---------- دسته‌ها ----------
        cat_grocery = Category(market_id=market.id, name="خواربار", is_allowed=True, sort=1)
        cat_fruit = Category(market_id=market.id, name="میوه و سبزیجات", is_allowed=True, sort=2)
        cat_tobacco = Category(market_id=market.id, name="سیگار و دخانیات", is_allowed=False, sort=9)
        db.add_all([cat_grocery, cat_fruit, cat_tobacco])
        db.flush()

        # ---------- فروشندهٔ تأییدشده ----------
        profile = SellerProfile(
            market_id=market.id, user_id=seller_user.id,
            display_name="فروشگاه ساکنان - واحد ۱۲",
            description="عرضهٔ خواربار و میوهٔ تازه برای همسایه‌ها",
            proposed_categories=["خواربار", "میوه و سبزیجات"],
            supply_methods=["موجودی شخصی", "زنجیرهٔ تأمین"],
            delivery_methods=["door", "lobby"],
            working_hours={"start": "08:00", "end": "22:00"},
            settlement_info={"card": "6037-****-****-1234"},
            status=SellerProfileStatus.approved,
            approved_at=now_utc(),
        )
        db.add(profile)
        db.flush()
        db.add(RoleAssignment(market_id=market.id, user_id=seller_user.id,
                              role=MarketRole.seller, granted_by_id=tower_admin.id,
                              created_at=now_utc()))
        for cat in (cat_grocery, cat_fruit):
            db.add(SellerPermission(seller_profile_id=profile.id, category_id=cat.id,
                                    allowed_by_id=tower_admin.id, created_at=now_utc()))

        # ---------- کاتالوگ زنجیرهٔ تأمین (mock) ----------
        supply_items = [
            ("SUP-RICE-10K", "برنج ایرانی ۱۰ کیلوگرمی", "خواربار", "بسته", 28_500_000, 40, 24),
            ("SUP-OIL-3L", "روغن سرخ‌کردنی ۳ لیتری", "خواربار", "بطری", 4_200_000, 120, 12),
            ("SUP-SUGAR-5K", "شکر سفید ۵ کیلوگرمی", "خواربار", "کیسه", 1_800_000, 200, 24),
            ("UNREACHABLE-DEMO", "کالای نمایش قطعی تأمین", "خواربار", "عدد", 1_000_000, 10, 48),
        ]
        for ext_id, title, cat, unit, price, qty, lead in supply_items:
            db.add(ExternalCatalogCache(
                provider="mock", external_product_id=ext_id, title=title,
                category_name=cat, unit_label=unit, base_price_rials=price,
                available_qty=qty, lead_time_hours=lead, fetched_at=now_utc(),
                payload={"description": f"{title} — تأمین از انبار مرکزی زنجیرهٔ تأمین"}))

        # ---------- محصول و عرضهٔ فعال (موجودی شخصی) ----------
        product_rice = Product(
            market_id=market.id, category_id=cat_grocery.id,
            title="برنج طارم هاشمی ۵ کیلوگرمی", brand="زارع",
            description="برنج طارم محصول این‌فصل، بسته‌بندی خلأ",
            unit_label="کیلوگرم", images=[], specs={},
            source=ProductSource.local, created_by_id=seller_user.id,
        )
        db.add(product_rice)
        db.flush()

        offer = Offer(
            market_id=market.id, seller_profile_id=profile.id, product_id=product_rice.id,
            status=OfferStatus.active,
            price_rials=8_500_000, compare_at_price_rials=9_200_000,
            min_order_qty=1, max_order_qty=5, supply_source=SupplySource.seller_own,
            prep_hours=4, delivery_methods=[DeliveryMethod.door, DeliveryMethod.lobby],
            delivery_fee_rials=150_000, free_delivery_over_rials=20_000_000,
            storage_conditions="خشک و خنک", expiry_note="حداکثر ۱۲ ماه",
            published_at=now_utc(),
        )
        db.add(offer)
        db.flush()
        db.add(InventoryBalance(offer_id=offer.id, market_id=market.id, on_hand=20, reserved=0))

        # ---------- گره انجام سفارش: فروشگاه برج (نسخهٔ ۱٫۱۳) ----------
        node = FulfillmentNode(
            market_id=market.id, name="فروشگاه برج نگین",
            location_text="لابی، طبقهٔ همکف — کنار نگهبانی",
            open_hours={"start": "08:00", "end": "22:00"},
            max_daily_parcels=40, created_by_id=tower_admin.id,
        )
        db.add(node)
        db.flush()
        db.add(NodeCapability(
            node_id=node.id, service=NodeService.delivery_point, category_id=None,
            allowed=True, fee_payer="buyer", fee_mode="percent",
            fee_percent=3, fee_cap_rials=500_000,
            notes="دریافت بسته از فروشندگان و تحویل به ساکنان — مبلغ ثابت هر مرسوله طبق توافق",
        ))
        db.add(NodeOperator(node_id=node.id, user_id=superadmin.id,
                            granted_by_id=tower_admin.id, created_at=now_utc()))
        agreement = SellerNodeAgreementVersion(
            market_id=market.id, seller_profile_id=profile.id, node_id=node.id,
            version_no=1, status=AgreementStatus.active,
            terms={"services": {"delivery_point": {
                "fee_payer": "buyer", "fee_mode": "fixed",
                "fee_amount_rials": 200_000, "fee_cap_rials": 500_000,
                "responsibilities": "نگهداری بسته تا تحویل، ثبت دریافت و کسری، تحویل با کد",
                "exit_conditions": "توقف همکاری برای سفارش‌های آینده با ثبت دلیل؛ سفارش‌های باز تا تحویل معتبرند",
            }}},
            accepted_at=now_utc(), accepted_by_id=seller_user.id,
            created_by_id=tower_admin.id,
        )
        db.add(agreement)
        db.flush()

        # ---------- محصول وارد‌شده از کاتالوگ (عرضهٔ پیش‌نویس برای دمو) ----------
        product_oil = Product(
            market_id=market.id, category_id=cat_grocery.id,
            title="روغن سرخ‌کردنی ۳ لیتری", brand="بهار",
            unit_label="بطری", images=[], specs={"lead_time_hours": 12},
            source=ProductSource.supply_chain, external_product_id="SUP-OIL-3L",
            created_by_id=seller_user.id,
        )
        db.add(product_oil)
        db.flush()

        db.add(Offer(
            market_id=market.id, seller_profile_id=profile.id, product_id=product_oil.id,
            status=OfferStatus.draft,
            price_rials=4_650_000, min_order_qty=1, max_order_qty=10,
            supply_source=SupplySource.supply_chain, prep_hours=12,
            delivery_methods=[DeliveryMethod.door], delivery_fee_rials=150_000,
        ))

        # ---------- حکمرانی نسخهٔ ۱٫۷: منشور نسخه‌دار + نقش‌های مستقل رسیدگی/مالی/نظارت ----------
        from app.models.governance import PolicyVersion
        for scope, title, content in (
            ("conduct", "منشور رفتار بازار برج نگین (v1.7.0)",
             "۱) توهین، تهدید و افشای اطلاعات شخصی ممنوع است.\n"
             "۲) مراجعه به واحد طرف مقابل برای پیگیری اختلاف، بدون رضایت او ممنوع است.\n"
             "۳) فشار برای اعلام کد تحویل یا تغییر نظر ممنوع است.\n"
             "۴) انتشار اطلاعات پروندهٔ اختلاف در گروه‌های عمومی برج ممنوع است.\n"
             "۵) استفاده از جایگاه مدیریتی برای فشار تجاری ممنوع است.\n"
             "۶) تبلیغات مزاحم و پیام ناخواسته ممنوع است.\n"
             "۷) نظر جعلی، خرید صوری و تخریب رقبا ممنوع است.\n"
             "تأیید فروشنده به معنی تضمین کیفیت تمام کالاهای او نیست."),
            ("financial", "مقررات مالی و بازپرداخت (v1.7.0)",
             "وجه پرداختی تا ثبت تحویل واقعی در حسابِ جدا از درآمد برج نگه‌داری می‌شود؛ "
             "بازپرداخت طبق قواعد لغو و نتیجهٔ رسیدگی اختلاف انجام می‌شود. "
             "درگاه پرداخت فعلی شبیه‌سازی‌شده است و نگهداری واقعی وجه نیازمند ترتیبات بانکی است."),
            ("welfare", "مقررات مرکز رفاه و خرید تجمیعی (v1.7.0)",
             "مشارکت غیرالزام‌آور است؛ تا حد نصاب، وجه در حساب کمپین (جدا از درآمد برج) می‌ماند "
             "و در صورت نرسیدن به حد نصاب طبق شرایط اعلام‌شده برمی‌گردد. "
             "سهم مصوب برج شفاف اعلام و در دفتر مالی جدا ثبت می‌شود."),
        ):
            db.add(PolicyVersion(market_id=market.id, scope=scope, title=title,
                                 version_label="1.7.0", content=content, is_active=True,
                                 created_by_id=superadmin.id))
        db.flush()

        resolver = user("09120000006", "رسیدگی‌کنندهٔ اختلاف برج")
        auditor_user = user("09120000007", "ناظر و مسئول مالی برج")
        for _u, _roles in ((resolver, (MarketRole.buyer, "dispute_resolver", "finance_officer")),
                           (auditor_user, (MarketRole.buyer, "auditor", "welfare_manager"))):
            for _r in _roles:
                db.add(RoleAssignment(market_id=market.id, user_id=_u.id, role=_r,
                                      granted_by_id=superadmin.id, created_at=now_utc()))
        for _u in (resolver, auditor_user):
            db.add(Membership(market_id=market.id, user_id=_u.id, full_name=_u.full_name,
                              status=MembershipStatus.active, requested_at=now_utc()))

        # ---------- نسخهٔ ۱٫۹: واحدهای مسکونی + اعتبار چندبعدی + مسیر ارتقا + نظرسنجی ----------
        unit3 = Unit(market_id=market.id, unit_number="3")
        unit7 = Unit(market_id=market.id, unit_number="7")
        unit12 = Unit(market_id=market.id, unit_number="12")
        db.add_all([unit3, unit7, unit12])
        db.flush()
        for _u, _un in ((buyer1, unit3), (buyer2, unit7), (seller_user, unit12)):
            _m = db.query(Membership).filter(
                Membership.market_id == market.id, Membership.user_id == _u.id).first()
            if _m is not None:
                _m.unit_id = _un.id

        from app.models.progression import PromotionApplication
        from app.services import progression_service, reputation_service, survey_service

        reputation_service.ensure_default_policies(db)      # سیاست پیش‌فرض پنج بُعد اعتبار
        progression_service.ensure_levels(db, market.id)    # پنج سطح فروشندگی

        # سوابق عملکرد نمایشی فروشندهٔ دمو — رویدادهای قابل استناد در بازهٔ ارزیابی
        _base = now_utc()
        for i in range(12):
            reputation_service.record_event(
                db, market.id, seller_user.id, "sales_performance", "on_time_delivery", 100,
                occurred_at=_base - timedelta(days=3 * i + 2),
                note="تحویل ثبت‌شدهٔ موفق (دادهٔ نمایشی)")
        reputation_service.record_event(
            db, market.id, seller_user.id, "sales_performance", "on_time_delivery", 0,
            excluded=True, exclusion_reason="supplier_delay",
            occurred_at=_base - timedelta(days=18),
            note="تأخیر تأمین‌کننده — خارج از مسئولیت فروشنده (دادهٔ نمایشی)")
        for i in range(7):
            reputation_service.record_event(
                db, market.id, seller_user.id, "sales_performance", "satisfaction",
                90 - i * 2, occurred_at=_base - timedelta(days=5 * i + 1),
                note="بازخورد ساختاریافتهٔ خریدار (دادهٔ نمایشی)")
        for i in range(7):
            reputation_service.record_event(
                db, market.id, seller_user.id, "sales_performance", "completeness",
                92 - i * 2, occurred_at=_base - timedelta(days=5 * i + 1))
        reputation_service.compute_snapshot(db, market.id, seller_user.id, "sales_performance")
        reputation_service.compute_snapshot(db, market.id, seller_user.id,
                                            "collective_participation")

        # آموزش‌های تأییدشدهٔ فروشندهٔ دمو + سطح فعلی «تأییدشده» تا مسیر ارتقا نمایش داده شود
        for _course in ("responsible_selling", "delivery_packaging"):
            db.add(TrainingCompletion(market_id=market.id, user_id=seller_user.id,
                                      course_key=_course, status="verified",
                                      verified_by_id=tower_admin.id, verified_at=now_utc()))
        db.flush()
        progression_service.ensure_levels(db, market.id)
        db.add(PromotionApplication(
            market_id=market.id, user_id=seller_user.id,
            current_level="trial", target_level="verified",
            status="approved", criteria_check={"seed": True},
            decided_at=now_utc(), decided_by_id=tower_admin.id,
            decision_note="تأیید اولیهٔ فروشنده در دادهٔ دمو"))
        db.flush()

        # نظرسنجی مشورتی نمونه — ناشناس، با گزینهٔ «نظری ندارم» و سؤال متن
        _survey = survey_service.create_survey(
            db, market.id, tower_admin, kind="consultative",
            title="نظرسنجی مشورتی: بهبود خدمات بازار ساکنان",
            purpose="سنجش نظر ساکنان دربارهٔ خدمات فعلی و نیازهای رفاهی برج",
            description="نتیجهٔ این نظرسنجی الزام‌آور نیست و صرفاً برای برنامه‌ریزی مدیریت برج "
                        "استفاده می‌شود. پاسخ‌ها ناشناس است و ارتباط هویت با پاسخ در معماری "
                        "سامانه تفکیک می‌شود. مشارکت کاملاً داوطلبانه است و عدم مشارکت هیچ "
                        "امتیاز منفی ندارد.",
            confidentiality="anonymous", allow_edit_until_end=True, live_results=False,
            questions=[
                {"qtype": "single_choice",
                 "prompt": "مهم‌ترین نیاز رفاهی برج در ماه آینده چیست؟",
                 "options": [{"key": "cleaning", "label": "خدمات نظافت و بهداشت"},
                             {"key": "variety", "label": "تنوع کالاهای بازار ساکنان"},
                             {"key": "bulk", "label": "خرید تجمیعی ارزان‌تر"},
                             {"key": "events", "label": "برنامه‌های همسایگی"}],
                 "allow_no_opinion": True},
                {"qtype": "text",
                 "prompt": "پیشنهاد شما برای بهبود بازار ساکنان چیست؟ (اختیاری)",
                 "allow_no_opinion": True, "is_required": False},
            ])
        survey_service.open_survey(db, tower_admin, _survey, hours=72)

        # ---------- کیف پول و اعتبار (نسخهٔ ۱٫۱۰) — دادهٔ نمایشی ----------
        from app.models.wallet import WalletTransaction
        from app.services import membership_service, wallet_service

        _w_buyer1 = wallet_service.get_or_create_wallet(db, market.id, buyer1.id)
        _w_buyer1.credit_limit_rials = 2_000_000          # سقف خرید اعتباری دمو
        _w_buyer1.balance_rials = 2_500_000               # موجودی شارژشدهٔ دمو
        _w_seller = wallet_service.get_or_create_wallet(db, market.id, seller_user.id)
        _w_seller.credit_limit_rials = 1_000_000
        _w_seller.balance_rials = 1_200_000
        _w_buyer2 = wallet_service.get_or_create_wallet(db, market.id, buyer2.id)
        _w_buyer2.balance_rials = 800_000
        db.flush()
        for _w, _name in ((_w_buyer1, buyer1), (_w_seller, seller_user)):
            db.add(WalletTransaction(
                market_id=market.id, wallet_id=_w.id, kind="topup", direction="in",
                amount_rials=_w.balance_rials, balance_after=_w.balance_rials,
                credit_used_after=0, note="شارژ اولیهٔ کیف پول (دادهٔ نمایشی)"))

        # ---------- شارژ ماهانه و مالی برج (نسخهٔ ۱٫۱۱) — دادهٔ نمایشی ----------
        from app.core.jalali import period_label as _jl, previous_period as _prev
        from app.models.charges import (ChargeAssessment, ChargeSchedule, ChargeTariff,
                                        FinanceAccount, FinanceEntry)
        from app.services import charge_service, finance_service

        # متراژ واحدهای دمو + عضویت‌ها به واحد
        unit3.area_m2, unit7.area_m2, unit12.area_m2 = 78, 105, 145
        for _uid, _u in ((buyer1.id, unit3), (seller_user.id, unit7), (buyer2.id, unit12)):
            _m = db.query(Membership).filter(
                Membership.market_id == market.id, Membership.user_id == _uid).first()
            if _m is not None:
                _m.unit_id = _u.id

        # تعرفه به تفکیک باند متراژ
        for _t in (
            ChargeTariff(market_id=market.id, title="واحد کوچک تا ۹۰ متر", mode="fixed",
                         min_area_m2=0, max_area_m2=90, amount_rials=900_000,
                         created_by_id=tower_admin.id),
            ChargeTariff(market_id=market.id, title="واحد متوسط ۹۱ تا ۱۲۰ متر", mode="fixed",
                         min_area_m2=91, max_area_m2=120, amount_rials=1_400_000,
                         created_by_id=tower_admin.id),
            ChargeTariff(market_id=market.id, title="واحد بزرگ بالای ۱۲۰ متر", mode="per_m2",
                         min_area_m2=121, max_area_m2=None, amount_rials=12_000,
                         created_by_id=tower_admin.id),
        ):
            db.add(_t)

        # زمان‌بندی تولید خودکار: روز اول هر ماه، مهلت ۱۰ روز
        _sched = ChargeSchedule(market_id=market.id, day_of_month=1, due_days=10,
                                enabled=True, updated_by_id=tower_admin.id)
        db.add(_sched)
        db.flush()

        # قبض دو دورهٔ اخیر + پرداخت‌های نمایشی
        _cur = _jl()
        _pre = _prev(_cur)
        charge_service.generate_period(db, market.id, _pre, due_days=10, source="auto")
        charge_service.generate_period(db, market.id, _cur, due_days=10, source="auto")
        db.flush()
        _unpaid_prev = db.query(ChargeAssessment).filter(
            ChargeAssessment.market_id == market.id,
            ChargeAssessment.period_label == _pre).all()
        for _a in _unpaid_prev:
            if _a.unit_id == unit3.id:  # واحد خریدار دمو: دورهٔ قبل پرداخت‌شده از کیف پول
                _w = wallet_service.get_or_create_wallet(db, market.id, buyer1.id)
                if _w.balance_rials >= _a.amount_rials:
                    charge_service.pay_charge(db, _a, buyer1, method="wallet")
        for _a in db.query(ChargeAssessment).filter(
                ChargeAssessment.market_id == market.id,
                ChargeAssessment.period_label == _cur).all():
            if _a.unit_id == unit12.id:  # واحد ساکن دوم: دورهٔ جاری نقدی ثبت حسابدار
                charge_service.register_cash_payment(db, tower_admin, _a,
                                                     amount_rials=_a.amount_rials,
                                                     note="پرداخت حضوری کارتخوان — دادهٔ نمایشی")

        # سرفصل‌های هزینه‌ای و درآمدی + اسناد نمایشی
        _accs = {
            "maint": finance_service.create_account(db, market.id, tower_admin, kind="expense",
                                                    name="نگهداری و تعمیرات"),
            "elevator": finance_service.create_account(db, market.id, tower_admin, kind="expense",
                                                       name="آسانسور و خدمات فنی"),
            "clean": finance_service.create_account(db, market.id, tower_admin, kind="expense",
                                                    name="نظافت و خدمات شهری"),
            "utility": finance_service.create_account(db, market.id, tower_admin, kind="expense",
                                                      name="آب و برق و گاز مشاع"),
            "guard": finance_service.create_account(db, market.id, tower_admin, kind="expense",
                                                    name="حقوق سرایدار و نگهبانی"),
            "charge": finance_service.create_account(db, market.id, tower_admin, kind="income",
                                                     name="شارژ ماهانه"),
            "rent": finance_service.create_account(db, market.id, tower_admin, kind="income",
                                                   name="اجارهٔ فضای مشترک"),
            "deposit": finance_service.create_account(db, market.id, tower_admin, kind="income",
                                                      name="سود سپردهٔ بانکی"),
        }
        from datetime import date as _date, timedelta as _td
        _today = _date.today()
        for _acc, _amt, _ttl in (
                (_accs["guard"], 9_500_000, "حقوق مردانهٔ سرایدار"), 
                (_accs["elevator"], 2_400_000, "قرارداد سرویس ماهانهٔ آسانسور"),
                (_accs["clean"], 1_800_000, "قرارداد نظافت راه‌پله‌ها"),
                (_accs["utility"], 2_100_000, "قبض برق مشاع ساختمان")):
            finance_service.create_entry(db, market.id, tower_admin, account_id=_acc.id,
                                         amount_rials=_amt, title=_ttl,
                                         occurred_at=_today - _td(days=3), method="bank",
                                         receipt_no=f"TR-{_amt // 1000}")
        finance_service.create_entry(db, market.id, tower_admin, account_id=_accs["rent"].id,
                                     amount_rials=5_000_000, title="اجارهٔ سالن اجتماعات — مراسم",
                                     occurred_at=_today - _td(days=6), method="cash",
                                     receipt_no="RC-1001")

        # ---------- اسم مستعار + حسابدار دمو (نسخهٔ ۱٫۱۲) ----------
        for _uid, _alias in ((buyer1.id, "همسایهٔ واحد ۳"), (seller_user.id, "فروشندهٔ کوچک برج"),
                             (buyer2.id, "خانوادهٔ واحد ۱۲")):
            membership_service.set_alias(db, market.id, user_id=_uid, alias=_alias,
                                         actor=tower_admin)
        db.add(RoleAssignment(market_id=market.id, user_id=buyer2.id,
                              role="finance_officer", is_active=True, granted_by_id=tower_admin.id))

        db.commit()
        print("دادهٔ دمو ساخته شد ✓  (کد عضویت برج: NGIN100)")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
