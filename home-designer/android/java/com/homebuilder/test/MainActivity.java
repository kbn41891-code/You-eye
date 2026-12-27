package com.homebuilder.test;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.util.Base64;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import org.json.JSONException;
import org.json.JSONObject;
import org.json.JSONTokener;

/**
 * Two web views. The first runs the builder from files inside the app, so it works with no signal.
 * The second shows a store. Only the builder can call the app (HomeApp); store pages never can.
 */
public class MainActivity extends Activity {
  private static final String HOST = "appassets.androidplatform.net", HOME = "https://" + HOST + "/index.html";
  private static final int INK = 0xff33203b, GREEN = 0xff1f7a4d;
  private FrameLayout root;
  private WebView app, store;
  private LinearLayout shop;
  private TextView where, note;
  private Button use;
  private ProgressBar bar;
  private String grab;
  private boolean reading;
  private long lastCrash;

  @Override protected void onCreate(Bundle saved) {
    super.onCreate(saved);
    root = new FrameLayout(this);
    setContentView(root);
    try (InputStream in = getAssets().open("grab.js")) { grab = new String(all(in, 1 << 20), StandardCharsets.UTF_8); } catch (IOException e) { throw new RuntimeException(e); }
    if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0) WebView.setWebContentsDebuggingEnabled(true);
    startApp();
  }

  private void startApp() {
    app = new WebView(this);
    app.setBackgroundColor(INK);
    root.addView(app, 0, new FrameLayout.LayoutParams(-1, -1));
    WebSettings s = app.getSettings();
    s.setJavaScriptEnabled(true);
    s.setDomStorageEnabled(true);
    s.setAllowFileAccess(false);
    s.setAllowContentAccess(false);
    app.addJavascriptInterface(new Bridge(), "HomeApp");
    app.setWebChromeClient(new WebChromeClient());
    app.setWebViewClient(new WebViewClient() {
      @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest q) {
        Uri u = q.getUrl();
        if (!HOST.equals(u.getHost())) return "https".equals(u.getScheme()) || "http".equals(u.getScheme()) ? none() : null;
        String p = String.valueOf(u.getPath()).replaceFirst("^/", "");
        if (p.contains("..")) return none();
        try { return new WebResourceResponse(kind(p), "utf-8", getAssets().open("www/" + p)); } catch (IOException e) { return none(); }
      }
      // the builder never leaves its own page: a link opens the store view instead
      @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest q) { if (HOST.equals(q.getUrl().getHost())) return false; if (q.hasGesture()) openStore(q.getUrl().toString()); return true; }
      @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) { if (v != app) return true; root.removeView(app); app.destroy(); long now = System.currentTimeMillis();
        // once is bad luck. Twice in a minute would repeat forever, so stop and say so
        if (now - lastCrash < 60000) { say("This phone could not show the builder. Update Android System WebView in the Play Store, then open the app again"); finish(); return true; }
        lastCrash = now; startApp(); return true; }
    });
    app.loadUrl(HOME);
  }

  private static WebResourceResponse none() { return new WebResourceResponse("text/plain", "utf-8", 404, "Not found", null, new ByteArrayInputStream(new byte[0])); }
  private static String kind(String p) { return p.endsWith(".html") ? "text/html" : p.endsWith(".js") ? "text/javascript" : p.endsWith(".css") ? "text/css" : p.endsWith(".woff2") ? "font/woff2" : p.endsWith(".mp3") ? "audio/mpeg" : "application/octet-stream"; }
  private int dp(float v) { return Math.round(v * getResources().getDisplayMetrics().density); }
  private void say(String t) { Toast.makeText(this, t, Toast.LENGTH_LONG).show(); }

  /** What the builder's own page may ask the app to do. */
  private class Bridge {
    @JavascriptInterface public void shop(String url) { runOnUiThread(() -> openStore(url)); }
    @JavascriptInterface public void speak(String t) { runOnUiThread(() -> read(t)); }
    @JavascriptInterface public void hush() { runOnUiThread(() -> { next = null; if (voice != null) voice.stop(); }); }
    @JavascriptInterface public boolean speaking() { android.speech.tts.TextToSpeech v = voice; return next != null || v != null && v.isSpeaking(); }
    @JavascriptInterface public void cast() { runOnUiThread(() -> mirror()); }
    @JavascriptInterface public void copy(String t) { runOnUiThread(() -> clip().setPrimaryClip(ClipData.newPlainText("Home builder", t))); }
    @JavascriptInterface public String paste() { ClipData d = clip().getPrimaryClip(); return d == null || d.getItemCount() == 0 ? "" : String.valueOf(d.getItemAt(0).coerceToText(MainActivity.this)); }
    @JavascriptInterface public void share(String name, String type, String data) {
      String n = name.replaceAll("[^\\w .-]", "").trim().replaceFirst("^\\.+", ""), file = n.isEmpty() ? "estimate.html" : n;
      try (FileOutputStream o = new FileOutputStream(new File(FileShare.folder(MainActivity.this), file))) { o.write(data.getBytes(StandardCharsets.UTF_8)); } catch (IOException e) { runOnUiThread(() -> say("The file could not be made")); return; }
      Uri u = new Uri.Builder().scheme("content").authority("com.homebuilder.test.files").appendPath(file).build();
      Intent i = new Intent(Intent.ACTION_SEND).setType(type).putExtra(Intent.EXTRA_STREAM, u).putExtra(Intent.EXTRA_SUBJECT, file.replaceFirst("\\.\\w+$", "")).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
      i.setClipData(ClipData.newRawUri(file, u));
      runOnUiThread(() -> { try { startActivity(Intent.createChooser(i, "Send " + file)); } catch (ActivityNotFoundException e) { say("No app here can send files"); } });
    }
  }
  /** Opens the phone's own screen mirroring menu. Phone makers put it in different places, so try each. */
  private void mirror() {
    Intent[] ways = {new Intent("com.samsung.wfd.LAUNCH_WFD_PICKER_DLG"), new Intent("android.settings.CAST_SETTINGS"), new Intent("android.settings.WIFI_DISPLAY_SETTINGS"), new Intent(android.provider.Settings.ACTION_DISPLAY_SETTINGS)};
    for (Intent i : ways) try { startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); return; } catch (ActivityNotFoundException | SecurityException e) { /* try the next */ }
    say("Swipe down from the top of the phone and tap Cast or Smart View");
  }
  /** Reads a step out loud with the phone's own voice. It starts up the first time it is needed. */
  private volatile android.speech.tts.TextToSpeech voice;
  private volatile String next;
  private boolean ready;
  private void read(String t) {
    next = t;
    if (voice == null) voice = new android.speech.tts.TextToSpeech(this, s -> runOnUiThread(() -> { ready = s == android.speech.tts.TextToSpeech.SUCCESS; if (ready) { voice.setLanguage(java.util.Locale.US); talk(); } else { next = null; say("This phone has no reading voice. Turn one on in Settings, Text to speech"); } }));
    else if (ready) talk(); else next = null;
  }
  private void talk() { String t = next; if (t != null) voice.speak(t.length() > 3900 ? t.substring(0, 3900) : t, android.speech.tts.TextToSpeech.QUEUE_FLUSH, null, "step"); getWindow().getDecorView().postDelayed(() -> { if (t != null && t.equals(next)) next = null; }, 700); }
  private ClipboardManager clip() { return (ClipboardManager) getSystemService(CLIPBOARD_SERVICE); }

  /* ---------- the store ---------- */
  private Button button(String t, int color, View.OnClickListener f) {
    Button b = new Button(this);
    b.setText(t); b.setAllCaps(false); b.setTextSize(16); b.setTextColor(Color.WHITE); b.setMinWidth(dp(48)); b.setMinimumWidth(dp(48)); b.setMinHeight(dp(48)); b.setPadding(dp(14), 0, dp(14), 0); b.setStateListAnimator(null);
    GradientDrawable g = new GradientDrawable(); g.setColor(color); g.setCornerRadius(dp(12)); b.setBackground(g);
    b.setOnClickListener(f);
    return b;
  }

  private void openStore(String url) {
    if (url == null || !url.startsWith("https://")) { say("That link cannot be opened"); return; }
    if (shop == null) buildStore();
    shop.setVisibility(View.VISIBLE);
    note.setVisibility(View.GONE);
    store.onResume();
    store.loadUrl(url);
    store.requestFocus();
  }

  private void closeStore() {
    if (shop == null) return;
    reading = false; idle(true);
    store.stopLoading(); store.onPause();
    shop.setVisibility(View.GONE);
    app.requestFocus();
  }

  private void buildStore() {
    shop = new LinearLayout(this);
    shop.setOrientation(LinearLayout.VERTICAL); shop.setBackgroundColor(Color.WHITE); shop.setClickable(true);
    LinearLayout top = new LinearLayout(this);
    top.setBackgroundColor(INK); top.setGravity(Gravity.CENTER_VERTICAL); top.setPadding(dp(8), dp(6), dp(8), dp(6));
    where = new TextView(this);
    where.setTextColor(Color.WHITE); where.setTextSize(15); where.setSingleLine(true); where.setPadding(dp(10), 0, dp(10), 0);
    top.addView(button("Close", 0xff4d3757, v -> closeStore()));
    top.addView(where, new LinearLayout.LayoutParams(0, -2, 1));
    top.addView(button("Back", 0xff4d3757, v -> { if (store.canGoBack()) store.goBack(); else closeStore(); }));
    bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
    FrameLayout mid = new FrameLayout(this);
    makeStoreView(mid);
    note = new TextView(this);
    note.setBackgroundColor(Color.WHITE); note.setTextColor(0xff1d1a22); note.setTextSize(17); note.setGravity(Gravity.CENTER); note.setPadding(dp(28), dp(28), dp(28), dp(28)); note.setVisibility(View.GONE);
    mid.addView(note, new FrameLayout.LayoutParams(-1, -1));
    LinearLayout foot = new LinearLayout(this);
    foot.setBackgroundColor(INK); foot.setPadding(dp(12), dp(8), dp(12), dp(8));
    use = button("Use this one", GREEN, v -> take());
    use.setTextSize(18); use.setMinHeight(dp(54));
    foot.addView(use, new LinearLayout.LayoutParams(-1, -2));
    shop.addView(top, new LinearLayout.LayoutParams(-1, -2));
    shop.addView(bar, new LinearLayout.LayoutParams(-1, dp(3)));
    shop.addView(mid, new LinearLayout.LayoutParams(-1, 0, 1));
    shop.addView(foot, new LinearLayout.LayoutParams(-1, -2));
    root.addView(shop, new FrameLayout.LayoutParams(-1, -1));
  }

  private void makeStoreView(FrameLayout mid) {
    store = new WebView(this);
    mid.addView(store, 0, new FrameLayout.LayoutParams(-1, -1));
    WebSettings s = store.getSettings();
    s.setJavaScriptEnabled(true); s.setDomStorageEnabled(true); s.setUseWideViewPort(true); s.setLoadWithOverviewMode(true); s.setBuiltInZoomControls(true); s.setDisplayZoomControls(false); s.setAllowFileAccess(false); s.setAllowContentAccess(false);
    CookieManager.getInstance().setAcceptThirdPartyCookies(store, true);
    store.setWebChromeClient(new WebChromeClient() { @Override public void onProgressChanged(WebView v, int p) { bar.setProgress(p); bar.setVisibility(p < 100 ? View.VISIBLE : View.INVISIBLE); } });
    store.setWebViewClient(new WebViewClient() {
      // stores try to jump to their own app or to a phone number: stay on the web page
      @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest q) {
        String c = String.valueOf(q.getUrl().getScheme());
        if (c.equals("https")) return false;
        if (c.equals("http") && q.isForMainFrame()) v.loadUrl(q.getUrl().buildUpon().scheme("https").build().toString());
        return true;
      }
      @Override public void onPageStarted(WebView v, String u, Bitmap i) { note.setVisibility(View.GONE); name(u); }
      @Override public void doUpdateVisitedHistory(WebView v, String u, boolean r) { name(u); }
      @Override public void onReceivedError(WebView v, WebResourceRequest q, WebResourceError e) { if (q.isForMainFrame() && e.getErrorCode() != ERROR_UNKNOWN) { note.setText("This store did not open.\n\nCheck your internet, or tap Close and try another store."); note.setVisibility(View.VISIBLE); } }
      @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) { mid.removeView(store); store.destroy(); makeStoreView(mid); closeStore(); say("The store page used too much memory and closed"); return true; }
    });
  }
  private void name(String u) { String h = Uri.parse(u).getHost(); where.setText(h == null ? "" : h.replaceFirst("^(www|m)\\.", "")); }
  private void idle(boolean on) { if (use != null) { use.setEnabled(on); use.setText(on ? "Use this one" : "Reading it…"); } }

  /** Reads the product on screen, gets its picture, and hands both to the builder. */
  private void take() {
    if (reading) return;
    reading = true; idle(false);
    final WebView from = store;
    from.evaluateJavascript(grab, t -> {
      if (!reading) return;
      JSONObject r = null;
      try { Object o = new JSONTokener(String.valueOf(t)).nextValue(); if (o instanceof String && ((String) o).length() < 20000) r = new JSONObject((String) o); } catch (JSONException e) { /* handled below */ }
      if (r == null || !r.optBoolean("ok")) { reading = false; idle(true); say(r == null ? "That page could not be read. You can type the details in" : r.optString("why", "Open one product first")); return; }
      final JSONObject got = r;
      final String agent = from.getSettings().getUserAgentString();
      new Thread(() -> {
        picture(got, agent);
        runOnUiThread(() -> { if (!reading) return; closeStore(); app.evaluateJavascript("window.fromStore(" + JSONObject.quote(got.toString()).replace("\u2028", " ").replace("\u2029", " ") + ")", null); });
      }).start();
    });
  }

  /** A small copy of the product picture, kept in the build so it still shows with no signal. */
  private static void picture(JSONObject r, String agent) {
    HttpURLConnection c = null;
    try {
      String u = r.optString("img");
      if (!u.startsWith("https://")) return;
      c = (HttpURLConnection) new URL(u).openConnection();
      c.setConnectTimeout(5000); c.setReadTimeout(5000); c.setRequestProperty("User-Agent", agent);
      byte[] d; try (InputStream in = c.getInputStream()) { d = all(in, 8 << 20); }
      BitmapFactory.Options o = new BitmapFactory.Options(); o.inJustDecodeBounds = true; BitmapFactory.decodeByteArray(d, 0, d.length, o);
      if (o.outWidth <= 0) return;
      o.inJustDecodeBounds = false; o.inSampleSize = Math.max(1, Integer.highestOneBit(Math.max(1, Math.max(o.outWidth, o.outHeight) / 192)));
      Bitmap b = BitmapFactory.decodeByteArray(d, 0, d.length, o); if (b == null) return;
      int n = 192; float k = Math.min(n / (float) b.getWidth(), n / (float) b.getHeight()), w = b.getWidth() * k, h = b.getHeight() * k;
      Bitmap p = Bitmap.createBitmap(n, n, Bitmap.Config.ARGB_8888); Canvas v = new Canvas(p); v.drawColor(Color.WHITE); v.drawBitmap(b, null, new RectF((n - w) / 2, (n - h) / 2, (n + w) / 2, (n + h) / 2), new Paint(Paint.FILTER_BITMAP_FLAG));
      ByteArrayOutputStream out = new ByteArrayOutputStream(); p.compress(Bitmap.CompressFormat.JPEG, 72, out);
      r.put("pic", "data:image/jpeg;base64," + Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP));
      long a = 0, g = 0, e = 0; int m = 0;
      for (int x = n / 4; x < n * 3 / 4; x += 2) for (int y = n / 4; y < n * 3 / 4; y += 2) { int q = p.getPixel(x, y); int R = Color.red(q), G = Color.green(q), B = Color.blue(q); if (Math.min(R, Math.min(G, B)) > 238) continue; a += R; g += G; e += B; m++; }
      r.put("col", m > 200 ? String.format("#%02x%02x%02x", a / m, g / m, e / m) : "#f2f2ee");
    } catch (IOException | JSONException | RuntimeException e) { /* the product still works without its picture */ } finally { if (c != null) c.disconnect(); }
  }

  private static byte[] all(InputStream in, int most) throws IOException {
    ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] b = new byte[16384]; int n;
    while ((n = in.read(b)) > 0) { o.write(b, 0, n); if (o.size() > most) throw new IOException("too big"); }
    return o.toByteArray();
  }

  @Override public void onBackPressed() {
    if (shop != null && shop.getVisibility() == View.VISIBLE) { if (store.canGoBack()) store.goBack(); else closeStore(); return; }
    app.evaluateJavascript("!!(window.appBack&&window.appBack())", r -> { if (!"true".equals(r)) moveTaskToBack(true); });
  }
  @Override protected void onPause() { super.onPause(); next = null; if (voice != null) voice.stop(); app.onPause(); if (store != null) store.onPause(); CookieManager.getInstance().flush(); }
  @Override protected void onResume() { super.onResume(); app.onResume(); if (store != null && shop.getVisibility() == View.VISIBLE) store.onResume(); }
  @Override protected void onDestroy() { if (voice != null) voice.shutdown(); if (store != null) store.destroy(); app.destroy(); super.onDestroy(); }
}
