package com.towermarket.app;

import android.app.Activity;
import android.graphics.Typeface;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

/** پوستهٔ اصلی: سربرگ + بدنه + ناوبری پایین ۵ تبی */
public class HomeActivity extends Activity {

    public FrameLayout body;
    public TextView headerTitle;
    private LinearLayout tabBar;
    private LinearLayout[] tabItems;
    private int current = -1;
    public static final String[] TABS = {"خانه", "بازار", "سبد", "سفارش‌ها", "بیشتر"};

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Store.init(this);
        getWindow().setStatusBarColor(Theme.NAVY_2);
        getWindow().setNavigationBarColor(Theme.NAVY_2);

        LinearLayout root = Theme.col(this);
        root.setBackgroundColor(Theme.NAVY);
        root.setLayoutDirection(View.LAYOUT_DIRECTION_RTL);

        // ── سربرگ ──
        LinearLayout header = Theme.row(this);
        header.setBackground(Theme.grad(Theme.NAVY_2, Theme.withAlpha(Theme.PLUM, 200), 0));
        int hp = Theme.dip(this, 14);
        header.setPadding(hp, Theme.dip(this, 26), hp, hp);

        View dot = new View(this);
        dot.setBackground(Theme.fill(Theme.PINK, 99));
        header.addView(dot, new LinearLayout.LayoutParams(Theme.dip(this, 10), Theme.dip(this, 10)));
        LinearLayout.LayoutParams dl = (LinearLayout.LayoutParams) dot.getLayoutParams();
        dl.rightMargin = Theme.dip(this, 9);
        dot.setLayoutParams(dl);

        headerTitle = Theme.text(this, marketTitle(), 16, Theme.WHITE, true);
        header.addView(headerTitle, new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1));

        TextView ver = Theme.chip(this, "v" + Theme.VERSION, Theme.CYAN);
        header.addView(ver);

        TextView refresh = Theme.text(this, "↻", 20, Theme.PINK_SOFT, true);
        LinearLayout.LayoutParams rl = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        rl.rightMargin = Theme.dip(this, 10);
        rl.leftMargin = Theme.dip(this, 10);
        refresh.setLayoutParams(rl);
        refresh.setOnClickListener(v -> reload());
        header.addView(refresh);

        TextView out = Theme.text(this, "خروج", 12, Theme.MUTED, false);
        out.setOnClickListener(v -> Ui.confirm(this, "از حساب خارج می‌شوید؟", () -> {
            Api.post("/api/v1/auth/logout", new org.json.JSONObject(), (r, e) -> {});
            Store.logout();
            startActivity(new android.content.Intent(this, LoginActivity.class));
            finish();
        }));
        header.addView(out);
        root.addView(header, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        // ── بدنه ──
        body = new FrameLayout(this);
        body.setBackgroundColor(Theme.NAVY);
        root.addView(body, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));

        // ── ناوبری پایین ──
        tabBar = Theme.row(this);
        tabBar.setBackground(Theme.fill(Theme.withAlpha(Theme.NAVY_2, 0xFA), 0));
        tabBar.setPadding(0, Theme.dip(this, 4), 0, Theme.dip(this, 10));
        tabItems = new LinearLayout[TABS.length];
        for (int i = 0; i < TABS.length; i++) {
            tabItems[i] = tabItem(TABS[i]);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0,
                    ViewGroup.LayoutParams.MATCH_PARENT, 1);
            final int idx = i;
            tabItems[i].setOnClickListener(v -> select(idx));
            tabBar.addView(tabItems[i], lp);
        }
        root.addView(tabBar, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        setContentView(root);

        select(0);
    }

    private String marketTitle() {
        String n = Store.marketName();
        return n.isEmpty() ? "بازار برج" : "برج «" + n + "»";
    }

    private LinearLayout tabItem(String label) {
        LinearLayout wrap = new LinearLayout(this);
        wrap.setOrientation(LinearLayout.VERTICAL);
        wrap.setGravity(Gravity.CENTER);
        TextView dot2 = new TextView(this);
        dot2.setText("•");
        dot2.setTextSize(8);
        dot2.setTextColor(Theme.withAlpha(Theme.PINK, 40));
        dot2.setGravity(Gravity.CENTER);
        TextView t = Theme.text(this, label, 12, Theme.MUTED, false);
        t.setGravity(Gravity.CENTER);
        wrap.addView(dot2);
        wrap.addView(t);
        return wrap;
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (current >= 0) reload();
    }

    /** سوییچ تب — بازسازی کامل صفحهٔ فعال */
    public void select(int idx) {
        current = idx;
        body.removeAllViews();
        body.addView(buildPage(idx), new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        highlight(idx);
        headerTitle.setText(marketTitle());
    }

    private void highlight(int idx) {
        for (int i = 0; i < tabItems.length; i++) {
            LinearLayout w = tabItems[i];
            TextView dot2 = (TextView) w.getChildAt(0);
            TextView t = (TextView) w.getChildAt(1);
            boolean on = i == idx;
            dot2.setTextColor(on ? Theme.PINK : Theme.withAlpha(Theme.PINK, 40));
            t.setTextColor(on ? Theme.WHITE : Theme.MUTED);
            t.setTypeface(Typeface.DEFAULT_BOLD, on ? Typeface.BOLD : Typeface.NORMAL);
        }
    }

    private View buildPage(int idx) {
        switch (idx) {
            case 0: return PageHome.build(this);
            case 1: return PageMarket.build(this);
            case 2: return PageCart.build(this);
            case 3: return PageOrders.build(this);
            default: return PageMore.build(this);
        }
    }

    public void reload() {
        if (current >= 0) {
            body.removeAllViews();
            body.addView(buildPage(current), new FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        }
    }
}
