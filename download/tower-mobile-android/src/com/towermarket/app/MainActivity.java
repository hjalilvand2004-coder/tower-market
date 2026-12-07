package com.towermarket.app;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.graphics.Color;
import android.os.Bundle;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/**
 * بازار برج — نسخهٔ اندروید (پوستهٔ بومی WebView روی رابط React سامانه)
 * آدرس سرور در BASE_URL؛ برای تغییر، همین ثابت را ویرایش و دوباره بسازید.
 */
public class MainActivity extends Activity {

    static final String BASE_URL = "http://188.212.96.235:8076/";

    private WebView web;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        getWindow().setStatusBarColor(Color.parseColor("#16122B"));
        getWindow().setNavigationBarColor(Color.parseColor("#16122B"));

        web = new WebView(this);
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
                if (request != null && request.isForMainFrame()) {
                    showErrorPage();
                }
            }
        });

        setContentView(web);

        if (savedInstanceState != null) {
            web.restoreState(savedInstanceState);
        } else {
            web.loadUrl(BASE_URL);
        }
    }

    private void showErrorPage() {
        String html =
            "<html dir='rtl'><head><meta charset='utf-8'>"
          + "<meta name='viewport' content='width=device-width, initial-scale=1'></head>"
          + "<body style='background:#16122B;color:#FFFFFF;font-family:sans-serif;"
          + "text-align:center;padding-top:32vh;line-height:2'>"
          + "<h2 style='margin:0'>اتصال به بازار برج برقرار نشد</h2>"
          + "<p style='color:#B0B8C0'>اینترنت دستگاه یا سرور سامانه را بررسی کنید.</p>"
          + "<p><a style='color:#37DCF2;font-size:18px;text-decoration:none;"
          + "border:1px solid #37DCF2;border-radius:8px;padding:8px 18px'"
          + " href='" + BASE_URL + "'>تلاش دوباره</a></p>"
          + "</body></html>";
        web.loadDataWithBaseURL(null, html, "text/html", "utf-8", null);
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
