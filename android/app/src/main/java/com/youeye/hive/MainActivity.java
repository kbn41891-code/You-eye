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
    private static final int SPEECH = 7, CAMERA = 8, PICK = 9;
    private String pendingImage;    // a photo waiting for the app to finish loading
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
        String exit = lastBadExit();
        if (exit != null) {   // Android says the app froze or crashed last time: show its own report once
            TextView t = new TextView(this);
            t.setText("Hive " + version() + " froze or stopped last time. Please send Claude a screenshot of this screen.\n\n"
                    + exit + "\n\n(Open Hive again to try once more.)");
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

    /** Android 11+ keeps the reason the app last ended. Report a freeze (ANR) or crash not yet shown. */
    private String lastBadExit() {
        if (Build.VERSION.SDK_INT < 30) return null;
        try {
            android.app.ActivityManager am = getSystemService(android.app.ActivityManager.class);
            java.util.List<android.app.ApplicationExitInfo> l = am.getHistoricalProcessExitReasons(null, 0, 1);
            if (l.isEmpty()) return null;
            android.app.ApplicationExitInfo x = l.get(0);
            int r = x.getReason();
            if (r != android.app.ApplicationExitInfo.REASON_ANR && r != android.app.ApplicationExitInfo.REASON_CRASH
                    && r != android.app.ApplicationExitInfo.REASON_CRASH_NATIVE) return null;
            if (x.getTimestamp() <= Hive.prefs(this).getLong("exitShown", 0)) return null;
            Hive.prefs(this).edit().putLong("exitShown", x.getTimestamp()).apply();
            StringBuilder b = new StringBuilder();
            b.append(r == android.app.ApplicationExitInfo.REASON_ANR ? "FROZE (not responding)" : "CRASHED")
             .append("\nAndroid ").append(Build.VERSION.RELEASE).append(" (API ").append(Build.VERSION.SDK_INT).append("), ")
             .append(Build.MODEL).append("\n").append(x.getDescription()).append("\n");
            try (java.io.InputStream in = x.getTraceInputStream()) {
                if (in != null) {
                    java.io.BufferedReader rd = new java.io.BufferedReader(new java.io.InputStreamReader(in));
                    boolean main = false; int n = 0;
                    for (String line; (line = rd.readLine()) != null && n < 60; ) {
                        if (line.startsWith("\"main\"")) main = true;
                        else if (main && line.trim().isEmpty()) break;
                        if (main) { b.append(line).append("\n"); n++; }
                    }
                }
            }
            return b.toString();
        } catch (Exception e) { return null; }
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
        splash = new TextView(this);
        splash.setText("🐝\n\nOpening your hive…\n\nversion " + version());
        splash.setTextColor(Color.parseColor("#A3A29C"));
        splash.setTextSize(18);
        splash.setGravity(Gravity.CENTER);
        root.addView(splash, new FrameLayout.LayoutParams(-1, -1));
        root.setFitsSystemWindows(true);   // Android 15 draws apps edge to edge: keep clear of the status bar
        setContentView(root);
        // Only after setContentView: before it the window has no decor view and this crashed on start (Android 15).
        if (Build.VERSION.SDK_INT >= 30 && getWindow().getInsetsController() != null)
            getWindow().getInsetsController().setSystemBarsAppearance(0, WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS);
        pendingAction = getIntent().getStringExtra("action");
        // Keep the 30-minute check scheduled (the same call the widget makes; it crashed 1.8 on Android 16).
        // Running it on every start also means the phone test covers it.
        if (Hive.topic(this) != null || !Hive.prefs(this).getBoolean("scheduledOnce", false)) {
            Hive.schedule(this);
            Hive.prefs(this).edit().putBoolean("scheduledOnce", true).apply();
        }
        startNativeAction();
        // The web view is heavy to start: do it after the splash has been drawn, so the screen never looks frozen.
        ui.postDelayed(() -> {
            try { startWeb(root); } catch (RuntimeException e) {
                splash.setText("Hive " + version() + " could not open the web view. Please send Claude a screenshot.\n\n"
                        + android.util.Log.getStackTraceString(e));
                splash.setTextSize(12);
                splash.setGravity(Gravity.START);
            }
        }, 150);
    }

    private void startWeb(FrameLayout root) {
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
        // Without this, the page's "Approve anyway?" and other questions are silently answered "no" (1.12 bug:
        // Approve did nothing). The default client shows them; it still refuses any camera or mic request.
        web.setWebChromeClient(new android.webkit.WebChromeClient());
        root.addView(web, 0, new FrameLayout.LayoutParams(-1, -1));
        web.loadUrl(SPACE_PAGE);
        // Read-aloud is optional: start it later so it never slows the first screen.
        ui.postDelayed(() -> { try {
            tts = new TextToSpeech(this, st -> {
                if (st != TextToSpeech.SUCCESS || tts == null) return;
                tts.setLanguage(Locale.getDefault());
                applyVoice(Hive.prefs(this).getString("ttsVoice", ""));   // the voice chosen in the app's voice box
                // Tell the app when reading aloud has finished (talk mode then listens again).
                tts.setOnUtteranceProgressListener(new android.speech.tts.UtteranceProgressListener() {
                    private void tell(String ev, String id, int at) {
                        ui.post(() -> { if (web != null) web.evaluateJavascript("window.hiveTts&&window.hiveTts(" + JSONObject.quote(ev) + ","
                                + JSONObject.quote(id) + "," + at + ")", null); });
                    }
                    @Override public void onStart(String id) { tell("start", id, 0); }
                    @Override public void onRangeStart(String id, int start, int end, int frame) { tell("range", id, start); }
                    @Override public void onDone(String id) {
                        tell("done", id, 0);
                        if ("hive".equals(id) || id.endsWith(":end"))
                            ui.post(() -> { if (web != null) web.evaluateJavascript("window.hiveSpoke&&window.hiveSpoke()", null); });
                    }
                    @Override public void onError(String id) { onDone(id); }
                });
            });
        } catch (RuntimeException ignored) { } }, 3000);
    }

    @Override protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        pendingAction = i.getStringExtra("action");
        startNativeAction();
        if (web == null) return;   // still starting: the page load will run it
        runPending();
    }

    private boolean onApp() { String u = web.getUrl(); return u != null && Uri.parse(u).getHost() != null && Uri.parse(u).getHost().endsWith(".hf.space"); }

    private void show(boolean visible) {
        web.setVisibility(visible ? View.VISIBLE : View.INVISIBLE);
        splash.setVisibility(visible ? View.GONE : View.VISIBLE);
    }

    /** The camera and photo keys open the phone's own camera app or photo picker straight away. */
    private void startNativeAction() {
        if ("camera".equals(pendingAction)) { pendingAction = null; askCamera(); }
        else if ("photo".equals(pendingAction)) { pendingAction = null; pickPhoto(); }
    }

    /** Creator, 2026-12-11: always ask before the camera opens or the microphone starts listening. */
    private void ask(String title, String text, String yes, Runnable go) {
        new android.app.AlertDialog.Builder(this).setTitle(title).setMessage(text)
                .setPositiveButton(yes, (d, w) -> go.run()).setNegativeButton("Not now", (d, w) -> cancelListen())
                .setOnCancelListener(d -> cancelListen()).show();
    }

    private void cancelListen() { if (web != null) web.evaluateJavascript("window.hiveHeard&&window.hiveHeard('')", null); }

    private void askCamera() {
        ask("Use the camera?", "The phone's camera app will open so you can take one photo for the hive.", "Open camera",
                this::takePhoto);
    }

    private void askMic() {
        ask("Use the microphone?", "The phone's voice typing will listen until you stop talking, then send what you said to the hive.",
                "Start listening", this::listenNow);
    }

    private void listenNow() {
        Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_PROMPT, "Talk to the hive");
        try { startActivityForResult(i, SPEECH); } catch (ActivityNotFoundException ignored) { }
    }

    private boolean micAllowedForTalk;   // in talk mode, ask once when it starts, not before every turn

    private void takePhoto() {
        Intent i = new Intent(android.provider.MediaStore.ACTION_IMAGE_CAPTURE)
                .putExtra(android.provider.MediaStore.EXTRA_OUTPUT, ShotProvider.SHOT)
                .addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
        i.setClipData(android.content.ClipData.newRawUri("", ShotProvider.SHOT));
        try { startActivityForResult(i, CAMERA); } catch (ActivityNotFoundException e) { toast("No camera app found"); }
    }

    private void pickPhoto() {
        Intent i = Build.VERSION.SDK_INT >= 33 ? new Intent(android.provider.MediaStore.ACTION_PICK_IMAGES)
                : new Intent(Intent.ACTION_GET_CONTENT).setType("image/*").addCategory(Intent.CATEGORY_OPENABLE);
        try { startActivityForResult(i, PICK); } catch (ActivityNotFoundException e) { toast("No photo picker found"); }
    }

    private void toast(String t) { android.widget.Toast.makeText(this, t, android.widget.Toast.LENGTH_LONG).show(); }

    /** Shrink the photo (longest side 1280 px, upright) and hand it to the app as a data URL. */
    private void deliverPhoto(Uri uri) {
        new Thread(() -> {
            String url = null;
            try {
                android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
                o.inJustDecodeBounds = true;
                try (java.io.InputStream in = getContentResolver().openInputStream(uri)) { android.graphics.BitmapFactory.decodeStream(in, null, o); }
                int sample = 1;
                while (Math.max(o.outWidth, o.outHeight) / (sample * 2) >= 1280) sample *= 2;
                android.graphics.BitmapFactory.Options d = new android.graphics.BitmapFactory.Options();
                d.inSampleSize = sample;
                android.graphics.Bitmap bm;
                try (java.io.InputStream in = getContentResolver().openInputStream(uri)) { bm = android.graphics.BitmapFactory.decodeStream(in, null, d); }
                if (bm == null) throw new java.io.IOException("not a picture");
                int rot = 0;
                try (java.io.InputStream in = getContentResolver().openInputStream(uri)) {
                    int ori = new android.media.ExifInterface(in).getAttributeInt(android.media.ExifInterface.TAG_ORIENTATION, 1);
                    rot = ori == 6 ? 90 : ori == 3 ? 180 : ori == 8 ? 270 : 0;
                } catch (Exception ignored) { }
                float scale = Math.min(1f, 1280f / Math.max(bm.getWidth(), bm.getHeight()));
                android.graphics.Matrix mx = new android.graphics.Matrix();
                mx.postScale(scale, scale);
                mx.postRotate(rot);
                android.graphics.Bitmap out = android.graphics.Bitmap.createBitmap(bm, 0, 0, bm.getWidth(), bm.getHeight(), mx, true);
                java.io.ByteArrayOutputStream b = new java.io.ByteArrayOutputStream();
                out.compress(android.graphics.Bitmap.CompressFormat.JPEG, 82, b);
                url = "data:image/jpeg;base64," + android.util.Base64.encodeToString(b.toByteArray(), android.util.Base64.NO_WRAP);
            } catch (Exception e) {
                ui.post(() -> toast("Could not read that photo"));
            }
            ShotProvider.file(this).delete();
            final String u = url;
            if (u != null) ui.post(() -> { pendingImage = u; runPending(); });
        }).start();
    }

    private void runPending() {
        if (web == null || !onApp()) return;
        if (pendingImage != null) {
            String js = "window.hiveImage&&window.hiveImage(" + JSONObject.quote(pendingImage) + ")";
            pendingImage = null;
            ui.postDelayed(() -> web.evaluateJavascript(js, null), 600);
        }
        if (pendingAction == null) return;
        String js = "window.hiveAction&&window.hiveAction(" + JSONObject.quote(pendingAction) + ")";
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
            else web.evaluateJavascript("document.title", t -> {
                // The Space is private: signed out, Hugging Face answers 404. Go to its sign-in page, then come back.
                if (t != null && t.contains("404")) web.loadUrl("https://huggingface.co/login?next=" + Uri.encode("/spaces/Kory9366/youeye-hive"));
                else show(true);   // the page changed: show it so the creator can act
            });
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
                findApp(20);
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
        /** Every new use of the microphone asks first. */
        @JavascriptInterface public void listen() { ui.post(() -> { micAllowedForTalk = false; askMic(); }); }
        /** Talk mode: asked once when it starts (talkStart), then listens again after each answer until it ends. */
        @JavascriptInterface public void talkStart() {
            ui.post(() -> ask("Use the microphone?", "Talk mode: the phone's voice typing listens, the hive answers aloud, then it listens again. Say nothing to stop.",
                    "Start talking", () -> { micAllowedForTalk = true; listenNow(); }));
        }
        @JavascriptInterface public void talkAgain() { ui.post(() -> { if (micAllowedForTalk) listenNow(); }); }
        @JavascriptInterface public void talkEnd() { micAllowedForTalk = false; }
        /** The app knows the exact counts the moment it loads the inbox: put them on the widget at once. */
        @JavascriptInterface public void counts(int red, int yellow, int green, int blue) {
            Hive.prefs(MainActivity.this).edit().putInt("count", red).putInt("yellow", yellow).putInt("green", green)
                    .putInt("blue", blue).putLong("checked", System.currentTimeMillis()).putString("error", null).apply();
            ui.post(() -> Hive.updateWidgets(MainActivity.this));
        }
        /** This app's version, so the page can tell whether a newer one is out. */
        @JavascriptInterface public String version() { return MainActivity.this.version(); }
        /** The page saw a newer app version: show the widget's update bubble too. */
        @JavascriptInterface public void appUpdate(int build) {
            Hive.newest(MainActivity.this, build);
            ui.post(() -> Hive.updateWidgets(MainActivity.this));
        }
        /** Download the newest app in the phone's browser (fixed address; Android then asks you to install it). */
        @JavascriptInterface public void download() {
            ui.post(() -> { try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(Hive.DOWNLOAD))); }
                            catch (ActivityNotFoundException e) { toast("No browser found"); } });
        }
        /** Share text through the phone's own share sheet (messages, email, social apps): the creator picks where. */
        @JavascriptInterface public void share(String text) {
            ui.post(() -> { try { startActivity(Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain")
                    .putExtra(Intent.EXTRA_TEXT, text), "Share your invites")); } catch (ActivityNotFoundException e) { toast("Nothing to share with"); } });
        }
        /** The answer is ready and the app is in the background: tell the creator with a notice on this phone. */
        @JavascriptInterface public void done(String question) {
            try { Hive.notifyAnswer(MainActivity.this, question); } catch (RuntimeException ignored) { }
        }
        /** How many resources are running low (the orange pop-up). */
        @JavascriptInterface public void low(int orange) {
            Hive.prefs(MainActivity.this).edit().putInt("orange", orange).apply();
            ui.post(() -> Hive.updateWidgets(MainActivity.this));
        }
        @JavascriptInterface public void camera() { ui.post(MainActivity.this::askCamera); }
        @JavascriptInterface public void photo() { ui.post(MainActivity.this::pickPhoto); }
        @JavascriptInterface public void speak(String text) {
            if (tts != null) tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "hive");
        }
        @JavascriptInterface public void stopSpeaking() { if (tts != null) tts.stop(); }
        /** Every read-aloud voice this phone has, for the app's voice box: [{name, locale, quality, network}]. */
        @JavascriptInterface public String voices() {
            org.json.JSONArray out = new org.json.JSONArray();
            try {
                java.util.Set<android.speech.tts.Voice> vs = tts == null ? null : tts.getVoices();
                if (vs != null) for (android.speech.tts.Voice v : vs) {
                    if (v == null || v.getFeatures() != null && v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)) continue;
                    JSONObject o = new JSONObject();
                    o.put("name", v.getName());
                    o.put("locale", v.getLocale() == null ? "" : v.getLocale().toLanguageTag());
                    o.put("quality", v.getQuality());
                    o.put("network", v.isNetworkConnectionRequired());
                    out.put(o);
                }
            } catch (Exception ignored) { }
            return out.toString();
        }
        /** The voice chosen in the app ("" = the phone's default); kept for next time. */
        @JavascriptInterface public void setVoice(String name) {
            String n = name == null ? "" : name;
            Hive.prefs(MainActivity.this).edit().putString("ttsVoice", n).apply();
            ui.post(() -> applyVoice(n));
        }
        @JavascriptInterface public String voice() { return Hive.prefs(MainActivity.this).getString("ttsVoice", ""); }
        /** Read-aloud player: one part at a time, so it can pause, resume and jump; progress goes back to the app. */
        @JavascriptInterface public void speakPart(String text, String id, boolean first) {
            if (tts != null) tts.speak(text, first ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD, null, id);
        }
    }

    /** Use the named phone voice for reading aloud; an unknown or empty name means the phone's default voice. */
    private void applyVoice(String name) {
        if (tts == null) return;
        try {
            if (name != null && !name.isEmpty() && tts.getVoices() != null)
                for (android.speech.tts.Voice v : tts.getVoices())
                    if (v != null && name.equals(v.getName())) { tts.setVoice(v); return; }
            android.speech.tts.Voice d = tts.getDefaultVoice();
            if (d != null) tts.setVoice(d); else tts.setLanguage(Locale.getDefault());
        } catch (RuntimeException ignored) { }
    }

    @Override protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == CAMERA) { if (res == RESULT_OK && ShotProvider.file(this).length() > 0) deliverPhoto(ShotProvider.SHOT); return; }
        if (req == PICK) { if (res == RESULT_OK && data != null && data.getData() != null) deliverPhoto(data.getData()); return; }
        if (req != SPEECH || web == null) return;
        if (res != RESULT_OK || data == null) {   // nothing heard: let talk mode stop
            web.evaluateJavascript("window.hiveHeard&&window.hiveHeard('')", null); return;
        }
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

    /** Save the Hugging Face sign-in to storage now, so it is still there next time (no signing in again). */
    @Override protected void onPause() { super.onPause(); CookieManager.getInstance().flush(); }

    @Override protected void onDestroy() { if (tts != null) tts.shutdown(); super.onDestroy(); }
}
