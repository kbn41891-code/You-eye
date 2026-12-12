package com.youeye.deck;

import android.app.Activity;
import android.content.Intent;
import android.media.projection.MediaProjectionManager;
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
            startActivityForResult(m.createScreenCaptureIntent(), ASK);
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
