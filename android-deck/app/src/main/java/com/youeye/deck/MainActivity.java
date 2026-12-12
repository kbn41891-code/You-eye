package com.youeye.deck;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONObject;

/** The deck, full screen: a page bundled inside the app (nothing is loaded from the internet). */
public class MainActivity extends Activity {
    private WebView web;
    private final SharedPreferences.OnSharedPreferenceChangeListener watch = (p, k) -> refresh();

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        web.setWebViewClient(new WebViewClient());   // links stay inside; the page has none to the outside
        web.addJavascriptInterface(new Bridge(), "Deck");
        web.loadUrl("file:///android_asset/deck.html");
        setContentView(web);
        // Lets the recording notice (with its Stop button) show. Android asks the creator once; declining is fine.
        if (checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED
                && !Deck.prefs(this).getBoolean("asked_notify", false)) {
            Deck.prefs(this).edit().putBoolean("asked_notify", true).apply();
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1);
        }
    }

    @Override protected void onResume() { super.onResume(); Deck.prefs(this).registerOnSharedPreferenceChangeListener(watch); refresh(); }
    @Override protected void onPause() { Deck.prefs(this).unregisterOnSharedPreferenceChangeListener(watch); super.onPause(); }

    private void refresh() {
        if (web != null) web.post(() -> web.evaluateJavascript("window.deckRefresh && window.deckRefresh()", null));
    }

    @Override
    public void onBackPressed() { if (web.canGoBack()) web.goBack(); else super.onBackPressed(); }

    /** What the page may ask the app to do. Nothing else is exposed. */
    final class Bridge {
        @JavascriptInterface public String state() {
            try {
                JSONObject o = new JSONObject();
                o.put("recording", Deck.recording(MainActivity.this));
                o.put("status", Deck.prefs(MainActivity.this).getString("status", "Ready"));
                o.put("log", Deck.logJson(MainActivity.this));
                o.put("version", getPackageManager().getPackageInfo(getPackageName(), 0).versionName);
                o.put("bubble", Deck.prefs(MainActivity.this).getBoolean("bubble", false));
                o.put("overlay_allowed", BubbleService.allowed(MainActivity.this));
                o.put("usage_allowed", Xray.usageAllowed(MainActivity.this));
                o.put("report", Xray.lastText());
                o.put("report_package", Xray.last == null ? "" : Xray.last.optString("package"));
                return o.toString();
            } catch (Exception e) {
                return "{}";
            }
        }
        @JavascriptInterface public void saveXray() { new Thread(() -> Deck.saveXray(MainActivity.this)).start(); }
        @JavascriptInterface public void record() { startActivity(new Intent(MainActivity.this, CaptureActivity.class)); }
        @JavascriptInterface public void stop() {
            startService(new Intent(MainActivity.this, RecorderService.class).setAction(RecorderService.STOP));
        }
        @JavascriptInterface public void exportLog() { new Thread(() -> Deck.exportLog(MainActivity.this)).start(); }
        @JavascriptInterface public String apps() { return Xray.apps(MainActivity.this).toString(); }
        @JavascriptInterface public void xrayApp(String pkg) { new Thread(() -> Xray.app(MainActivity.this, pkg)).start(); }
        @JavascriptInterface public void xrayUrl(String url) { new Thread(() -> Xray.web(MainActivity.this, url)).start(); }
        @JavascriptInterface public void saveReport() { new Thread(() -> Xray.saveReport(MainActivity.this)).start(); }
        @JavascriptInterface public void saveApk(String pkg) { new Thread(() -> Xray.saveApk(MainActivity.this, pkg)).start(); }
        @JavascriptInterface public void bubbleOn() {
            if (!BubbleService.allowed(MainActivity.this)) {
                startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                        android.net.Uri.parse("package:" + getPackageName())));
                return;
            }
            startForegroundService(new Intent(MainActivity.this, BubbleService.class));
            moveTaskToBack(true);   // show the home screen with the bubble on it
        }
        @JavascriptInterface public void bubbleOff() {
            startService(new Intent(MainActivity.this, BubbleService.class).setAction(BubbleService.HIDE));
        }
        @JavascriptInterface public void allowUsage() {
            startActivity(new Intent(android.provider.Settings.ACTION_USAGE_ACCESS_SETTINGS));
        }
        @JavascriptInterface public void clearLog() {
            Deck.prefs(MainActivity.this).edit().putString("log", "[]").putString("status", "Log cleared").apply();
            Deck.updateWidgets(MainActivity.this);
        }
    }
}
