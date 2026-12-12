package com.youeye.deck;

import android.app.Activity;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.provider.OpenableColumns;
import android.widget.Toast;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Receives a web link or an APK file shared to Command Deck (or opened with it) and X-Rays it. */
public class ShareActivity extends Activity {
    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        Intent i = getIntent();
        Uri file = null;
        String text = null;
        if (Intent.ACTION_SEND.equals(i.getAction())) {
            file = i.getParcelableExtra(Intent.EXTRA_STREAM, Uri.class);
            text = i.getStringExtra(Intent.EXTRA_TEXT);
        } else if (Intent.ACTION_VIEW.equals(i.getAction())) {
            file = i.getData();
        }
        final Uri f = file;
        String url = null;
        if (text != null) {
            Matcher m = Pattern.compile("https?://\\S+").matcher(text);
            if (m.find()) url = m.group();
        }
        final String u = url;
        if (f == null && u == null) {
            Toast.makeText(this, "Command Deck: share a web link or an APK file to X-Ray it", Toast.LENGTH_LONG).show();
            finish();
            return;
        }
        Toast.makeText(this, "Command Deck: X-Raying…", Toast.LENGTH_SHORT).show();
        final String name = f != null ? name(f) : u;
        Xray.last = null;
        Deck.prefs(this).edit().putString("status", "X-Raying " + name + " …").apply();
        // open the deck now (while this screen is in front); it fills in when the X-Ray finishes
        startActivity(new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        final android.content.Context app = getApplicationContext();
        new Thread(() -> { if (f != null) Xray.apk(app, f, name); else Xray.web(app, u); }).start();
        finish();
    }

    private String name(Uri u) {
        try (Cursor c = getContentResolver().query(u, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst()) return c.getString(0);
        } catch (Exception ignored) { }
        return u.getLastPathSegment();
    }
}
