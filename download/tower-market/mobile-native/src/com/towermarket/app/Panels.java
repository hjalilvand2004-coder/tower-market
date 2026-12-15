package com.towermarket.app;

import android.app.Activity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

/** پنل‌های نقش‌محور: فروشنده، نمایندهٔ تحویل، مدیر برج، ابرمدیر */
public final class Panels {
    private Panels() {}

    private static String mk() {
        return Store.marketId() == null ? "1" : Store.marketId();
    }

    private static LinearLayout.LayoutParams gap(Activity a, int dp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = Theme.dip(a, dp);
        return lp;
    }

    /** نمایش پنل در یک شیت پرعرض */
    public static void open(HomeActivity home, String title, View content) {
        Ui.sheet(home, title, content);
    }

    // ── فروشنده: سفارش‌ها + گذار وضعیت ────────────────────────────────────
    public static void sellerOrders(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "در حال دریافت…", false, null));
        open(home, "سفارش‌های فروشگاه من", box);
        Api.get("/api/v1/seller/orders", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true,
                        () -> sellerOrders(home)));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "سفارشی برای فروشگاه شما نیست", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject o = items.optJSONObject(i);
                if (o == null) continue;
                String status = o.optString("status", "pending");
                long soid = o.optLong("id");
                LinearLayout card = Ui.listRow(a,
                        "سفارش #" + Theme.fa(o.optLong("order_id", soid)) + " — "
                                + Theme.money(o.optLong("total_rials")),
                        Ui.statusLabel(status) + " · " + Sheets.shortDate(o.optString("created_at")),
                        Ui.statusLabel(status), Ui.statusColor(status), null);

                LinearLayout acts = Theme.row(a);
                String[] labels = {"پذیرش", "رد", "آماده‌سازی", "آماده", "تحویل"};
                String[] paths = {"accept", "reject", "preparing", "ready", "deliver"};
                for (int j = 0; j < paths.length; j++) {
                    Button b = Theme.ghost(a, labels[j],
                            j == 1 ? Theme.RED : (j == 4 ? Theme.GREEN : Theme.CYAN));
                    LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(0,
                            ViewGroup.LayoutParams.WRAP_CONTENT, 1);
                    bl.rightMargin = Theme.dip(a, 4);
                    acts.addView(b, bl);
                    final String path = paths[j];
                    b.setOnClickListener(v -> {
                        JSONObject body = new JSONObject();
                        Api.post("/api/v1/seller/orders/" + soid + "/" + path, body, (r, e) ->
                                Api.ui(() -> {
                                    Theme.toast(a, e == null ? "انجام شد ✓"
                                            : "خطا: " + LoginActivity.msgOf(e));
                                    if (e == null) {
                                        home.reload();
                                        sellerOrders(home);
                                    }
                                }));
                    });
                }
                card.addView(acts, gap(a, 8));
                box.addView(card, gap(a, 8));
            }
        }));
    }

    // ── نمایندهٔ تحویل ────────────────────────────────────────────────────
    public static void agentDeliveries(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "در حال دریافت…", false, null));
        open(home, "تحویل‌های من", box);
        Api.get("/api/v1/agent/deliveries", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true,
                        () -> agentDeliveries(home)));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "مأموریتی ندارید", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject d = items.optJSONObject(i);
                if (d == null) continue;
                String status = d.optString("status", "pending");
                long soid = d.optLong("seller_order_id", d.optLong("id"));
                LinearLayout card = Ui.listRow(a,
                        "بستهٔ #" + Theme.fa(soid) + " — " + d.optString("recipient_name", "همسایه"),
                        "واحد: " + d.optString("unit_number", "—") + " · " + Ui.statusLabel(status),
                        Ui.statusLabel(status), Ui.statusColor(status), null);
                LinearLayout acts = Theme.row(a);
                Button pick = Theme.ghost(a, "برداشت", Theme.CYAN);
                Button deliver = Theme.ghost(a, "تحویل", Theme.GREEN);
                Button fail = Theme.ghost(a, "ناموفق", Theme.RED);
                acts.addView(pick, w(a));
                acts.addView(deliver, w(a));
                acts.addView(fail, w(a));
                card.addView(acts, gap(a, 8));
                pick.setOnClickListener(v -> act(a, "/api/v1/agent/deliveries/" + soid + "/pick", home));
                deliver.setOnClickListener(v -> act(a, "/api/v1/agent/deliveries/" + soid + "/deliver", home));
                fail.setOnClickListener(v -> act(a, "/api/v1/agent/deliveries/" + soid + "/fail", home));
                box.addView(card, gap(a, 8));
            }
        }));
    }

    private static void act(Activity a, String path, HomeActivity home) {
        Api.post(path, new JSONObject(), (r, e) -> Api.ui(() -> {
            Theme.toast(a, e == null ? "انجام شد ✓" : "خطا: " + LoginActivity.msgOf(e));
            if (e == null) {
                home.reload();
                agentDeliveries(home);
            }
        }));
    }

    private static LinearLayout.LayoutParams w(Activity a) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        lp.rightMargin = Theme.dip(a, 4);
        return lp;
    }

    // ── فروشنده: محصولات و آفرها ──────────────────────────────────────────
    public static void sellerPanel(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "در حال دریافت پنل فروش…", false, null));
        open(home, "پنل فروشندهٔ ساکن", box);
        Api.get("/api/v1/markets/" + mk() + "/seller/profile", (prof, e0) -> Api.ui(() -> {
            box.removeAllViews();
            if (e0 != null || prof == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(e0), true,
                        () -> sellerPanel(home)));
                return;
            }
            JSONObject p = prof.optJSONObject("profile");
            if (p != null) {
                box.addView(Ui.listRow(a, p.optString("display_name", "فروشگاه من"),
                        p.optString("description", "") + " · وضعیت: "
                                + Ui.statusLabel(p.optString("status")),
                        Ui.statusLabel(p.optString("status")),
                        Ui.statusColor(p.optString("status")), null), gap(a, 0));
            }
            Button newOffer = Theme.primary(a, "+ ثبت آفر جدید");
            box.addView(newOffer, gap(a, 10));
            newOffer.setOnClickListener(v -> offerForm(home, null));

            LinearLayout offers = Theme.col(a);
            box.addView(offers, gap(a, 10));
            offers.addView(Ui.sectionHeader(a, "آفرهای من", null, null));
            LinearLayout loading = Ui.state(a, "…", false, null);
            offers.addView(loading);
            Api.get("/api/v1/markets/" + mk() + "/seller/offers", (res, err) -> Api.ui(() -> {
                offers.removeView(loading);
                if (err != null || res == null) return;
                JSONArray items = res.optJSONArray("items");
                if (items == null || items.length() == 0) {
                    offers.addView(Theme.muted(a, "هنوز آفری ثبت نکرده‌اید"), gap(a, 6));
                    return;
                }
                for (int i = 0; i < items.length(); i++) {
                    JSONObject o = items.optJSONObject(i);
                    if (o == null) continue;
                    long oid = o.optLong("id");
                    String status = o.optString("status");
                    LinearLayout row = Ui.listRow(a, o.optString("title", "آفر"),
                            Ui.statusLabel(status) + " · " + Theme.money(o.optLong("price_rials")),
                            Ui.statusLabel(status), Ui.statusColor(status), null);
                    LinearLayout acts = Theme.row(a);
                    Button edit = Theme.ghost(a, "ویرایش قیمت/موجودی", Theme.CYAN);
                    Button submit = Theme.ghost(a, "ارسال برای تأیید", Theme.GREEN);
                    acts.addView(edit, w(a));
                    acts.addView(submit, w(a));
                    row.addView(acts, gap(a, 8));
                    edit.setOnClickListener(v -> offerForm(home, o));
                    submit.setOnClickListener(v -> {
                        JSONObject body = new JSONObject();
                        Api.post("/api/v1/markets/" + mk() + "/seller/offers/" + oid + "/submit",
                                body, (r, e) -> Api.ui(() -> {
                                    Theme.toast(a, e == null ? "ارسال شد ✓"
                                            : "خطا: " + LoginActivity.msgOf(e));
                                    if (e == null) sellerPanel(home);
                                }));
                    });
                    offers.addView(row, gap(a, 6));
                }
            }));
        }));
    }

    /** فرم آفر جدید/ویرایش */
    private static void offerForm(HomeActivity home, JSONObject existing) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        EditText title = Theme.input(a, "عنوان کالا");
        EditText price = Theme.input(a, "قیمت (تومان)");
        price.setInputType(android.text.InputType.TYPE_CLASS_NUMBER);
        EditText qty = Theme.input(a, "موجودی");
        qty.setInputType(android.text.InputType.TYPE_CLASS_NUMBER);
        if (existing != null) {
            title.setText(existing.optString("title"));
            price.setText(String.valueOf(existing.optLong("price_rials") / 10));
            qty.setText(String.valueOf(existing.optLong("available_qty")));
        }
        box.addView(title, gap(a, 0));
        box.addView(price, gap(a, 8));
        box.addView(qty, gap(a, 8));
        Button save = Theme.primary(a, existing == null ? "ثبت آفر" : "ذخیرهٔ تغییرات");
        box.addView(save, gap(a, 12));
        save.setOnClickListener(v -> {
            String t = title.getText().toString().trim();
            String p = price.getText().toString().trim();
            String q = qty.getText().toString().trim();
            if (t.isEmpty() || p.isEmpty()) {
                Theme.toast(a, "عنوان و قیمت الزامی است");
                return;
            }
            try {
                JSONObject body = new JSONObject();
                long toman = Long.parseLong(p);
                body.put("title", t);
                body.put("price_rials", toman * 10);
                if (!q.isEmpty()) body.put("available_qty", Long.parseLong(q));
                String path = existing == null
                        ? "/api/v1/markets/" + mk() + "/seller/offers"
                        : "/api/v1/markets/" + mk() + "/seller/offers/" + existing.optLong("id");
                Api.req(existing == null ? "POST" : "PATCH", path, body, (r, e) -> Api.ui(() -> {
                    Theme.toast(a, e == null ? "ذخیره شد ✓" : "خطا: " + LoginActivity.msgOf(e));
                    if (e == null) sellerPanel(home);
                }));
            } catch (Exception ex) {
                Theme.toast(a, "ورودی نامعتبر");
            }
        });
        Ui.sheet(home, existing == null ? "آفر جدید" : "ویرایش آفر", box);
    }

    // ── مدیر برج ──────────────────────────────────────────────────────────
    public static void adminPanel(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        LinearLayout loading = Ui.state(a, "در حال دریافت داشبورد مدیریتی…", false, null);
        box.addView(loading);
        open(home, "پنل مدیریت برج", box);
        Api.get("/api/v1/markets/" + mk() + "/admin/dashboard", (res, err) -> Api.ui(() -> {
            box.removeView(loading);
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true,
                        () -> adminPanel(home)));
                return;
            }
            LinearLayout g = Theme.row(a);
            g.addView(Ui.statCard(a, "همسایه‌ها", Theme.fa(res.optJSONObject("memberships") == null
                    ? res.optInt("memberships") : res.optJSONObject("memberships").optInt("total",
                    res.optJSONObject("memberships").optInt("active"))), Theme.CYAN), PageMarket.pair(a, true));
            g.addView(Ui.statCard(a, "فروشندگان", Theme.fa(res.optInt("sellers")), Theme.PINK_SOFT),
                    PageMarket.pair(a, false));
            box.addView(g, gap(a, 0));
            LinearLayout g2 = Theme.row(a);
            g2.addView(Ui.statCard(a, "تأییدهای معلق", Theme.fa(res.optInt("approvals_pending")),
                    Theme.AMBER), PageMarket.pair(a, true));
            g2.addView(Ui.statCard(a, "اختلافات باز", Theme.fa(res.optInt("disputes_open")),
                    Theme.RED), PageMarket.pair(a, false));
            box.addView(g2, gap(a, 8));
            JSONObject rev = res.optJSONObject("revenue");
            box.addView(Ui.listRow(a, "درآمد برج", "تسویه‌ها: " +
                            Theme.fa(res.optInt("settlements")), rev == null
                            ? Theme.money(res.optLong("revenue_rials"))
                            : Theme.money(rev.optLong("total_rials", rev.optLong("rials"))),
                    Theme.GREEN, null), gap(a, 8));

            // اکشن‌های مدیریتی
            box.addView(Ui.sectionHeader(a, "ابزارهای مدیریت", null, null), gap(a, 12));
            box.addView(menuBtn(a, "درخواست‌های عضویت و تأیید همسایه‌ها", () -> adminMemberships(home)));
            box.addView(menuBtn(a, "تأییدهای معلق (آفرها و فروشندگان)", () -> adminApprovals(home)));
            box.addView(menuBtn(a, "سفارش‌های برج", () -> adminOrders(home)));
            box.addView(menuBtn(a, "گزارش فروش", () -> adminSales(home)));
            box.addView(menuBtn(a, "مدیریت شارژها (تعرفه/صدور/پرداخت نقدی)", () -> Panels.adminCharges(home)));
            box.addView(menuBtn(a, "کیف پول همسایه‌ها (تنظیم اعتبار)", () -> adminWallets(home)));
            box.addView(menuBtn(a, "ساخت نظرسنجی جدید", () -> adminNewSurvey(home)));
        }));
    }

    private static Button menuBtn(Activity a, String label, Runnable open) {
        Button b = Theme.ghost(a, label, Theme.CYAN);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = Theme.dip(a, 6);
        b.setLayoutParams(lp);
        b.setOnClickListener(v -> open.run());
        return b;
    }

    private static void adminMemberships(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "…", false, null));
        open(home, "درخواست‌های عضویت", box);
        Api.get("/api/v1/markets/" + mk() + "/admin/membership-requests", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true, null));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "درخواستی نیست", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject m = items.optJSONObject(i);
                if (m == null) continue;
                long mid = m.optLong("id");
                LinearLayout row = Ui.listRow(a, m.optString("full_name", "همسایه"),
                        "واحد: " + m.optString("unit_number", "—") + " · "
                                + Ui.statusLabel(m.optString("status")),
                        Ui.statusLabel(m.optString("status")),
                        Ui.statusColor(m.optString("status")), null);
                LinearLayout acts = Theme.row(a);
                Button ok = Theme.ghost(a, "تأیید", Theme.GREEN);
                Button no = Theme.ghost(a, "رد", Theme.RED);
                acts.addView(ok, w(a));
                acts.addView(no, w(a));
                row.addView(acts, gap(a, 8));
                ok.setOnClickListener(v -> adminAct(a, "/memberships/" + mid + "/approve", home));
                no.setOnClickListener(v -> adminAct(a, "/memberships/" + mid + "/reject", home));
                box.addView(row, gap(a, 6));
            }
        }));
    }

    private static void adminAct(Activity a, String suffix, HomeActivity home) {
        Api.post("/api/v1/markets/" + mk() + "/admin" + suffix, new JSONObject(), (r, e) ->
                Api.ui(() -> {
                    Theme.toast(a, e == null ? "انجام شد ✓" : "خطا: " + LoginActivity.msgOf(e));
                    if (e == null) {
                        home.reload();
                        adminMemberships(home);
                    }
                }));
    }

    private static void adminApprovals(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "…", false, null));
        open(home, "تأییدهای معلق", box);
        Api.get("/api/v1/markets/" + mk() + "/admin/approvals", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true, null));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "موردی برای تأیید نیست ✓", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject ap = items.optJSONObject(i);
                if (ap == null) continue;
                long aid = ap.optLong("id");
                LinearLayout row = Ui.listRow(a, ap.optString("title",
                                ap.optString("kind_label", ap.optString("kind", "مورد"))),
                        ap.optString("summary", ap.optString("note", "")),
                        Ui.statusLabel(ap.optString("status")),
                        Ui.statusColor(ap.optString("status")), null);
                LinearLayout acts = Theme.row(a);
                Button ok = Theme.ghost(a, "تأیید", Theme.GREEN);
                Button no = Theme.ghost(a, "رد", Theme.RED);
                acts.addView(ok, w(a));
                acts.addView(no, w(a));
                row.addView(acts, gap(a, 8));
                ok.setOnClickListener(v -> approvalAct(a, aid, "approve", home));
                no.setOnClickListener(v -> approvalAct(a, aid, "reject", home));
                box.addView(row, gap(a, 6));
            }
        }));
    }

    private static void approvalAct(Activity a, long id, String action, HomeActivity home) {
        Api.post("/api/v1/markets/" + mk() + "/admin/approvals/" + id + "/" + action,
                new JSONObject(), (r, e) -> Api.ui(() -> {
                    Theme.toast(a, e == null ? "انجام شد ✓" : "خطا: " + LoginActivity.msgOf(e));
                    if (e == null) adminApprovals(home);
                }));
    }

    private static void adminOrders(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "…", false, null));
        open(home, "سفارش‌های برج", box);
        Api.get("/api/v1/markets/" + mk() + "/admin/orders", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true, null));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "سفارشی نیست", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject o = items.optJSONObject(i);
                if (o == null) continue;
                box.addView(Ui.listRow(a, "سفارش #" + Theme.fa(o.optLong("id")) + " — "
                                + Theme.money(o.optLong("total_rials")),
                        o.optString("buyer_name", "") + " · " + Ui.statusLabel(o.optString("status")),
                        Ui.statusLabel(o.optString("status")),
                        Ui.statusColor(o.optString("status")), null), gap(a, 6));
            }
        }));
    }

    private static void adminSales(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "…", false, null));
        open(home, "گزارش فروش", box);
        Api.get("/api/v1/markets/" + mk() + "/admin/reports/sales", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true, null));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "داده‌ای نیست", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject r = items.optJSONObject(i);
                if (r == null) continue;
                box.addView(Ui.listRow(a, r.optString("period_label", r.optString("period", "دوره")),
                        r.optString("note", ""),
                        Theme.money(r.optLong("total_rials")), Theme.GREEN, null), gap(a, 6));
            }
        }));
    }

    public static void adminCharges(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "…", false, null));
        open(home, "مدیریت شارژها", box);
        Api.get("/api/v1/markets/" + mk() + "/admin/charges", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true, null));
                return;
            }
            box.addView(Theme.muted(a, "دورهٔ جاری: " + res.optString("current_period_fa",
                    res.optString("current_period", ""))), gap(a, 0));
            Button gen = Theme.primary(a, "صدور شارژهای دورهٔ جدید");
            box.addView(gen, gap(a, 10));
            gen.setOnClickListener(v -> Ui.confirm(a, "شارژهای دورهٔ جدید صادر شود؟", () -> {
                Api.post("/api/v1/markets/" + mk() + "/admin/charges/generate",
                        new JSONObject(), (r, e) -> Api.ui(() -> {
                            Theme.toast(a, e == null ? "صادر شد ✓" : "خطا: " + LoginActivity.msgOf(e));
                            if (e == null) adminCharges(home);
                        }));
            }));
            JSONArray items = res.optJSONArray("items");
            if (items != null) {
                box.addView(Ui.sectionHeader(a, "صورتحساب‌های صادر‌شده", null, null), gap(a, 12));
                for (int i = 0; i < Math.min(items.length(), 20); i++) {
                    JSONObject it = items.optJSONObject(i);
                    if (it == null) continue;
                    long aid = it.optLong("id");
                    String status = it.optString("status");
                    LinearLayout row = Ui.listRow(a,
                            "واحد " + Theme.fa(it.optLong("unit_number")) + " — "
                                    + Theme.money(it.optLong("amount_rials")),
                            Ui.statusLabel(status) + " · " + it.optString("period_label", ""),
                            Ui.statusLabel(status), Ui.statusColor(status), null);
                    if ("unpaid".equals(status)) {
                        LinearLayout acts = Theme.row(a);
                        Button cash = Theme.ghost(a, "ثبت پرداخت نقدی", Theme.GREEN);
                        Button voidB = Theme.ghost(a, "ابطال", Theme.RED);
                        acts.addView(cash, w(a));
                        acts.addView(voidB, w(a));
                        row.addView(acts, gap(a, 8));
                        cash.setOnClickListener(v -> adminChargeAct(a, aid, "/cash-payment", home));
                        voidB.setOnClickListener(v -> adminChargeAct(a, aid, "/void", home));
                    }
                    box.addView(row, gap(a, 6));
                }
            }
        }));
    }

    private static void adminChargeAct(Activity a, long id, String action, HomeActivity home) {
        if (action.equals("/cash-payment")) {
            Ui.prompt(a, "ثبت پرداخت نقدی", "مبلغ پرداخت‌شده (تومان)", "", true, val -> {
                try {
                    JSONObject body = new JSONObject();
                    body.put("amount_rials", Long.parseLong(val) * 10);
                    Api.post("/api/v1/markets/" + mk() + "/admin/charges/" + id + action, body,
                            (r, e) -> Api.ui(() -> {
                                Theme.toast(a, e == null ? "ثبت شد ✓" : "خطا: " + LoginActivity.msgOf(e));
                                if (e == null) adminCharges(home);
                            }));
                } catch (Exception ex) {
                    Theme.toast(a, "مبلغ نامعتبر");
                }
            });
        } else {
            Api.post("/api/v1/markets/" + mk() + "/admin/charges/" + id + action,
                    new JSONObject(), (r, e) -> Api.ui(() -> {
                        Theme.toast(a, e == null ? "انجام شد ✓" : "خطا: " + LoginActivity.msgOf(e));
                        if (e == null) adminCharges(home);
                    }));
        }
    }

    private static void adminWallets(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Theme.muted(a, "شناسهٔ کاربر (از پنل ابرمدیر) و مبلغ را وارد کنید:"));
        Button adjust = Theme.primary(a, "افزایش/کاهش اعتبار کاربر");
        box.addView(adjust, gap(a, 10));
        adjust.setOnClickListener(v -> Ui.prompt(a, "شناسهٔ کاربر", "user_id عددی", "", true, uid -> {
            if (uid.isEmpty()) return;
            Ui.prompt(a, "مبلغ تغییر (تومان — منفی = کاهش)", "مثلاً 500000", "", true, val -> {
                try {
                    JSONObject body = new JSONObject();
                    body.put("amount_rials", Long.parseLong(val) * 10);
                    Api.post("/api/v1/markets/" + mk() + "/admin/wallet/" + uid + "/adjust",
                            body, (r, e) -> Api.ui(() -> Theme.toast(a,
                                    e == null ? "انجام شد ✓" : "خطا: " + LoginActivity.msgOf(e))));
                } catch (Exception ex) {
                    Theme.toast(a, "مبلغ نامعتبر");
                }
            });
        }));
        Ui.sheet(home, "کیف پول همسایه‌ها", box);
    }

    private static void adminNewSurvey(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        EditText title = Theme.input(a, "عنوان نظرسنجی");
        EditText purpose = Theme.input(a, "هدف/توضیح");
        box.addView(title, gap(a, 0));
        box.addView(purpose, gap(a, 8));
        Button create = Theme.primary(a, "ایجاد نظرسنجی");
        box.addView(create, gap(a, 12));
        create.setOnClickListener(v -> {
            String t = title.getText().toString().trim();
            if (t.isEmpty()) {
                Theme.toast(a, "عنوان الزامی است");
                return;
            }
            try {
                JSONObject body = new JSONObject();
                body.put("title", t);
                body.put("purpose", purpose.getText().toString().trim());
                body.put("kind", "consultative");
                Api.post("/api/v1/markets/" + mk() + "/surveys", body, (r, e) -> Api.ui(() -> {
                    Theme.toast(a, e == null ? "ایجاد شد ✓" : "خطا: " + LoginActivity.msgOf(e));
                    if (e == null) home.reload();
                }));
            } catch (Exception ignored) {}
        });
        Ui.sheet(home, "نظرسنجی جدید", box);
    }

    // ── ایستگاه‌های توزیع (نودها) ─────────────────────────────────────────
    public static void nodesMine(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "در حال دریافت ایستگاه‌ها…", false, null));
        open(home, "ایستگاه‌های توزیع من", box);
        Api.get("/api/v1/nodes/mine", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err)
                        + (err == null ? "" : "") , true, () -> nodesMine(home)));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "ایستگاهی به شما واگذار نشده است", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject n = items.optJSONObject(i);
                if (n == null) continue;
                final long nid = n.optLong("id");
                LinearLayout row = Ui.listRow(a, n.optString("title", "ایستگاه"),
                        n.optString("kind_label", n.optString("kind", "")) + " · "
                                + Ui.statusLabel(n.optString("status")),
                        Ui.statusLabel(n.optString("status")), Ui.statusColor(n.optString("status")),
                        null);
                LinearLayout acts = Theme.row(a);
                Button queues = Theme.ghost(a, "صف‌ها", Theme.CYAN);
                Button stock = Theme.ghost(a, "موجودی", Theme.PINK_SOFT);
                acts.addView(queues, w(a));
                acts.addView(stock, w(a));
                row.addView(acts, gap(a, 8));
                queues.setOnClickListener(v -> nodeQueues(home, nid));
                stock.setOnClickListener(v -> nodeStock(home, nid));
                box.addView(row, gap(a, 6));
            }
        }));
    }

    private static void nodeQueues(HomeActivity home, long nid) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "…", false, null));
        open(home, "صف‌های ایستگاه", box);
        Api.get("/api/v1/nodes/" + nid + "/queues", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true, null));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "صفی وجود ندارد", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject g = items.optJSONObject(i);
                if (g == null) continue;
                final long gid = g.optLong("group_id", g.optLong("id"));
                LinearLayout row = Ui.listRow(a, g.optString("label", "گروه تحویل"),
                        g.optString("note", "") + " · " + Ui.statusLabel(g.optString("status")),
                        Ui.statusLabel(g.optString("status")), Ui.statusColor(g.optString("status")), null);
                LinearLayout acts = Theme.row(a);
                Button ready = Theme.ghost(a, "آماده", Theme.CYAN);
                Button deliver = Theme.ghost(a, "تحویل", Theme.GREEN);
                acts.addView(ready, w(a));
                acts.addView(deliver, w(a));
                row.addView(acts, gap(a, 8));
                ready.setOnClickListener(v -> nodeAct(a, nid, "/groups/" + gid + "/ready", home));
                deliver.setOnClickListener(v -> nodeAct(a, nid, "/groups/" + gid + "/deliver", home));
                box.addView(row, gap(a, 6));
            }
        }));
    }

    private static void nodeStock(HomeActivity home, long nid) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "…", false, null));
        open(home, "موجودی ایستگاه", box);
        Api.get("/api/v1/nodes/" + nid + "/stock", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true, null));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "موجودی‌ای نیست", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject s = items.optJSONObject(i);
                if (s == null) continue;
                box.addView(Ui.listRow(a, s.optString("offer_title", s.optString("title", "کالا")),
                        s.optString("note", ""),
                        Theme.fa(s.optLong("qty")) + " عدد", Theme.CYAN, null), gap(a, 6));
            }
        }));
    }

    private static void nodeAct(Activity a, long nid, String suffix, HomeActivity home) {
        Api.post("/api/v1/nodes/" + nid + suffix, new JSONObject(), (r, e) -> Api.ui(() -> {
            Theme.toast(a, e == null ? "انجام شد ✓" : "خطا: " + LoginActivity.msgOf(e));
            if (e == null) nodesMine(home);
        }));
    }

    // ── ابرمدیر ───────────────────────────────────────────────────────────
    public static void superPanel(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "در حال دریافت…", false, null));
        open(home, "پنل ابرمدیر سامانه", box);
        Api.get("/api/v1/admin/users", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true,
                        () -> superPanel(home)));
                return;
            }
            box.addView(Theme.text(a, "کاربران سامانه (" + Theme.fa(res.optInt("total")) + ")",
                    14, Theme.WHITE, true));
            JSONArray items = res.optJSONArray("items");
            if (items != null) {
                for (int i = 0; i < Math.min(items.length(), 15); i++) {
                    JSONObject u = items.optJSONObject(i);
                    if (u == null) continue;
                    final long uid = u.optLong("id");
                    String status = u.optString("status", "active");
                    box.addView(Ui.listRow(a, u.optString("full_name", "کاربر"),
                            u.optString("phone_masked", u.optString("phone", "")) + " · "
                                    + Ui.statusLabel(status),
                            Ui.statusLabel(status), Ui.statusColor(status), () ->
                            Ui.confirm(a, "وضعیت کاربر تغییر کند؟", () -> {
                                JSONObject body = new JSONObject();
                                try {
                                    body.put("status", "active".equals(status) ? "blocked" : "active");
                                } catch (Exception ignored) {}
                                Api.post("/api/v1/admin/users/" + uid + "/status", body, (r, e) ->
                                        Api.ui(() -> {
                                            Theme.toast(a, e == null ? "انجام شد ✓"
                                                    : "خطا: " + LoginActivity.msgOf(e));
                                            if (e == null) superPanel(home);
                                        }));
                            })), gap(a, 6));
                }
            }
            Api.get("/api/v1/admin/markets", (m2, e2) -> Api.ui(() -> {
                if (e2 != null || m2 == null) return;
                JSONArray ms = m2.optJSONArray("items");
                if (ms == null || ms.length() == 0) return;
                box.addView(Ui.sectionHeader(a, "برج‌های سامانه", null, null), gap(a, 12));
                for (int i = 0; i < ms.length(); i++) {
                    JSONObject m = ms.optJSONObject(i);
                    if (m == null) continue;
                    box.addView(Ui.listRow(a, m.optString("name", "برج"),
                            "کد: " + m.optString("code", "—") + " · " + Ui.statusLabel(m.optString("status")),
                            "", 0, null), gap(a, 6));
                }
            }));
        }));
    }
}
