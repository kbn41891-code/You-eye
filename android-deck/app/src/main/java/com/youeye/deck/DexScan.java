package com.youeye.deck;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/** Reads an APK as a zip: the class names in its DEX code files, its native libraries and its asset types.
 *  Read-only; nothing is decrypted or changed. */
final class DexScan {
    static final class Result {
        int dexFiles;
        int classes;
        long dexBytes;
        final Map<String, Integer> packages = new TreeMap<>();   // first 2-3 name parts -> class count
        final List<String> nativeLibs = new ArrayList<>();
        final List<String> markers = new ArrayList<>();          // files that reveal a framework
        long apkBytes;
    }

    private DexScan() {}

    static Result scan(File apk) throws Exception {
        Result r = new Result();
        r.apkBytes = apk.length();
        try (ZipFile z = new ZipFile(apk)) {
            java.util.Enumeration<? extends ZipEntry> en = z.entries();
            while (en.hasMoreElements()) {
                ZipEntry e = en.nextElement();
                String n = e.getName();
                if (n.matches("classes\\d*\\.dex")) {
                    r.dexFiles++;
                    r.dexBytes += Math.max(0, e.getSize());
                    if (e.getSize() > 0 && e.getSize() < 64L * 1024 * 1024) {
                        try (InputStream in = z.getInputStream(e)) { classes(read(in, (int) e.getSize()), r); }
                    }
                } else if (n.startsWith("lib/") && n.endsWith(".so")) {
                    r.nativeLibs.add(n.substring(4));
                } else if (n.equals("assets/index.android.bundle") || n.startsWith("assets/flutter_assets/")
                        || n.startsWith("assemblies/") || n.endsWith("unity default resources")
                        || n.startsWith("assets/www/") || n.startsWith("assets/public/") || n.endsWith(".kotlin_builtins")) {
                    String m = n.startsWith("assets/flutter_assets/") ? "assets/flutter_assets/" : n.startsWith("assemblies/") ? "assemblies/"
                            : n.startsWith("assets/www/") ? "assets/www/" : n.startsWith("assets/public/") ? "assets/public/"
                            : n.endsWith(".kotlin_builtins") ? "*.kotlin_builtins" : n;
                    if (!r.markers.contains(m)) r.markers.add(m);
                }
            }
        }
        return r;
    }

    private static byte[] read(InputStream in, int size) throws Exception {
        ByteArrayOutputStream o = new ByteArrayOutputStream(size);
        byte[] b = new byte[65536];
        int n;
        while ((n = in.read(b)) > 0) o.write(b, 0, n);
        return o.toByteArray();
    }

    private static int u4(byte[] d, int o) {
        return (d[o] & 0xff) | (d[o + 1] & 0xff) << 8 | (d[o + 2] & 0xff) << 16 | (d[o + 3] & 0xff) << 24;
    }

    /** DEX format: class_defs -> type_ids -> string_ids -> the class descriptor "Lcom/example/Foo;". */
    private static void classes(byte[] d, Result r) {
        if (d.length < 0x70 || d[0] != 'd' || d[1] != 'e' || d[2] != 'x') return;
        int stringIdsOff = u4(d, 0x3C), typeIdsOff = u4(d, 0x44);
        int classDefsSize = u4(d, 0x60), classDefsOff = u4(d, 0x64);
        for (int i = 0; i < classDefsSize; i++) {
            int cd = classDefsOff + i * 32;
            if (cd + 4 > d.length) break;
            int typeIdx = u4(d, cd);
            int descIdx = u4(d, typeIdsOff + typeIdx * 4);
            int strOff = u4(d, stringIdsOff + descIdx * 4);
            String desc = mutf8(d, strOff);
            r.classes++;
            if (desc.startsWith("L") && desc.endsWith(";")) {
                String[] parts = desc.substring(1, desc.length() - 1).split("/");
                int depth = Math.min(parts.length - 1, (parts.length > 2 && parts[0].matches("com|org|io|net|androidx|android|me|de|co")) ? 3 : 2);
                if (depth < 1) depth = 1;
                StringBuilder p = new StringBuilder();
                for (int k = 0; k < depth; k++) { if (k > 0) p.append('.'); p.append(parts[k]); }
                r.packages.merge(p.toString(), 1, Integer::sum);
            }
        }
    }

    private static String mutf8(byte[] d, int off) {
        int p = off;
        while (p < d.length && (d[p] & 0x80) != 0) p++;   // skip the uleb128 length
        p++;
        int end = p;
        while (end < d.length && d[end] != 0) end++;
        return new String(d, p, end - p, java.nio.charset.StandardCharsets.UTF_8);
    }
}
