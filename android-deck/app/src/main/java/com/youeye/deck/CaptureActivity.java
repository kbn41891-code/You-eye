package com.youeye.deck;

import android.app.Activity;
import android.content.Intent;
import android.media.projection.MediaProjectionConfig;
import android.media.projection.MediaProjectionManager;
import android.os.Build;
import android.os.Bundle;

/** Shows Android's own screen-capture prompt. Android asks every time; nothing is recorded unless the creator agrees. */
public class CaptureActivity extends Activity {
    private static final int ASK = 7;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        if (Deck.recording(this)) { finish(); return; }
        MediaProjectionManager m = getSystemService(MediaProjectionManager.class);
        try {
            // Android 14+ offers "one app" or "entire screen"; "one app" records only that app and stops showing
            // anything once you leave it. Ask for the whole screen so recording follows you across apps.
            Intent ask = Build.VERSION.SDK_INT >= 34
                    ? m.createScreenCaptureIntent(MediaProjectionConfig.createConfigForDefaultDisplay())
                    : m.createScreenCaptureIntent();
            startActivityForResult(ask, ASK);
        } catch (Exception e) {
            Deck.log(this, "screen_capture_failed", e.getClass().getSimpleName() + ": " + e.getMessage());
            finish();
        }
    }

    @Override
    protected void onActivityResult(int req, int code, Intent data) {
        if (req == ASK) {
            if (code == RESULT_OK && data != null) {
                Intent s = new Intent(this, RecorderService.class).putExtra("code", code).putExtra("data", data);
                try {
                    startForegroundService(s);
                    // Go to the home screen so the creator can open any app while the recording runs.
                    startActivity(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME)
                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                } catch (Exception e) {
                    Deck.log(this, "screen_capture_failed", e.getClass().getSimpleName() + ": " + e.getMessage());
                }
            } else {
                Deck.log(this, "screen_capture_denied", "the screen-capture prompt was declined");
            }
        }
        finish();
    }
}
