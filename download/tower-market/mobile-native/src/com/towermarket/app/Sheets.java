package com.towermarket.app;

import android.app.Activity;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

/** شیت‌های پایین — جزئیات و عملیات ثانویهٔ همهٔ بخش‌ها */
public final class Sheets {
    private Sheets() {}

    private static LinearLayout.LayoutParams gap(Activity a, int dp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = Theme.dip(a, dp);
        return lp;
    }

    private static LinearLayout.LayoutParams rowGap(Activity a, int dp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = Theme.dip(a, dp);
        return lp;
    }

    // ── جزئیات آفر: مقایسهٔ قیمت + نظرات + افزودن به سبد ────────────────────
    public static void offerDetail(HomeActivity home, JSONObject o) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        long id = o.optLong("id");
        String title = o.optString("title", "کالا");
        long price = o.optLong("price_rials");
        long was = o.optLong("compare_at_price_rials");
        long min = Math.max(1, o.optLong("min_order_qty", 1));
        long max = Math.max(min, o.optLong("max_order_qty", min));

        box.addView(Ui.offerImage(a, firstImage(o), title, 120), gap(a, 0));

        LinearLayout pr = Theme.row(a);
        pr.addView(Theme.text(a, Theme.money(price), 20, Theme.PINK_SOFT, true),
                new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        if (was > price) pr.addView(Theme.chip(a, "↓ " + Theme.money(was), Theme.GREEN));
        box.addView(pr, gap(a, 10));

        String desc = o.optString("description", "");
        if (!desc.isEmpty()) box.addView(Theme.muted(a, desc), gap(a, 6));
        JSONArray imgs = o.optJSONArray("delivery_methods");
        String unit = o.optString("unit_label", "");
        String meta = "برند: " + o.optString("brand", "—")
                + (unit.isEmpty() ? "" : " · واحد: " + unit)
                + " · موجودی: " + Theme.fa(o.optLong("available_qty"))
                + (imgs == null ? "" : " · ارسال: " + joinLabels(imgs));
        box.addView(Theme.muted(a, meta), gap(a, 6));
        String expiry = o.optString("expiry_note", "");
        if (!expiry.isEmpty()) box.addView(Theme.muted(a, "انبار: " + expiry), gap(a, 4));

        // انتخاب تعداد
        LinearLayout qtyRow = Theme.row(a);
        EditText qty = Theme.input(a, "تعداد (حداقل " + Theme.fa(min) + ")");
        qty.setInputType(android.text.InputType.TYPE_CLASS_NUMBER);
        qty.setText(String.valueOf(min));
        qtyRow.addView(qty, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        Button add = Theme.primary(a, "افزودن به سبد");
        LinearLayout.LayoutParams al = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        al.rightMargin = Theme.dip(a, 8);
        add.setLayoutParams(al);
        add.setOnClickListener(v -> {
            int q = 1;
            try {
                q = Integer.parseInt(qty.getText().toString().trim());
            } catch (Exception ignored) {}
            if (q < min || q > max) {
                Theme.toast(a, "تعداد باید بین " + Theme.fa(min) + " و " + Theme.fa(max) + " باشد");
                return;
            }
            PageMarket.addToCart(a, id, q, () -> home.select(2));
        });
        qtyRow.addView(add);
        box.addView(qtyRow, gap(a, 12));

        // مقایسهٔ قیمت
        LinearLayout cmp = Theme.col(a);
        cmp.addView(Theme.text(a, "مقایسهٔ قیمت در بازار", 13, Theme.CYAN, true));
        Api.get("/api/v1/markets/" + mk() + "/offers/" + id + "/compare", (res, err) -> Api.ui(() -> {
            if (err != null || res == null) {
                cmp.addView(Theme.muted(a, "مقایسه‌ای در دسترس نیست"), gap(a, 6));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                cmp.addView(Theme.muted(a, "آفر قابل مقایسه‌ای نیست"), gap(a, 6));
                return;
            }
            for (int i = 0; i < Math.min(items.length(), 6); i++) {
                JSONObject it = items.optJSONObject(i);
                if (it == null) continue;
                LinearLayout r = Theme.row(a);
                TextView n = Theme.text(a, it.optString("seller_name", it.optString("title", "فروشنده")),
                        12, Theme.WHITE, false);
                r.addView(n, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
                r.addView(Theme.text(a, Theme.money(it.optLong("unit_price_rials", it.optLong("price_rials"))),
                        12, Theme.PINK_SOFT, true));
                cmp.addView(r, gap(a, 6));
            }
        }));
        box.addView(cmp, gap(a, 12));

        // نظرات
        LinearLayout rev = Theme.col(a);
        rev.addView(Theme.text(a, "نظرات همسایه‌ها", 13, Theme.CYAN, true));
        Api.get("/api/v1/markets/" + mk() + "/offers/" + id + "/reviews", (res, err) -> Api.ui(() -> {
            if (err != null || res == null) return;
            JSONArray items = res.optJSONArray("items");
            double avg = res.optDouble("avg_rating", 0);
            rev.addView(Theme.muted(a, "میانگین: " + fa1(avg) + " از ۵ (" + Theme.fa(res.optInt("count")) + " نظر)"),
                    gap(a, 4));
            if (items != null) {
                for (int i = 0; i < Math.min(items.length(), 4); i++) {
                    JSONObject it = items.optJSONObject(i);
                    if (it == null) continue;
                    rev.addView(Theme.muted(a, "★ " + Theme.fa((long) it.optDouble("rating", 5))
                            + " — " + it.optString("comment", "…")), gap(a, 4));
                }
            }
        }));
        box.addView(rev, gap(a, 12));

        Ui.sheet(home, title, box);
    }

    private static String firstImage(JSONObject o) {
        JSONArray imgs = o.optJSONArray("images");
        return imgs == null || imgs.length() == 0 ? null : imgs.optString(0, null);
    }

    private static String joinLabels(JSONArray arr) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < arr.length(); i++) {
            JSONObject m = arr.optJSONObject(i);
            if (m == null) continue;
            if (b.length() > 0) b.append("، ");
            b.append(m.optString("label", m.optString("method", "")));
        }
        return b.length() == 0 ? "—" : b.toString();
    }

    private static String fa1(double v) {
        return Theme.fa(Math.round(v * 10) / 10L).replace("٫", ".");
    }

    private static String mk() {
        return Store.marketId() == null ? "1" : Store.marketId();
    }

    // ── کیف پول ───────────────────────────────────────────────────────────
    public static void wallet(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        LinearLayout loading = Ui.state(a, "در حال دریافت کیف پول…", false, null);
        box.addView(loading);
        Ui.sheet(home, "کیف پول من", box);
        Api.get("/api/v1/markets/" + mk() + "/me/wallet", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true,
                        () -> wallet(home)));
                return;
            }
            JSONObject w = res.optJSONObject("wallet");
            long bal = w == null ? 0 : w.optLong("balance_rials");
            long credit = w == null ? 0 : w.optLong("credit_available_rials");
            LinearLayout hero = Theme.cardTint(a, Theme.GREEN, 0.12f);
            hero.addView(Theme.text(a, Theme.money(bal), 24, Theme.GREEN, true));
            hero.addView(Theme.muted(a, "اعتبار قابل استفاده: " + Theme.money(credit)));
            box.addView(hero, gap(a, 0));

            LinearLayout acts = Theme.row(a);
            Button top = Theme.primary(a, "شارژ کیف پول");
            acts.addView(top, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
            Button pay = Theme.ghost(a, "پرداخت سفارش با کیف پول", Theme.CYAN);
            LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(0,
                    ViewGroup.LayoutParams.WRAP_CONTENT, 1);
            pl.rightMargin = Theme.dip(a, 8);
            pay.setLayoutParams(pl);
            acts.addView(pay);
            box.addView(acts, gap(a, 12));

            top.setOnClickListener(v -> Ui.prompt(a, "شارژ کیف پول",
                    "مبلغ به تومان (حداقل " + Theme.money(50000) + ")", "", true, val -> {
                        try {
                            long toman = Long.parseLong(val);
                            JSONObject body = new JSONObject();
                            body.put("amount_rials", toman * 10);
                            Api.post("/api/v1/markets/" + mk() + "/me/wallet/topup", body, (r2, e2) ->
                                    Api.ui(() -> {
                                        if (e2 != null) {
                                            Theme.toast(a, "خطا: " + LoginActivity.msgOf(e2));
                                            return;
                                        }
                                        long tid = r2.optLong("topup_id", r2.optLong("id"));
                                        if (tid > 0) {
                                            JSONObject vb = new JSONObject();
                                            Api.post("/api/v1/markets/" + mk() + "/me/wallet/topup/"
                                                    + tid + "/verify", vb, (r3, e3) -> Api.ui(() -> {
                                                Theme.toast(a, e3 == null ? "کیف پول شارژ شد ✓"
                                                        : "خطا: " + LoginActivity.msgOf(e3));
                                                home.reload();
                                            }));
                                        } else {
                                            Theme.toast(a, "درخواست شارژ ثبت شد");
                                        }
                                    }));
                        } catch (Exception ex) {
                            Theme.toast(a, "مبلغ نامعتبر است");
                        }
                    }));

            pay.setOnClickListener(v -> Ui.prompt(a, "پرداخت سفارش با کیف پول",
                    "شناسهٔ سفارش (عدد)", "", true, val -> {
                        if (val.isEmpty()) return;
                        JSONObject body = new JSONObject();
                        Api.post("/api/v1/markets/" + mk() + "/orders/" + val + "/pay-with-wallet",
                                body, (r2, e2) -> Api.ui(() -> {
                                    Theme.toast(a, e2 == null ? "پرداخت انجام شد ✓"
                                            : "خطا: " + LoginActivity.msgOf(e2));
                                    if (e2 == null) home.reload();
                                }));
                    }));

            box.addView(Ui.sectionHeader(a, "تراکنش‌های اخیر", null, null), gap(a, 14));
            JSONArray tx = res.optJSONArray("transactions");
            if (tx == null || tx.length() == 0) {
                box.addView(Theme.muted(a, "تراکنشی ثبت نشده"), gap(a, 6));
            } else {
                for (int i = 0; i < tx.length(); i++) {
                    JSONObject t = tx.optJSONObject(i);
                    if (t == null) continue;
                    boolean in = "in".equals(t.optString("direction"));
                    box.addView(Ui.listRow(a,
                            t.optString("kind_label", t.optString("kind", "تراکنش")),
                            t.optString("note", "") + (t.optString("created_at").isEmpty() ? ""
                                    : " · " + shortDate(t.optString("created_at"))),
                            (in ? "+ " : "− ") + Theme.money(t.optLong("amount_rials")),
                            in ? Theme.GREEN : Theme.AMBER, null), gap(a, 6));
                }
            }
            JSONArray notes = res.optJSONArray("notes");
            if (notes != null) {
                for (int i = 0; i < notes.length(); i++) {
                    box.addView(Theme.muted(a, "• " + notes.optString(i, "")), gap(a, 4));
                }
            }
        }));
    }

    // ── شارژ ساختمان ──────────────────────────────────────────────────────
    public static void charges(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "در حال دریافت شارژها…", false, null));
        Ui.sheet(home, "شارژ ساختمان", box);
        Api.get("/api/v1/markets/" + mk() + "/me/charges", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true,
                        () -> charges(home)));
                return;
            }
            box.addView(Theme.muted(a, "دورهٔ جاری: " + res.optString("period_label_fa", "")), gap(a, 0));
            long debt = res.optLong("total_debt_rials");
            long credit = res.optLong("total_credit_rials");
            LinearLayout g = Theme.row(a);
            g.addView(Ui.statCard(a, "بدهی", Theme.money(debt), debt > 0 ? Theme.RED : Theme.GREEN),
                    PageMarket.pair(a, true));
            g.addView(Ui.statCard(a, "اعتبار", Theme.money(credit), Theme.GREEN),
                    PageMarket.pair(a, false));
            box.addView(g, gap(a, 10));

            JSONArray as = res.optJSONArray("assessments");
            if (as != null) {
                box.addView(Ui.sectionHeader(a, "صورتحساب‌ها", null, null), gap(a, 12));
                for (int i = 0; i < as.length(); i++) {
                    JSONObject it = as.optJSONObject(i);
                    if (it == null) continue;
                    String status = it.optString("status");
                    LinearLayout row = Ui.listRow(a,
                            "شارژ " + it.optString("period_label", ""),
                            "تعرفه: " + it.optString("tariff_title", "—")
                                    + " · سررسید: " + it.optString("due_date", "—"),
                            Theme.money(it.optLong("remaining_rials")),
                            Ui.statusColor(status), null);
                    if ("unpaid".equals(status) || "overdue".equals(status)) {
                        Button pay = Theme.primary(a, "پرداخت با کیف پول");
                        LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(
                                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                        pl.topMargin = Theme.dip(a, 8);
                        long aid = it.optLong("id");
                        row.addView(pay, pl);
                        pay.setOnClickListener(v -> {
                            JSONObject body = new JSONObject();
                            try {
                                body.put("method", "wallet");
                            } catch (Exception ignored) {}
                            Api.post("/api/v1/markets/" + mk() + "/me/charges/" + aid + "/pay",
                                    body, (r2, e2) -> Api.ui(() -> {
                                        Theme.toast(a, e2 == null ? "شارژ پرداخت شد ✓"
                                                : "خطا: " + LoginActivity.msgOf(e2));
                                        if (e2 == null) {
                                            home.reload();
                                            Sheets.charges(home);
                                        }
                                    }));
                        });
                    }
                    box.addView(row, gap(a, 6));
                }
            }
            JSONArray pays = res.optJSONArray("payments");
            if (pays != null && pays.length() > 0) {
                box.addView(Ui.sectionHeader(a, "پرداخت‌های من", null, null), gap(a, 12));
                for (int i = 0; i < pays.length(); i++) {
                    JSONObject it = pays.optJSONObject(i);
                    if (it == null) continue;
                    box.addView(Ui.listRow(a, "پرداخت " + Theme.money(it.optLong("amount_rials")),
                            "روش: " + it.optString("method") + " · " + shortDate(it.optString("paid_at")),
                            it.optString("ref", ""), Theme.CYAN, null), gap(a, 6));
                }
            }
        }));
    }

    // ── نظرسنجی‌ها ────────────────────────────────────────────────────────
    public static void surveys(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "در حال دریافت نظرسنجی‌ها…", false, null));
        Ui.sheet(home, "نظرسنجی‌های برج", box);
        Api.get("/api/v1/markets/" + mk() + "/surveys", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true,
                        () -> surveys(home)));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "نظرسنجی فعالی وجود ندارد", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject s = items.optJSONObject(i);
                if (s == null) continue;
                box.addView(Ui.listRow(a, s.optString("title", "نظرسنجی"),
                        s.optString("kind_label", "") + " · " + Ui.statusLabel(s.optString("status")),
                        s.optString("confidentiality_label", ""),
                        Ui.statusColor(s.optString("status")),
                        () -> surveyDetail(home, s)), gap(a, 6));
            }
        }));
    }

    private static void surveyDetail(HomeActivity home, JSONObject s) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        long sid = s.optLong("id");
        box.addView(Theme.text(a, s.optString("title", ""), 15, Theme.WHITE, true));
        String desc = s.optString("description", s.optString("purpose", ""));
        if (!desc.isEmpty()) box.addView(Theme.muted(a, desc), gap(a, 6));

        LinearLayout results = Theme.col(a);
        LinearLayout vote = Theme.col(a);
        box.addView(vote, gap(a, 10));
        box.addView(results, gap(a, 10));

        Api.get("/api/v1/markets/" + mk() + "/surveys/" + sid, (res, err) -> Api.ui(() -> {
            if (err != null || res == null) return;
            JSONArray qs = res.optJSONArray("questions");
            if (qs != null) {
                for (int i = 0; i < qs.length(); i++) {
                    JSONObject q = qs.optJSONObject(i);
                    if (q == null) continue;
                    vote.addView(Theme.text(a, q.optString("text", "سؤال"), 13, Theme.WHITE, true), gap(a, 8));
                    JSONArray opts = q.optJSONArray("options");
                    if (opts != null) {
                        for (int j = 0; j < opts.length(); j++) {
                            JSONObject op = opts.optJSONObject(j);
                            if (op == null) continue;
                            String label = op.optString("label", op.optString("text", "گزینه"));
                            String key = op.optString("key", op.optString("id", String.valueOf(j)));
                            Button b = Theme.ghost(a, label, Theme.CYAN);
                            LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(
                                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                            bl.topMargin = Theme.dip(a, 6);
                            vote.addView(b, bl);
                            b.setOnClickListener(v -> {
                                JSONObject body = new JSONObject();
                                try {
                                    body.put("question_id", q.optInt("id"));
                                    body.put("choice_key", key);
                                } catch (Exception ignored) {}
                                Api.post("/api/v1/markets/" + mk() + "/surveys/" + sid + "/vote",
                                        body, (r2, e2) -> Api.ui(() -> {
                                            Theme.toast(a, e2 == null ? "رأی شما ثبت شد ✓"
                                                    : "خطا: " + LoginActivity.msgOf(e2));
                                        }));
                            });
                        }
                    }
                }
            }
            EditText free = Theme.input(a, "پاسخ متنی آزاد (اختیاری)");
            vote.addView(free, gap(a, 8));
            Button send = Theme.primary(a, "ارسال پاسخ متنی");
            vote.addView(send, gap(a, 8));
            send.setOnClickListener(v -> {
                String txt = free.getText().toString().trim();
                if (txt.isEmpty()) return;
                JSONObject body = new JSONObject();
                try {
                    body.put("text_response", txt);
                } catch (Exception ignored) {}
                Api.post("/api/v1/markets/" + mk() + "/surveys/" + sid + "/vote", body, (r2, e2) ->
                        Api.ui(() -> Theme.toast(a, e2 == null ? "ثبت شد ✓"
                                : "خطا: " + LoginActivity.msgOf(e2))));
            });
        }));

        Api.get("/api/v1/markets/" + mk() + "/surveys/" + sid + "/results", (res, err) -> Api.ui(() -> {
            if (err != null || res == null) return;
            JSONArray rs = res.optJSONArray("items");
            if (rs == null) return;
            results.addView(Theme.text(a, "نتایج زنده", 13, Theme.GREEN, true));
            for (int i = 0; i < rs.length(); i++) {
                JSONObject r = rs.optJSONObject(i);
                if (r == null) continue;
                results.addView(Theme.muted(a, r.optString("label", "گزینه") + " — "
                        + Theme.fa(r.optInt("votes")) + " رأی"), gap(a, 4));
            }
        }));

        Ui.sheet(home, "نظرسنجی", box);
    }

    // ── کمپین رفاهی ───────────────────────────────────────────────────────
    public static void welfare(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "در حال دریافت کمپین‌ها…", false, null));
        Ui.sheet(home, "کمپین‌های رفاهی برج", box);
        Api.get("/api/v1/markets/" + mk() + "/welfare-campaigns", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true,
                        () -> welfare(home)));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "کمپین فعالی وجود ندارد", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject c = items.optJSONObject(i);
                if (c == null) continue;
                box.addView(Ui.listRow(a, c.optString("title", "کمپین"),
                        c.optString("description", c.optString("purpose", "")),
                        Ui.statusLabel(c.optString("status")),
                        Ui.statusColor(c.optString("status")),
                        () -> {
                            LinearLayout d = Theme.col(a);
                            d.addView(Theme.muted(a, c.optString("description", "")));
                            d.addView(Theme.muted(a, "سهمیه: " + Theme.money(c.optLong("budget_rials",
                                    c.optLong("planned_rials")))));
                            Ui.sheet(home, "کمپین رفاهی", d);
                        }), gap(a, 6));
            }
        }));
    }

    // ── اعلان‌ها ───────────────────────────────────────────────────────────
    public static void notifications(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        Button readAll = Theme.ghost(a, "خواندن همه", Theme.GREEN);
        box.addView(readAll);
        readAll.setOnClickListener(v -> {
            JSONObject body = new JSONObject();
            Api.post("/api/v1/me/notifications/read-all", body, (r, e) -> Api.ui(() -> {
                Theme.toast(a, e == null ? "همه خوانده شد ✓" : "خطا");
                if (e == null) {
                    home.reload();
                    Sheets.notifications(home);
                }
            }));
        });
        LinearLayout list = Theme.col(a);
        box.addView(list, gap(a, 10));
        list.addView(Ui.state(a, "در حال دریافت…", false, null));
        Ui.sheet(home, "اعلان‌ها", box);
        Api.get("/api/v1/me/notifications", (res, err) -> Api.ui(() -> {
            list.removeAllViews();
            if (err != null || res == null) {
                list.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true,
                        () -> notifications(home)));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                list.addView(Ui.state(a, "اعلانی ندارید", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject n = items.optJSONObject(i);
                if (n == null) continue;
                String title = n.optString("title", n.optString("kind", "اعلان"));
                boolean unread = n.optBoolean("unread", !n.optBoolean("is_read", true));
                list.addView(Ui.listRow(a, title,
                        n.optString("body", n.optString("message", ""))
                                + " · " + shortDate(n.optString("created_at")),
                        unread ? "جدید" : "", unread ? Theme.AMBER : Theme.MUTED,
                        () -> {
                            long nid = n.optLong("id");
                            Api.post("/api/v1/me/notifications/" + nid + "/read",
                                    new JSONObject(), (r, e) -> Api.ui(() -> Sheets.notifications(home)));
                        }), gap(a, 6));
            }
        }));
    }

    // ── امتیاز و پیشرفت ───────────────────────────────────────────────────
    public static void reputation(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "در حال دریافت…", false, null));
        Ui.sheet(home, "امتیاز و نشان‌های من", box);
        Api.get("/api/v1/markets/" + mk() + "/me/reputation", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true,
                        () -> reputation(home)));
                return;
            }
            box.addView(Theme.text(a, "سطح فروشندگی: " + res.optString("seller_level", "—"),
                    14, Theme.PINK_SOFT, true));
            JSONObject pr = res.optJSONObject("principle");
            if (pr != null) {
                box.addView(Theme.muted(a, "اصل رفتاری: " + pr.optString("label", pr.optString("score", "—"))),
                        gap(a, 4));
            }
            JSONArray dims = res.optJSONArray("dimensions");
            if (dims != null) {
                for (int i = 0; i < dims.length(); i++) {
                    JSONObject d = dims.optJSONObject(i);
                    if (d == null) continue;
                    box.addView(Ui.listRow(a, d.optString("label", d.optString("key", "بعد")),
                            d.optString("note", ""),
                            String.valueOf(d.optDouble("score", 0)), Theme.CYAN, null), gap(a, 6));
                }
            }
            // پیشرفت
            Api.get("/api/v1/markets/" + mk() + "/me/progression", (p2, e2) -> Api.ui(() -> {
                if (e2 == null && p2 != null && p2.optJSONArray("items") != null) {
                    JSONArray apps = p2.optJSONArray("items");
                    if (apps.length() > 0) {
                        box.addView(Ui.sectionHeader(a, "درخواست‌های ارتقای نقش", null, null), gap(a, 12));
                        for (int i = 0; i < apps.length(); i++) {
                            JSONObject ap = apps.optJSONObject(i);
                            if (ap == null) continue;
                            box.addView(Ui.listRow(a, ap.optString("target_role", ap.optString("role", "نقش")),
                                    Ui.statusLabel(ap.optString("status")),
                                    "", 0, null), gap(a, 6));
                        }
                    }
                }
            }));
            // آموزش
            Api.get("/api/v1/markets/" + mk() + "/me/training", (t2, e2) -> Api.ui(() -> {
                if (e2 != null || t2 == null) return;
                JSONArray items = t2.optJSONArray("items");
                if (items == null || items.length() == 0) return;
                box.addView(Ui.sectionHeader(a, "دوره‌های آموزشی", null, null), gap(a, 12));
                for (int i = 0; i < items.length(); i++) {
                    JSONObject c = items.optJSONObject(i);
                    if (c == null) continue;
                    String key = c.optString("course_key", c.optString("key"));
                    String title = c.optString("title", key);
                    boolean done = c.optBoolean("completed");
                    LinearLayout row = Ui.listRow(a, title,
                            done ? "✓ تکمیل‌شده" : "در انتظار تکمیل", "", 0, null);
                    if (!done && key != null && !key.isEmpty()) {
                        Button b = Theme.primary(a, "علامت‌زدن به‌عنوان تکمیل‌شده");
                        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(
                                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                        bl.topMargin = Theme.dip(a, 8);
                        row.addView(b, bl);
                        b.setOnClickListener(v -> {
                            JSONObject body = new JSONObject();
                            Api.post("/api/v1/markets/" + mk() + "/me/training/" + key + "/complete",
                                    body, (r2, e3) -> Api.ui(() -> {
                                        Theme.toast(a, e3 == null ? "ثبت شد ✓" : "خطا");
                                        if (e3 == null) Sheets.reputation(home);
                                    }));
                        });
                    }
                    box.addView(row, gap(a, 6));
                }
            }));
        }));
    }

    // ── اختلافات ──────────────────────────────────────────────────────────
    public static void disputes(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "در حال دریافت…", false, null));
        Ui.sheet(home, "اختلافات و شکایات", box);
        Api.get("/api/v1/me/dispute-cases", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true,
                        () -> disputes(home)));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "پرونده‌ای ندارید — از صفحهٔ سفارش‌ها می‌توانید اختلاف ثبت کنید",
                        false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject c = items.optJSONObject(i);
                if (c == null) continue;
                box.addView(Ui.listRow(a, c.optString("title", c.optString("subject", "پرونده")),
                        c.optString("description", "") + " · " + Ui.statusLabel(c.optString("status")),
                        Ui.statusLabel(c.optString("status")),
                        Ui.statusColor(c.optString("status")), null), gap(a, 6));
            }
        }));
    }

    // ── حاکمیت ────────────────────────────────────────────────────────────
    public static void governance(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Ui.state(a, "در حال دریافت سیاست‌ها…", false, null));
        Ui.sheet(home, "منشور و سیاست‌های برج", box);
        Api.get("/api/v1/markets/" + mk() + "/policies", (res, err) -> Api.ui(() -> {
            box.removeAllViews();
            if (err != null || res == null) {
                box.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true,
                        () -> governance(home)));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                box.addView(Ui.state(a, "سیاستی ثبت نشده", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject p = items.optJSONObject(i);
                if (p == null) continue;
                LinearLayout row = Ui.listRow(a, p.optString("title", "سیاست"),
                        p.optString("scope", "") + " · نسخهٔ " + p.optString("version_label", "—"),
                        "", 0, null);
                Button accept = Theme.ghost(a, "پذیرش منشور", Theme.GREEN);
                LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                bl.topMargin = Theme.dip(a, 8);
                row.addView(accept, bl);
                accept.setOnClickListener(v -> {
                    JSONObject body = new JSONObject();
                    try {
                        body.put("policy_id", p.optInt("id"));
                    } catch (Exception ignored) {}
                    Api.post("/api/v1/markets/" + mk() + "/policies/accept", body, (r2, e2) ->
                            Api.ui(() -> Theme.toast(a, e2 == null ? "پذیرفته شد ✓"
                                    : "خطا: " + LoginActivity.msgOf(e2))));
                });
                box.addView(row, gap(a, 6));
            }
        }));
    }

    // ── تنظیمات ───────────────────────────────────────────────────────────
    public static void settings(HomeActivity home) {
        Activity a = home;
        LinearLayout box = Theme.col(a);
        box.addView(Theme.muted(a, "آدرس سرور سامانه:"));
        TextView url = Theme.text(a, Store.baseUrl(), 13, Theme.CYAN, true);
        url.setOnClickListener(v -> Ui.prompt(a, "آدرس سرور", "مثلاً http://188.212.96.235:8074",
                Store.baseUrl(), false, val -> {
                    if (val.isEmpty()) return;
                    Store.setBaseUrl(val);
                    Theme.toast(a, "ذخیره شد — صفحه بازخوانی می‌شود");
                    home.reload();
                }));
        box.addView(url, gap(a, 6));
        box.addView(Theme.muted(a, "برای تغییر سرور، دکمهٔ بالا را لمس کنید."));
        box.addView(Theme.muted(a, "نسخهٔ نیتیو " + Theme.VERSION + " — بازار خصوصی ساکنان برج"));
        Button about = Theme.ghost(a, "دربارهٔ بازار برج", Theme.PINK_SOFT);
        about.setOnClickListener(v -> Theme.toast(a,
                "بازار خصوصی ساکنان برج — خرید، فروش و خدمات درون‌برجی"));
        box.addView(about, gap(a, 10));
        Ui.sheet(home, "تنظیمات", box);
    }

    // ── پیوستن به برج دیگر ────────────────────────────────────────────────
    public static void joinMarket(HomeActivity home) {
        Activity a = home;
        Ui.prompt(a, "پیوستن به برج", "کد عضویت برج (مثلاً NGIN100)", "", false, value -> {
            if (value.isEmpty()) return;
            JSONObject body = new JSONObject();
            try {
                body.put("code", value);
            } catch (Exception ignored) {}
            Api.post("/api/v1/me/membership-requests/by-code", body, (res, err) -> Api.ui(() ->
                    Theme.toast(a, err == null ? "درخواست عضویت ثبت شد ✓"
                            : "خطا: " + LoginActivity.msgOf(err))));
        });
    }

    // ── ابزار ──
    static String shortDate(String iso) {
        if (iso == null || iso.length() < 10) return "";
        return iso.substring(0, 10);
    }
}
