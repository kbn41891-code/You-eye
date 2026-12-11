package com.youeye.hive;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognizerIntent;
import android.speech.tts.TextToSpeech;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsetsController;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.TextView;

import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Locale;

/**
 * The hive, full screen. The app lives in the creator's private Hugging Face Space; this screen signs in
 * there once (Hugging Face's own login page) and then shows only the app itself, without the website
 * around it. It also pairs the widget by itself and gives the app the phone's voice typing and read-aloud.
 */
public class MainActivity extends Activity {
    private static final String SPACE_PAGE = Hive.APP_URL;
    private static final int SPEECH = 7;
    private WebView web;
    private TextView splash;
    private TextToSpeech tts;
    private String pendingAction;   // "inbox" or "type", done once the app has loaded
    private final Handler ui = new Handler(Looper.getMainLooper());

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        String crash = Hive.prefs(this).getString("crash", null);
        if (crash != null) {   // the app crashed last time: show why, once, so it can be screenshotted and fixed
            Hive.prefs(this).edit().remove("crash").apply();
            TextView t = new TextView(this);
            t.setText("Hive " + version() + " stopped last time. Please send Claude a screenshot of this screen.\n\n"
                    + crash + "\n\n(Open Hive again to try once more.)");
            t.setTextIsSelectable(true);
            t.setTextSize(12);
            t.setPadding(32, 96, 32, 32);
            android.widget.ScrollView sv = new android.widget.ScrollView(this);
            sv.addView(t);
            setContentView(sv);
            return;
        }
        try { start(); } catch (RuntimeException e) {   // never close silently: show the error instead
            TextView t = new TextView(this);
            t.setText("Hive " + version() + " could not start. Please send Claude a screenshot.\n\n" + android.util.Log.getStackTraceString(e));
            t.setTextIsSelectable(true);
            t.setPadding(32, 96, 32, 32);
            setContentView(t);
        }
    }

    private String version() {
        try { return getPackageManager().getPackageInfo(getPackageName(), 0).versionName; }
        catch (Exception e) { return "?"; }
    }

    private void start() {
        getWindow().setStatusBarColor(Color.parseColor("#111214"));
        getWindow().setNavigationBarColor(Color.parseColor("#111214"));
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1);

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.parseColor("#111214"));
        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#111214"));
        web.setVisibility(View.INVISIBLE);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, true);
        web.addJavascriptInterface(new Bridge(), "HiveNative");
        web.setWebViewClient(new Client());
        splash = new TextView(this);
        splash.setText("🐝\n\nOpening your hive…\n\nversion " + version());
        splash.setTextColor(Color.parseColor("#A3A29C"));
        splash.setTextSize(18);
        splash.setGravity(Gravity.CENTER);
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        root.addView(splash, new FrameLayout.LayoutParams(-1, -1));
        root.setFitsSystemWindows(true);   // Android 15 draws apps edge to edge: keep clear of the status bar
        setContentView(root);
        // Only after setContentView: before it the window has no decor view and this crashed on start (Android 15).
        if (Build.VERSION.SDK_INT >= 30 && getWindow().getInsetsController() != null)
            getWindow().getInsetsController().setSystemBarsAppearance(0, WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS);
        tts = new TextToSpeech(this, st -> { if (st == TextToSpeech.SUCCESS) tts.setLanguage(Locale.getDefault()); });
        pendingAction = getIntent().getStringExtra("action");
        web.loadUrl(SPACE_PAGE);
    }

    @Override protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        if (web == null) return;
        pendingAction = i.getStringExtra("action");
        runPending();
    }

    private boolean onApp() { String u = web.getUrl(); return u != null && Uri.parse(u).getHost() != null && Uri.parse(u).getHost().endsWith(".hf.space"); }

    private void show(boolean visible) {
        web.setVisibility(visible ? View.VISIBLE : View.INVISIBLE);
        splash.setVisibility(visible ? View.GONE : View.VISIBLE);
    }

    private void runPending() {
        if (pendingAction == null || !onApp()) return;
        String js = "inbox".equals(pendingAction) ? "document.getElementById('bell')&&document.getElementById('bell').click()"
                : "document.getElementById('q')&&document.getElementById('q').focus()";
        pendingAction = null;
        ui.postDelayed(() -> web.evaluateJavascript(js, null), 600);
    }

    /** On the Space's page: find the app's own address (the frame inside it) and go straight there. */
    private void findApp(int tries) {
        web.evaluateJavascript("(function(){var f=[].slice.call(document.querySelectorAll('iframe')).map(function(x){return x.src})"
                + ".filter(function(s){return s.indexOf('.hf.space')>0});return f.length?f[0]:''})()", v -> {
            String src = v == null ? "" : v.replace("\"", "");
            if (src.startsWith("http")) web.loadUrl(src);
            else if (tries > 0) ui.postDelayed(() -> findApp(tries - 1), 500);
            else show(true);   // not found (signed out, or the page changed): show the page so the creator can act
        });
    }

    private class Client extends WebViewClient {
        @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            String host = r.getUrl().getHost() == null ? "" : r.getUrl().getHost();
            if (host.endsWith("huggingface.co") || host.endsWith(".hf.space")) return false;
            try { startActivity(new Intent(Intent.ACTION_VIEW, r.getUrl())); } catch (ActivityNotFoundException ignored) { }
            return true;   // other sites (downloads, links) open in the browser
        }

        @Override public void onPageFinished(WebView v, String url) {
            Uri u = Uri.parse(url);
            String host = u.getHost() == null ? "" : u.getHost();
            if (host.endsWith(".hf.space")) {
                show(true);
                v.evaluateJavascript("window.HIVE&&window.HIVE_RELAY&&HIVE.relayKeys(HIVE_RELAY.secret).then(function(k){HiveNative.pair(k.notify)})", null);
                runPending();
            } else if (url.startsWith(SPACE_PAGE)) {
                findApp(30);
            } else {
                show(true);    // Hugging Face sign-in (only the first time)
            }
        }
    }

    /** What the app inside can ask of the phone. */
    private class Bridge {
        @JavascriptInterface public void pair(String topic) {
            if (topic != null && topic.matches("yeh-[0-9a-f]{32}") && !topic.equals(Hive.topic(MainActivity.this))) {
                Hive.prefs(MainActivity.this).edit().putString("topic", topic).putInt("count", 0).putLong("seen", 0).apply();
                Hive.schedule(MainActivity.this);
                ui.post(() -> Hive.updateWidgets(MainActivity.this));
            }
        }
        @JavascriptInterface public void listen() {
            ui.post(() -> {
                Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                        .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                        .putExtra(RecognizerIntent.EXTRA_PROMPT, "Talk to the hive");
                try { startActivityForResult(i, SPEECH); } catch (ActivityNotFoundException ignored) { }
            });
        }
        @JavascriptInterface public void speak(String text) {
            if (tts != null) tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "hive");
        }
        @JavascriptInterface public void stopSpeaking() { if (tts != null) tts.stop(); }
    }

    @Override protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req != SPEECH || res != RESULT_OK || data == null || web == null) return;
        ArrayList<String> r = data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
        if (r == null || r.isEmpty()) return;
        web.evaluateJavascript("window.hiveHeard&&window.hiveHeard(" + JSONObject.quote(r.get(0)) + ")", null);
    }

    @Override public void onBackPressed() {
        if (web == null) { super.onBackPressed(); return; }
        if (onApp()) {
            web.evaluateJavascript("(function(){var o=document.querySelector('.sheetwrap.open');if(o){o.classList.remove('open');return 1}return 0})()",
                    v -> { if (!"1".equals(v)) MainActivity.super.onBackPressed(); });
        } else if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override protected void onDestroy() { if (tts != null) tts.shutdown(); super.onDestroy(); }
}
