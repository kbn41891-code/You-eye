package com.face.toface;
import android.content.*;import android.database.*;import android.net.Uri;import android.os.ParcelFileDescriptor;import android.provider.OpenableColumns;import java.io.*;
/** Lets another app read one file the person chose to send, and nothing else. */
public class Shares extends ContentProvider{
 static final String WHO="com.face.toface.sexlayer.files";static File dir(Context c){return new File(c.getCacheDir(),"send");}
 File file(Uri u)throws FileNotFoundException{String n=u.getLastPathSegment();if(n==null||n.contains("/")||n.startsWith("."))throw new FileNotFoundException();File f=new File(dir(getContext()),n);if(!f.isFile())throw new FileNotFoundException();return f;}
 @Override public boolean onCreate(){return true;}
 @Override public ParcelFileDescriptor openFile(Uri u,String m)throws FileNotFoundException{return ParcelFileDescriptor.open(file(u),ParcelFileDescriptor.MODE_READ_ONLY);}
 @Override public String getType(Uri u){String n=String.valueOf(u.getLastPathSegment());return n.endsWith(".png")?"image/png":n.endsWith(".jpg")?"image/jpeg":n.endsWith(".svg")?"image/svg+xml":n.endsWith(".html")?"text/html":n.endsWith(".csv")?"text/csv":n.endsWith(".json")?"application/json":"text/plain";}
 @Override public Cursor query(Uri u,String[] p,String s,String[] g,String o){MatrixCursor c=new MatrixCursor(new String[]{OpenableColumns.DISPLAY_NAME,OpenableColumns.SIZE});try{File f=file(u);c.addRow(new Object[]{f.getName(),f.length()});}catch(FileNotFoundException e){}return c;}
 @Override public Uri insert(Uri u,ContentValues v){return null;}@Override public int delete(Uri u,String s,String[] a){return 0;}@Override public int update(Uri u,ContentValues v,String s,String[] a){return 0;}
}
