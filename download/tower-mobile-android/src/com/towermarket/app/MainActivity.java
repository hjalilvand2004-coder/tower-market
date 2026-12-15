package com.towermarket.app;

import android.animation.ValueAnimator;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.PorterDuff;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.animation.DecelerateInterpolator;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;

import java.util.Random;

/**
 * بازار برج — نسخهٔ اندروید (پوستهٔ بومی WebView روی رابط React سامانه)
 * v1.16.2: صفحهٔ آغاز کیهانی (گرادیان شبانه + ستاره‌های چشمک‌زن + هالهٔ صورتی/فیروزه‌ای)
 * با انتقال نرم به صفحهٔ اول سامانه؛ آدرس سرور در BASE_URL (پورت 8074).
 */
public class MainActivity extends Activity {

    static final String BASE_URL = "http://188.212.96.235:8074/";
    static final String VERSION = "v1.16.2";

    // پالت «سرخابی + فیروزه‌ای روی سرمه‌ای کیهانی» — هم‌سو با تم v1.16.2
    static final int NAVY = Color.parseColor("#0B0721");
    static final int NAVY_2 = Color.parseColor("#16122B");
    static final int PLUM = Color.parseColor("#2A1240");
    static final int PINK = Color.parseColor("#E44FA0");
    static final int PINK_SOFT = Color.parseColor("#F27BC0");
    static final int CYAN = Color.parseColor("#37DCF2");
    static final int MUTED = Color.parseColor("#B9C0CF");
    static final int WHITE = Color.parseColor("#FFFFFF");

    private FrameLayout root;
    private WebView web;
    private FrameLayout splash;
    private TextView connecting;
    private TextView errTitle;
    private TextView errDesc;
    private View retryBtn;
    private ProgressBar bar;
    private ValueAnimator dotsAnim;
    private boolean loadFailed = false;
    private long loadStart = 0;

    private float dp(float v) {
        return v * getResources().getDisplayMetrics().density;
    }

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        getWindow().setStatusBarColor(NAVY_2);
        getWindow().setNavigationBarColor(NAVY_2);

        root = new FrameLayout(this);
        root.setBackgroundColor(NAVY);

        web = new WebView(this);
        web.setAlpha(0f);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setTextZoom(100); // بی‌تأثیر کردن بزرگ‌نمایی سیستم تا چیدمان فارسی نلرزد
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);
        s.setMediaPlaybackRequiresUserGesture(false);

        web.setWebViewClient(new WebViewClient() {
            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request != null && request.isForMainFrame()) showLoadError();
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                if (!loadFailed) revealWeb();
            }
        });

        root.addView(web, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
        buildSplash();
        setContentView(root);

        if (savedInstanceState != null) {
            web.restoreState(savedInstanceState);
            revealWeb();
        } else {
            loadStart = System.currentTimeMillis();
            web.loadUrl(BASE_URL);
        }
    }

    /** صفحهٔ آغاز کیهانی — تا بارگذاری صفحهٔ اول سامانه نمایش داده می‌شود. */
    private void buildSplash() {
        splash = new FrameLayout(this);
        splash.addView(new CosmicView(this), new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));

        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setGravity(Gravity.CENTER);
        FrameLayout.LayoutParams colLp = new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.WRAP_CONTENT, FrameLayout.LayoutParams.WRAP_CONTENT,
                Gravity.CENTER);
        colLp.leftMargin = colLp.rightMargin = (int) dp(28);
        splash.addView(col, colLp);

        ImageView icon = new ImageView(this);
        icon.setImageResource(R.mipmap.ic_launcher);
        LinearLayout.LayoutParams iconLp = new LinearLayout.LayoutParams(
                (int) dp(104), (int) dp(104));
        iconLp.gravity = Gravity.CENTER_HORIZONTAL;
        iconLp.bottomMargin = (int) dp(18);
        col.addView(icon, iconLp);

        col.addView(title("بازار برج", 32, Typeface.BOLD, WHITE, 4));
        col.addView(title("بازار خصوصی ساکنان برج", 14, Typeface.NORMAL, MUTED, 14));

        TextView chip = title(VERSION, 12, Typeface.BOLD, PINK_SOFT, 18);
        GradientDrawable chipBg = new GradientDrawable();
        chipBg.setColor(Color.parseColor("#22E44FA0"));
        chipBg.setStroke((int) dp(1), Color.parseColor("#66E44FA0"));
        chipBg.setCornerRadius(dp(16));
        chip.setPadding((int) dp(14), (int) dp(5), (int) dp(14), (int) dp(5));
        chip.setBackground(chipBg);
        chip.setGravity(Gravity.CENTER);
        col.addView(chip, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT,
                Gravity.CENTER_HORIZONTAL));

        connecting = title("در حال اتصال به سامانه", 13, Typeface.NORMAL, CYAN, 22);
        col.addView(connecting);

        errTitle = title("اتصال به بازار برج برقرار نشد", 18, Typeface.BOLD, WHITE, 10);
        errTitle.setVisibility(View.GONE);
        col.addView(errTitle);
        errDesc = title("اینترنت دستگاه یا سرور سامانه را بررسی کنید", 13, Typeface.NORMAL, MUTED, 16);
        errDesc.setVisibility(View.GONE);
        col.addView(errDesc);

        retryBtn = title("تلاش دوباره", 15, Typeface.BOLD, WHITE, 0);
        GradientDrawable btnBg = new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                new int[]{PINK, Color.parseColor("#B13C86")});
        btnBg.setCornerRadius(dp(24));
        retryBtn.setBackground(btnBg);
        retryBtn.setPadding((int) dp(34), (int) dp(11), (int) dp(34), (int) dp(11));
        retryBtn.setVisibility(View.GONE);
        retryBtn.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                loadFailed = false;
                errTitle.setVisibility(View.GONE);
                errDesc.setVisibility(View.GONE);
                retryBtn.setVisibility(View.GONE);
                connecting.setVisibility(View.VISIBLE);
                bar.setVisibility(View.VISIBLE);
                loadStart = System.currentTimeMillis();
                web.loadUrl(BASE_URL);
            }
        });
        LinearLayout.LayoutParams btnLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT,
                Gravity.CENTER_HORIZONTAL);
        btnLp.topMargin = (int) dp(8);
        col.addView(retryBtn, btnLp);

        bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        bar.setIndeterminate(true);
        bar.getIndeterminateDrawable().setColorFilter(PINK, PorterDuff.Mode.SRC_IN);
        splash.addView(bar, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, (int) dp(4), Gravity.BOTTOM));

        root.addView(splash, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
        startDots();
    }

    private TextView title(String text, float sp, int style, int color, float bottomDp) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextColor(color);
        t.setTypeface(Typeface.DEFAULT_BOLD, style == Typeface.BOLD ? Typeface.BOLD : Typeface.NORMAL);
        t.setTextSize(sp);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.gravity = Gravity.CENTER_HORIZONTAL;
        lp.bottomMargin = (int) dp(bottomDp);
        t.setLayoutParams(lp);
        return t;
    }

    /** انتقال نرم از صفحهٔ آغاز به صفحهٔ سامانه (حداقل ۰٫۹ ثانیه برای چشم‌نوازی). */
    private void revealWeb() {
        final long minShow = 900;
        long elapsed = System.currentTimeMillis() - loadStart;
        final long wait = Math.max(0, minShow - elapsed);
        splash.postDelayed(new Runnable() {
            @Override
            public void run() {
                if (loadFailed) return;
                stopDots();
                web.animate().alpha(1f).setDuration(450).setInterpolator(new DecelerateInterpolator());
                splash.animate().alpha(0f).setDuration(450)
                        .setInterpolator(new DecelerateInterpolator())
                        .withEndAction(new Runnable() {
                            @Override
                            public void run() {
                                splash.setVisibility(View.GONE);
                            }
                        });
            }
        }, wait);
    }

    private void showLoadError() {
        loadFailed = true;
        stopDots();
        connecting.setVisibility(View.GONE);
        bar.setVisibility(View.GONE);
        errTitle.setVisibility(View.VISIBLE);
        errDesc.setVisibility(View.VISIBLE);
        retryBtn.setVisibility(View.VISIBLE);
        splash.setVisibility(View.VISIBLE);
        splash.setAlpha(1f);
        web.setAlpha(0f);
    }

    private void startDots() {
        dotsAnim = ValueAnimator.ofInt(0, 3);
        dotsAnim.setDuration(1400);
        dotsAnim.setRepeatCount(ValueAnimator.INFINITE);
        dotsAnim.addUpdateListener(new ValueAnimator.AnimatorUpdateListener() {
            @Override
            public void onAnimationUpdate(ValueAnimator animation) {
                int n = (Integer) animation.getAnimatedValue();
                StringBuilder sb = new StringBuilder("در حال اتصال به سامانه");
                for (int i = 0; i < n; i++) sb.append(".");
                connecting.setText(sb.toString());
            }
        });
        dotsAnim.start();
    }

    private void stopDots() {
        if (dotsAnim != null) dotsAnim.cancel();
    }

    /** پس‌زمینهٔ کیهانی: گرادیان شبانه + ستاره‌های چشمک‌زن + هالهٔ صورتی/فیروزه‌ای */
    private class CosmicView extends View {
        private final Paint bg = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint auroraPink = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint auroraCyan = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint star = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final float[] sx, sy, sr, phase;
        private final int[] starColor;
        private float twinkle;

        CosmicView(Context c) {
            super(c);
            Random r = new Random(20260214); // چیدمان ثابت ستاره‌ها
            int n = 84;
            sx = new float[n]; sy = new float[n]; sr = new float[n];
            phase = new float[n]; starColor = new int[n];
            int[] palette = {WHITE, Color.parseColor("#F8C9E6"), Color.parseColor("#BDF2FA"), PINK_SOFT};
            for (int i = 0; i < n; i++) {
                sx[i] = r.nextFloat();
                sy[i] = r.nextFloat() * 0.72f; // ستاره‌ها در بالای صفحه
                sr[i] = 0.7f + r.nextFloat() * 1.4f;
                phase[i] = r.nextFloat();
                starColor[i] = palette[r.nextInt(palette.length)];
            }
            ValueAnimator a = ValueAnimator.ofFloat(0f, 1f);
            a.setDuration(2600);
            a.setRepeatCount(ValueAnimator.INFINITE);
            a.setRepeatMode(ValueAnimator.REVERSE);
            a.addUpdateListener(new ValueAnimator.AnimatorUpdateListener() {
                @Override
                public void onAnimationUpdate(ValueAnimator animation) {
                    twinkle = (Float) animation.getAnimatedValue();
                    invalidate();
                }
            });
            a.start();
        }

        @Override
        protected void onSizeChanged(int w, int h, int ow, int oh) {
            bg.setShader(new LinearGradient(0, 0, w * 0.35f, h,
                    new int[]{NAVY, NAVY_2, PLUM}, new float[]{0f, 0.55f, 1f}, Shader.TileMode.CLAMP));
            float pr = Math.max(w, h) * 0.85f;
            auroraPink.setShader(new RadialGradient(-w * 0.10f, -h * 0.06f, pr,
                    new int[]{Color.parseColor("#5CE44FA0"), Color.parseColor("#00E44FA0")},
                    new float[]{0f, 1f}, Shader.TileMode.CLAMP));
            float cr = Math.max(w, h) * 0.7f;
            auroraCyan.setShader(new RadialGradient(w * 1.05f, h * 0.95f, cr,
                    new int[]{Color.parseColor("#4937DCF2"), Color.parseColor("#0037DCF2")},
                    new float[]{0f, 1f}, Shader.TileMode.CLAMP));
        }

        @Override
        protected void onDraw(Canvas canvas) {
            canvas.drawRect(0, 0, getWidth(), getHeight(), bg);
            canvas.drawRect(0, 0, getWidth(), getHeight(), auroraPink);
            canvas.drawRect(0, 0, getWidth(), getHeight(), auroraCyan);
            float w = getWidth(), h = getHeight();
            for (int i = 0; i < sx.length; i++) {
                float tw = 0.25f + 0.75f * (0.5f + 0.5f * (float) Math.sin((phase[i] + twinkle) * Math.PI * 2));
                star.setColor(starColor[i]);
                star.setAlpha((int) (235 * tw));
                canvas.drawCircle(sx[i] * w, sy[i] * h, sr[i] * (w / 360f), star);
            }
        }
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        if (web != null) web.saveState(outState);
    }
}
