package com.youeye.deck;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** The X-Ray of a web page: its HTML source, the scripts and styles it loads, and what it is built with.
 *  Only what any browser downloads for the page; no login, no cookies. */
final class WebXray {
    private WebXray() {}

    static final String[][] SIGNS = {
            {"__NEXT_DATA__", "Next.js (React)"}, {"data-reactroot", "React"}, {"react-dom", "React"}, {"__NUXT__", "Nuxt (Vue)"},
            {"vue.", "Vue"}, {"ng-version", "Angular"}, {"wp-content", "WordPress"}, {"jquery", "jQuery"},
            {"cdn.shopify.com", "Shopify"}, {"squarespace", "Squarespace"}, {"wix.com", "Wix"}, {"gatsby", "Gatsby"},
            {"svelte", "Svelte"}, {"bootstrap", "Bootstrap"}, {"tailwind", "Tailwind CSS"}, {"googletagmanager", "Google Tag Manager"},
            {"google-analytics", "Google Analytics"}, {"gtag(", "Google Analytics"}, {"connect.facebook.net", "Facebook Pixel"},
            {"hotjar", "Hotjar"}, {"stripe.com", "Stripe"}, {"recaptcha", "Google reCAPTCHA"}, {"cloudflare", "Cloudflare"},
    };

    static JSONObject fetch(String url) throws Exception {
        if (!url.startsWith("http://") && !url.startsWith("https://")) url = "https://" + url;
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setInstanceFollowRedirects(true);
        c.setConnectTimeout(15000);
        c.setReadTimeout(20000);
        c.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 16) CommandDeck/1 (X-Ray)");
        int code = c.getResponseCode();
        InputStream in = code >= 400 ? c.getErrorStream() : c.getInputStream();
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        if (in != null) {
            byte[] b = new byte[16384];
            int n, total = 0;
            while ((n = in.read(b)) > 0 && total < 5_000_000) { o.write(b, 0, n); total += n; }
            in.close();
        }
        String html = o.toString("UTF-8");
        JSONObject r = new JSONObject();
        r.put("time", Deck.now());
        r.put("source", "web page");
        r.put("url", url);
        r.put("final_url", c.getURL().toString());
        r.put("http_status", code);
        JSONObject h = new JSONObject();
        for (Map.Entry<String, List<String>> e : c.getHeaderFields().entrySet()) {
            if (e.getKey() == null) continue;
            String k = e.getKey().toLowerCase();
            if (k.equals("server") || k.equals("x-powered-by") || k.equals("content-type") || k.startsWith("content-security")
                    || k.equals("strict-transport-security") || k.equals("via") || k.startsWith("cf-") || k.startsWith("x-"))
                h.put(e.getKey(), String.join(", ", e.getValue()));
        }
        r.put("headers", h);
        r.put("title", first(html, "<title[^>]*>(.*?)</title>"));
        r.put("generator", first(html, "<meta[^>]+name=[\"']generator[\"'][^>]+content=[\"']([^\"']+)"));
        r.put("scripts", all(html, "<script[^>]+src=[\"']([^\"']+)"));
        r.put("stylesheets", all(html, "<link[^>]+rel=[\"']stylesheet[\"'][^>]*href=[\"']([^\"']+)"));
        r.put("inline_scripts", count(html, "<script(?![^>]*src=)[^>]*>"));
        r.put("forms", count(html, "<form"));
        r.put("iframes", all(html, "<iframe[^>]+src=[\"']([^\"']+)"));
        JSONArray built = new JSONArray();
        String low = html.toLowerCase() + " " + h.toString().toLowerCase();
        for (String[] s : SIGNS) if (low.contains(s[0].toLowerCase()) && !built.toString().contains(s[1])) built.put(s[1]);
        r.put("built_with", built);
        r.put("html_bytes", html.length());
        r.put("html", html);
        return r;
    }

    private static String first(String s, String rx) {
        Matcher m = Pattern.compile(rx, Pattern.CASE_INSENSITIVE | Pattern.DOTALL).matcher(s);
        return m.find() ? m.group(1).trim() : "";
    }

    private static JSONArray all(String s, String rx) {
        JSONArray a = new JSONArray();
        Matcher m = Pattern.compile(rx, Pattern.CASE_INSENSITIVE).matcher(s);
        while (m.find() && a.length() < 200) a.put(m.group(1));
        return a;
    }

    private static int count(String s, String rx) {
        Matcher m = Pattern.compile(rx, Pattern.CASE_INSENSITIVE).matcher(s);
        int n = 0;
        while (m.find()) n++;
        return n;
    }

    static String text(JSONObject r) {
        StringBuilder s = new StringBuilder();
        s.append("X-RAY of web page: ").append(r.optString("title")).append('\n').append(r.optString("final_url"))
         .append("\nHTTP ").append(r.optInt("http_status")).append(" · ").append(r.optInt("html_bytes")).append(" characters of HTML\n");
        if (!r.optString("generator").isEmpty()) s.append("Generator: ").append(r.optString("generator")).append('\n');
        JSONArray b = r.optJSONArray("built_with");
        s.append("\nBuilt with (").append(b.length()).append("):\n");
        for (int i = 0; i < b.length(); i++) s.append("  ").append(b.optString(i)).append('\n');
        JSONObject h = r.optJSONObject("headers");
        s.append("\nServer headers:\n");
        java.util.Iterator<String> it = h.keys();
        while (it.hasNext()) { String k = it.next(); s.append("  ").append(k).append(": ").append(h.optString(k)).append('\n'); }
        JSONArray sc = r.optJSONArray("scripts");
        s.append("\nScripts loaded (").append(sc.length()).append(") + ").append(r.optInt("inline_scripts")).append(" inline:\n");
        for (int i = 0; i < Math.min(60, sc.length()); i++) s.append("  ").append(sc.optString(i)).append('\n');
        JSONArray st = r.optJSONArray("stylesheets");
        s.append("\nStylesheets (").append(st.length()).append("):\n");
        for (int i = 0; i < Math.min(30, st.length()); i++) s.append("  ").append(st.optString(i)).append('\n');
        s.append("\nForms: ").append(r.optInt("forms")).append(" · Embedded frames: ").append(r.optJSONArray("iframes").length()).append('\n');
        s.append("\nThe full HTML source is in the saved report (Save report).\n");
        return s.toString();
    }
}
