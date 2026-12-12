package com.youeye.hive;

import android.Manifest;
import android.app.Activity;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Pairing: the hive app's "Pair the widget" button opens this with the code, or the code is pasted here. */
public class PairActivity extends Activity {
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1);
        Uri data = getIntent().getData();
        if (data != null && save(data.getQueryParameter("topic"))) return;

        int pad = (int) (20 * getResources().getDisplayMetrics().density);
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL); l.setPadding(pad, pad * 2, pad, pad);
        TextView t = new TextView(this);
        t.setTextSize(18);
        t.setText(Hive.topic(this) != null
                ? "Your widget is paired with your hive.\n\nAdd it: long-press your home screen → Widgets → Hive.\n\nTo pair again, paste a new code below."
                : "Pair the widget with your hive:\n\n1. Open your hive app → ☰ → Pop-up notifications → Copy pairing code.\n2. Come back here and tap Paste and pair.");
        EditText code = new EditText(this);
        code.setHint("pairing code (starts with yeh-)");
        Button paste = new Button(this);
        paste.setText("Paste and pair");
        paste.setOnClickListener(v -> {
            ClipboardManager cm = getSystemService(ClipboardManager.class);
            if (code.getText().length() == 0 && cm.hasPrimaryClip())
                code.setText(cm.getPrimaryClip().getItemAt(0).coerceToText(this));
            if (!save(code.getText().toString().trim())) t.setText("That doesn't look like a pairing code. It starts with yeh-.");
        });
        Button open = new Button(this);
        open.setText("Open the hive");
        open.setOnClickListener(v -> startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(Hive.APP_URL))));
        l.addView(t); l.addView(code); l.addView(paste); l.addView(open);
        l.setGravity(Gravity.TOP);
        setContentView(l);
    }

    private boolean save(String topic) {
        if (topic == null || !topic.matches("yeh-[0-9a-f]{32}")) return false;
        Hive.prefs(this).edit().putString("topic", topic).putInt("count", 0).putLong("seen", 0).apply();
        Hive.schedule(this);
        Hive.updateWidgets(this);
        TextView done = new TextView(this);
        done.setTextSize(18);
        int pad = (int) (20 * getResources().getDisplayMetrics().density);
        done.setPadding(pad, pad * 2, pad, pad);
        done.setText("✓ Paired.\n\nNow add the widget: long-press your home screen → Widgets → Hive, and drag it onto the screen.");
        setContentView(done);
        return true;
    }
}
