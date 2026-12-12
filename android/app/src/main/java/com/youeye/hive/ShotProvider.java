package com.youeye.hive;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;

import java.io.File;
import java.io.FileNotFoundException;

/**
 * Hands the phone's own camera app one file to save a photo into (the app's private cache), for the
 * camera key. Hive itself never gets camera permission: the creator takes the photo in the camera app.
 */
public class ShotProvider extends ContentProvider {
    static final String AUTHORITY = "com.youeye.hive.shot";
    static final Uri SHOT = Uri.parse("content://" + AUTHORITY + "/shot.jpg");

    static File file(android.content.Context c) { return new File(c.getCacheDir(), "shot.jpg"); }

    @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        int m = mode.contains("w") ? ParcelFileDescriptor.MODE_READ_WRITE | ParcelFileDescriptor.MODE_CREATE
                | ParcelFileDescriptor.MODE_TRUNCATE : ParcelFileDescriptor.MODE_READ_ONLY;
        return ParcelFileDescriptor.open(file(getContext()), m);
    }
    @Override public String getType(Uri uri) { return "image/jpeg"; }
    @Override public boolean onCreate() { return true; }
    @Override public Cursor query(Uri u, String[] p, String s, String[] a, String o) { return null; }
    @Override public Uri insert(Uri u, ContentValues v) { return null; }
    @Override public int delete(Uri u, String s, String[] a) { return 0; }
    @Override public int update(Uri u, ContentValues v, String s, String[] a) { return 0; }
}
