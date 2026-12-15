package com.towermarket.app;

import android.app.Activity;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

/** تب بازار — فروشندگان، دسته‌بندی‌ها، آفرها با جست‌وجو و فیلتر + جزئیات آفر */
public final class PageMarket {
    private PageMarket() {}

    private static String mk() {
        return Store.marketId() == null ? "1" : Store.marketId();
    }

    public static View build(HomeActivity home) {
        Activity a = home;
        LinearLayout root = Theme.col(a);
        int p = Theme.dip(a, 14);
        root.setPadding(p, p, p, Theme.dip(a, 20));

        final EditText search = Theme.input(a, "جست‌وجوی کالا…");
        search.addTextChangedListener(new android.text.TextWatcher() {
            public void beforeTextChanged(CharSequence s, int a1, int b, int c) {}
            public void onTextChanged(CharSequence s, int a1, int b, int c) {}
            public void afterTextChanged(android.text.Editable s) { /* فیلتر در رندر لیست */ }
        });
        root.addView(search, match(a, 0));

        LinearLayout chipsInner = Theme.row(a);
        LinearLayout chipsWrap = Theme.col(a);
        chipsWrap.addView(chipsInner);
        root.addView(Theme.chipsRow(a, chipsInner), match(a, Theme.dip(a, 10)));

        LinearLayout sellersBox = Theme.col(a);
        root.addView(sellersBox, match(a, 0));

        LinearLayout list = Theme.col(a);
        root.addView(list, match(a, Theme.dip(a, 10)));

        LinearLayout loading = Ui.state(a, "در حال بارگذاری بازار…", false, null);
        root.addView(loading, match(a, 0));

        final String[] filterCat = {null};

        Runnable[] renderer = new Runnable[1];
        final JSONArray[] offers = new JSONArray[1];

        // دسته‌بندی‌ها
        Api.get("/api/v1/markets/" + mk() + "/categories", (cats, cErr) -> Api.ui(() -> {
            if (cErr == null && cats != null) {
                JSONArray items = cats.optJSONArray("items");
                if (items != null) {
                    chipsInner.addView(catChip(a, "همه", () -> {
                        filterCat[0] = null;
                        renderer[0].run();
                    }, true));
                    for (int i = 0; i < items.length(); i++) {
                        JSONObject c = items.optJSONObject(i);
                        if (c == null) continue;
                        final String cid = String.valueOf(c.optInt("id"));
                        String t = c.optString("title", c.optString("name", "دسته"));
                        chipsInner.addView(catChip(a, t, () -> {
                            filterCat[0] = cid;
                            renderer[0].run();
                        }, false));
                    }
                }
            }
        }));

        // فروشندگان
        Api.get("/api/v1/markets/" + mk() + "/sellers", (sres, sErr) -> Api.ui(() -> {
            if (sErr != null || sres == null) return;
            JSONArray items = sres.optJSONArray("items");
            if (items == null || items.length() == 0) return;
            sellersBox.addView(Ui.sectionHeader(a, "فروشگاه‌های برج", null, null), match(a, 0));
            for (int i = 0; i < items.length(); i++) {
                JSONObject s = items.optJSONObject(i);
                if (s == null) continue;
                String name = s.optString("display_name", "فروشگاه");
                String desc = s.optString("description", "");
                JSONObject wh = s.optJSONObject("working_hours");
                String hours = wh == null ? "" : "ساعات: " + wh.optString("start", "") + " تا " + wh.optString("end", "");
                sellersBox.addView(Ui.listRow(a, name, desc + (hours.isEmpty() ? "" : " · " + hours),
                        null, 0, null), match(a, Theme.dip(a, 6)));
            }
        }));

        // آفرها
        Api.get("/api/v1/markets/" + mk() + "/offers", (res, err) -> Api.ui(() -> {
            root.removeView(loading);
            if (err != null || res == null) {
                list.addView(Ui.state(a, "بارگذاری آفرها ناموفق: " + LoginActivity.msgOf(err),
                        true, () -> home.reload()), match(a, 0));
                return;
            }
            offers[0] = res.optJSONArray("items");
            TextView head = Theme.text(a, "کالاهای عرضه‌شده (" + Theme.fa(res.optInt("total")) + ")",
                    15, Theme.WHITE, true);
            list.addView(head, match(a, Theme.dip(a, 10)));
            renderer[0] = () -> Api.ui(() -> renderOffers(a, home, list, offers[0], search.getText().toString(), filterCat[0]));
            renderer[0].run();
        }));

        // جست‌وجوی زنده
        search.addTextChangedListener(new android.text.TextWatcher() {
            public void beforeTextChanged(CharSequence s, int a1, int b, int c) {}
            public void onTextChanged(CharSequence s, int a1, int b, int c) {}
            public void afterTextChanged(android.text.Editable s) {
                if (renderer[0] != null) renderer[0].run();
            }
        });

        return Theme.scroller(a, root);
    }

    private static TextView catChip(Activity a, String label, Runnable pick, boolean active) {
        TextView c = Theme.chip(a, label, active ? Theme.PINK : Theme.CYAN);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.rightMargin = Theme.dip(a, 6);
        c.setLayoutParams(lp);
        c.setOnClickListener(v -> {
            // ریست حالت فعال روی همهٔ چیپ‌ها
            ViewGroup parent = (ViewGroup) c.getParent();
            for (int i = 0; i < parent.getChildCount(); i++) {
                TextView sib = (TextView) parent.getChildAt(i);
                sib.setTextColor(Theme.CYAN);
                sib.setBackground(Theme.stroke(Theme.CYAN, 1, Theme.withAlpha(Theme.CYAN, 0x1A), 999));
            }
            c.setTextColor(Theme.PINK);
            c.setBackground(Theme.stroke(Theme.PINK, 1, Theme.withAlpha(Theme.PINK, 0x2A), 999));
            pick.run();
        });
        return c;
    }

    private static void renderOffers(Activity a, HomeActivity home, LinearLayout list,
                                     JSONArray items, String q, String cat) {
        // حذف ردیف‌های قبلی بعد از تیتر
        while (list.getChildCount() > 1) list.removeViewAt(list.getChildCount() - 1);
        if (items == null || items.length() == 0) {
            list.addView(Ui.state(a, "هنوز کالایی عرضه نشده است", false, null), match(a, 0));
            return;
        }
        int shown = 0;
        for (int i = 0; i < items.length(); i++) {
            JSONObject o = items.optJSONObject(i);
            if (o == null) continue;
            if (cat != null && !String.valueOf(o.optInt("category_id", -1)).equals(cat)) continue;
            String title = o.optString("title", "کالا");
            if (!q.isEmpty() && !title.contains(q) && !o.optString("brand", "").contains(q)) continue;
            shown++;
            long price = o.optLong("price_rials");
            long was = o.optLong("compare_at_price_rials");
            String brand = o.optString("brand", "");
            String unit = o.optString("unit_label", "");
            long avail = o.optLong("available_qty");
            String sub = (brand.isEmpty() ? "" : brand + " · ")
                    + (unit.isEmpty() ? "" : "واحد: " + unit + " · ")
                    + "موجودی: " + Theme.fa(avail);
            String trail = Theme.money(price) + (was > price ? "\n↓" + Theme.money(was) : "");
            LinearLayout row = Ui.listRow(a, title, sub, trail, was > price ? Theme.GREEN : Theme.PINK_SOFT,
                    () -> Sheets.offerDetail(home, o));
            list.addView(row, match(a, Theme.dip(a, 8)));
        }
        if (shown == 0) {
            list.addView(Ui.state(a, "نتیجه‌ای برای جست‌وجوی شما نیست", false, null), match(a, 0));
        }
    }

    private static LinearLayout.LayoutParams match(Activity a, int topDp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = topDp;
        return lp;
    }

    static LinearLayout.LayoutParams pair(Activity a, boolean right) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        if (right) lp.rightMargin = Theme.dip(a, 6);
        else lp.leftMargin = Theme.dip(a, 6);
        return lp;
    }

    static void addToCart(Activity a, long offerId, int qty, Runnable done) {
        JSONObject body = new JSONObject();
        try {
            body.put("offer_id", offerId);
            body.put("qty", qty);
        } catch (Exception ignored) {}
        Api.post("/api/v1/markets/" + mk() + "/cart/items", body, (res, err) -> Api.ui(() -> {
            if (err != null) {
                Theme.toast(a, "افزودن ناموفق: " + LoginActivity.msgOf(err));
            } else {
                Theme.toast(a, "به سبد خرید اضافه شد ✓");
                if (done != null) done.run();
            }
        }));
    }
}
