package com.youeye.deck;

import android.content.Context;
import android.content.pm.ActivityInfo;
import android.content.pm.ApplicationInfo;
import android.content.pm.ComponentInfo;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** The X-Ray of an app: how it is built, read from Android and from its APK file. Nothing is changed or sent anywhere. */
final class AppXray {
    private AppXray() {}

    /** Code packages that identify well-known tools and companies. */
    static final String[][] KNOWN = {
            {"io.flutter", "Flutter (Google UI toolkit)"}, {"com.facebook.react", "React Native"},
            {"com.unity3d", "Unity game engine"}, {"org.godotengine", "Godot game engine"}, {"com.epicgames", "Unreal Engine"},
            {"mono.android", "Xamarin / .NET"}, {"org.apache.cordova", "Cordova (web app in a wrapper)"},
            {"com.getcapacitor", "Capacitor (web app in a wrapper)"}, {"kotlin", "Kotlin language"},
            {"kotlinx.coroutines", "Kotlin coroutines"}, {"androidx.compose", "Jetpack Compose (Android UI)"},
            {"com.google.firebase", "Google Firebase"}, {"com.google.android.gms.ads", "Google Mobile Ads"},
            {"com.google.android.gms", "Google Play services"}, {"com.google.android.play", "Google Play libraries"},
            {"com.facebook", "Facebook / Meta SDK"}, {"com.appsflyer", "AppsFlyer (marketing analytics)"},
            {"com.adjust", "Adjust (marketing analytics)"}, {"com.amplitude", "Amplitude (analytics)"},
            {"com.mixpanel", "Mixpanel (analytics)"}, {"io.sentry", "Sentry (crash reports)"},
            {"com.bugsnag", "Bugsnag (crash reports)"}, {"com.applovin", "AppLovin (ads)"},
            {"com.ironsource", "ironSource (ads)"}, {"com.unity3d.ads", "Unity Ads"}, {"com.onesignal", "OneSignal (notifications)"},
            {"com.stripe", "Stripe (payments)"}, {"com.paypal", "PayPal"}, {"okhttp3", "OkHttp (networking)"},
            {"retrofit2", "Retrofit (networking)"}, {"com.squareup.picasso", "Picasso (images)"},
            {"com.bumptech.glide", "Glide (images)"}, {"io.reactivex", "RxJava"}, {"com.google.gson", "Gson (JSON)"},
            {"com.squareup.moshi", "Moshi (JSON)"}, {"dagger", "Dagger (dependency injection)"},
            {"io.realm", "Realm (database)"}, {"net.sqlcipher", "SQLCipher (encrypted database)"},
            {"org.chromium", "Chromium web engine"}, {"com.tencent", "Tencent SDK"}, {"com.huawei", "Huawei SDK"},
            {"com.microsoft", "Microsoft SDK"}, {"com.amazon", "Amazon SDK"}, {"com.twitter", "Twitter / X SDK"},
            {"com.snapchat", "Snap SDK"}, {"com.tiktok", "TikTok SDK"}, {"com.bytedance", "ByteDance SDK"},
            {"io.branch", "Branch (deep links)"}, {"com.revenuecat", "RevenueCat (subscriptions)"},
            {"com.google.mlkit", "Google ML Kit"}, {"org.tensorflow", "TensorFlow Lite"}, {"com.google.ar", "ARCore"},
    };
    static final String[][] NATIVE = {
            {"libflutter.so", "Flutter engine"}, {"libreactnativejni.so", "React Native engine"}, {"libhermes.so", "Hermes JavaScript engine"},
            {"libunity.so", "Unity engine"}, {"libil2cpp.so", "Unity IL2CPP code"}, {"libUE4.so", "Unreal Engine"},
            {"libmonodroid.so", "Xamarin / .NET"}, {"libgodot_android.so", "Godot engine"}, {"libsqlcipher.so", "SQLCipher"},
            {"libtensorflowlite_jni.so", "TensorFlow Lite"}, {"libchrome.so", "Chromium"}, {"libwebviewchromium.so", "WebView"},
    };

    static JSONObject installed(Context c, String pkg) throws Exception {
        PackageManager pm = c.getPackageManager();
        int flags = PackageManager.GET_PERMISSIONS | PackageManager.GET_ACTIVITIES | PackageManager.GET_SERVICES
                | PackageManager.GET_RECEIVERS | PackageManager.GET_PROVIDERS | PackageManager.GET_SIGNING_CERTIFICATES
                | PackageManager.GET_META_DATA;
        PackageInfo pi = pm.getPackageInfo(pkg, flags);
        JSONObject r = describe(c, pi, new File(pi.applicationInfo.sourceDir));
        r.put("source", "installed app");
        r.put("installer", safeInstaller(pm, pkg));
        r.put("first_installed", Deck.iso(pi.firstInstallTime));
        r.put("last_updated", Deck.iso(pi.lastUpdateTime));
        if (pi.applicationInfo.splitSourceDirs != null) r.put("split_apks", pi.applicationInfo.splitSourceDirs.length);
        r.put("system_app", (pi.applicationInfo.flags & ApplicationInfo.FLAG_SYSTEM) != 0);
        return r;
    }

    static JSONObject apkFile(Context c, File apk, String shownName) throws Exception {
        PackageManager pm = c.getPackageManager();
        int flags = PackageManager.GET_PERMISSIONS | PackageManager.GET_ACTIVITIES | PackageManager.GET_SERVICES
                | PackageManager.GET_RECEIVERS | PackageManager.GET_PROVIDERS | PackageManager.GET_SIGNING_CERTIFICATES;
        PackageInfo pi = pm.getPackageArchiveInfo(apk.getPath(), flags);
        if (pi == null) throw new IllegalArgumentException("this file is not a readable APK");
        pi.applicationInfo.sourceDir = apk.getPath();
        pi.applicationInfo.publicSourceDir = apk.getPath();
        JSONObject r = describe(c, pi, apk);
        r.put("source", "APK file: " + shownName);
        return r;
    }

    private static String safeInstaller(PackageManager pm, String pkg) {
        try {
            String s = android.os.Build.VERSION.SDK_INT >= 30 ? pm.getInstallSourceInfo(pkg).getInstallingPackageName()
                    : pm.getInstallerPackageName(pkg);
            if (s == null) return "unknown (sideloaded or preinstalled)";
            if (s.equals("com.android.vending")) return "Google Play Store";
            return s;
        } catch (Exception e) { return "unknown"; }
    }

    private static JSONObject describe(Context c, PackageInfo pi, File apk) throws Exception {
        PackageManager pm = c.getPackageManager();
        JSONObject r = new JSONObject();
        ApplicationInfo ai = pi.applicationInfo;
        String label;
        try { label = String.valueOf(ai.loadLabel(pm)); } catch (Exception e) { label = pi.packageName; }
        r.put("time", Deck.now());
        r.put("app", label);
        r.put("package", pi.packageName);
        r.put("version", pi.versionName + " (" + pi.getLongVersionCode() + ")");
        r.put("min_android_sdk", ai.minSdkVersion);
        r.put("target_android_sdk", ai.targetSdkVersion);

        JSONArray perms = new JSONArray();
        if (pi.requestedPermissions != null) {
            for (int i = 0; i < pi.requestedPermissions.length; i++) {
                String p = pi.requestedPermissions[i];
                boolean granted = pi.requestedPermissionsFlags != null
                        && (pi.requestedPermissionsFlags[i] & PackageInfo.REQUESTED_PERMISSION_GRANTED) != 0;
                perms.put(p.replace("android.permission.", "") + (granted ? " (granted)" : ""));
            }
        }
        r.put("permissions", perms);
        r.put("screens", names(pi.activities, pi.packageName));
        r.put("background_services", names(pi.services, pi.packageName));
        r.put("event_receivers", names(pi.receivers, pi.packageName));
        r.put("data_providers", names(pi.providers, pi.packageName));

        try {
            Signature[] sigs = pi.signingInfo == null ? null
                    : (pi.signingInfo.hasMultipleSigners() ? pi.signingInfo.getApkContentsSigners() : pi.signingInfo.getSigningCertificateHistory());
            JSONArray s = new JSONArray();
            if (sigs != null) for (Signature g : sigs) s.put(hex(MessageDigest.getInstance("SHA-256").digest(g.toByteArray())));
            r.put("signing_certificate_sha256", s);
        } catch (Exception ignored) { }

        try {
            DexScan.Result d = DexScan.scan(apk);
            r.put("apk_megabytes", Math.round(d.apkBytes / 1e5) / 10.0);
            r.put("code_files_dex", d.dexFiles);
            r.put("code_classes", d.classes);
            JSONArray built = new JSONArray();
            List<String> seen = new ArrayList<>();
            for (String[] k : KNOWN) {
                int n = 0;
                for (Map.Entry<String, Integer> e : d.packages.entrySet())
                    if (e.getKey().equals(k[0]) || e.getKey().startsWith(k[0] + ".")) n += e.getValue();
                if (n > 0 && !seen.contains(k[1])) { seen.add(k[1]); built.put(k[1] + " — " + n + " classes"); }
            }
            for (String lib : d.nativeLibs)
                for (String[] k : NATIVE)
                    if (lib.endsWith("/" + k[0]) && !seen.contains(k[1])) { seen.add(k[1]); built.put(k[1] + " — native " + k[0]); }
            for (String m : d.markers) {
                String w = m.startsWith("assets/flutter_assets") ? "Flutter" : m.contains("index.android.bundle") ? "React Native (JavaScript bundle)"
                        : m.startsWith("assemblies") ? "Xamarin / .NET" : m.startsWith("assets/www") || m.startsWith("assets/public") ? "Web app inside the APK (HTML/JS)"
                        : m.contains("kotlin") ? "Kotlin language" : m;
                if (!seen.contains(w)) { seen.add(w); built.put(w + " — file " + m); }
            }
            r.put("built_with", built);
            // biggest code areas, so unknown companies and the app's own code show up too
            List<Map.Entry<String, Integer>> top = new ArrayList<>(d.packages.entrySet());
            top.sort((a, b) -> b.getValue() - a.getValue());
            JSONObject areas = new JSONObject();
            for (int i = 0; i < Math.min(25, top.size()); i++) areas.put(top.get(i).getKey(), top.get(i).getValue());
            r.put("largest_code_areas", areas);
            JSONArray libs = new JSONArray();
            for (String l : d.nativeLibs) libs.put(l);
            r.put("native_libraries", libs);
        } catch (Exception e) {
            r.put("code_scan_error", e.getClass().getSimpleName() + ": " + e.getMessage());
        }
        return r;
    }

    private static JSONArray names(ComponentInfo[] cs, String pkg) {
        JSONArray a = new JSONArray();
        if (cs == null) return a;
        for (ComponentInfo ci : cs) {
            String n = ci.name.startsWith(pkg + ".") ? ci.name.substring(pkg.length()) : ci.name;
            if (ci instanceof ActivityInfo && ci.exported) n += " (opens from outside)";
            a.put(n);
        }
        return a;
    }

    private static String hex(byte[] b) {
        StringBuilder s = new StringBuilder();
        for (byte x : b) s.append(String.format("%02x", x));
        return s.toString();
    }

    /** Plain-English report for the screen and the saved file. */
    static String text(JSONObject r) {
        StringBuilder s = new StringBuilder();
        s.append("X-RAY of ").append(r.optString("app")).append("  (").append(r.optString("package")).append(")\n");
        s.append(r.optString("source"));
        if (r.has("installer")) s.append(" · from ").append(r.optString("installer"));
        s.append("\nVersion ").append(r.optString("version")).append(" · Android SDK min ").append(r.optInt("min_android_sdk"))
                .append(", target ").append(r.optInt("target_android_sdk"));
        if (r.has("apk_megabytes")) s.append(" · APK ").append(r.optDouble("apk_megabytes")).append(" MB");
        s.append("\n");
        if (r.has("code_classes"))
            s.append("Code: ").append(r.optInt("code_classes")).append(" classes in ").append(r.optInt("code_files_dex")).append(" DEX file(s)\n");
        list(s, "Built with / companies inside", r.optJSONArray("built_with"), 40);
        JSONObject areas = r.optJSONObject("largest_code_areas");
        if (areas != null && areas.length() > 0) {
            s.append("\nLargest code areas (classes):\n");
            java.util.Iterator<String> it = areas.keys();
            while (it.hasNext()) { String k = it.next(); s.append("  ").append(k).append(": ").append(areas.optInt(k)).append('\n'); }
        }
        list(s, "Permissions", r.optJSONArray("permissions"), 80);
        list(s, "Screens", r.optJSONArray("screens"), 30);
        list(s, "Background services", r.optJSONArray("background_services"), 20);
        list(s, "Event receivers", r.optJSONArray("event_receivers"), 20);
        list(s, "Data providers", r.optJSONArray("data_providers"), 20);
        list(s, "Native libraries", r.optJSONArray("native_libraries"), 40);
        list(s, "Signed by (SHA-256)", r.optJSONArray("signing_certificate_sha256"), 3);
        if (r.has("code_scan_error")) s.append("\nCode scan problem: ").append(r.optString("code_scan_error")).append('\n');
        s.append("\nFull decompiled source: tap \"Save APK\", then run the Colab X-Ray script on it.\n")
         .append("Only for apps you own or are authorised to inspect.\n");
        return s.toString();
    }

    private static void list(StringBuilder s, String title, JSONArray a, int max) {
        if (a == null) return;
        s.append('\n').append(title).append(" (").append(a.length()).append("):\n");
        for (int i = 0; i < Math.min(max, a.length()); i++) s.append("  ").append(a.optString(i)).append('\n');
        if (a.length() > max) s.append("  … and ").append(a.length() - max).append(" more (full list in the saved report)\n");
    }

    /** One short line for the live log while recording. */
    static String oneLine(JSONObject r) {
        JSONArray b = r.optJSONArray("built_with");
        StringBuilder s = new StringBuilder(r.optString("app")).append(" ").append(r.optString("version"));
        s.append(" · ").append(r.optInt("code_classes")).append(" classes · ")
         .append(r.optJSONArray("permissions") == null ? 0 : r.optJSONArray("permissions").length()).append(" permissions");
        if (b != null && b.length() > 0) {
            s.append(" · built with: ");
            for (int i = 0; i < Math.min(5, b.length()); i++) { if (i > 0) s.append(", "); s.append(b.optString(i).split(" — ")[0]); }
        }
        return s.toString();
    }

    static final Map<String, JSONObject> CACHE = new LinkedHashMap<>();
}
