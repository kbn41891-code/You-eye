package com.face.toface;
import android.content.*;import android.database.Cursor;import android.database.MatrixCursor;import android.graphics.*;import android.net.Uri;import android.os.ParcelFileDescriptor;import android.provider.OpenableColumns;import android.view.*;import android.webkit.*;import android.widget.*;import java.io.*;import java.net.*;import java.nio.charset.StandardCharsets;import org.json.JSONObject;
/** What the house builder needs from the phone: shop pages, copy and paste, sending a file, casting. */
class Store{
 final Main a;LinearLayout box;WebView v;Button use;TextView note;boolean reading;String grab;
 Store(Main x){a=x;}
 int dp(int n){return Math.round(n*a.getResources().getDisplayMetrics().density);}
 void say(String s){Toast.makeText(a,s,Toast.LENGTH_LONG).show();}
 Button button(String t,int back,int ink){Button b=new Button(a);b.setText(t);b.setAllCaps(false);b.setTextSize(16);b.setBackgroundColor(back);b.setTextColor(ink);b.setMinHeight(dp(52));return b;}
 /** Shop pages get their own web view: no bridge, no files, and none of the app's own storage is reachable from it. */
 void build(){box=new LinearLayout(a);box.setOrientation(LinearLayout.VERTICAL);box.setBackgroundColor(0xFF141A2C);box.setFitsSystemWindows(true);box.setClickable(true);
  v=new WebView(a);WebSettings s=v.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setBuiltInZoomControls(true);s.setDisplayZoomControls(false);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
  v.setWebViewClient(new WebViewClient(){@Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest q){return !"https".equals(q.getUrl().getScheme());}
   @Override public void onReceivedError(WebView w,WebResourceRequest q,WebResourceError e){if(q.isForMainFrame()){note.setText("This page couldn’t open. Check your connection and try again.");note.setVisibility(View.VISIBLE);}}
   @Override public void onPageStarted(WebView w,String u,Bitmap b){note.setVisibility(View.GONE);}});
  note=new TextView(a);note.setTextColor(0xFFFFFFFF);note.setTextSize(16);note.setPadding(dp(14),dp(10),dp(14),dp(10));note.setVisibility(View.GONE);
  LinearLayout bar=new LinearLayout(a);Button back=button("Back to my house",0xFF2A3150,0xFFFFFFFF);use=button("Use this one",0xFFFFDCC8,0xFF141A2C);back.setOnClickListener(x->close());use.setOnClickListener(x->read());bar.addView(back,new LinearLayout.LayoutParams(0,-2,1));bar.addView(use,new LinearLayout.LayoutParams(0,-2,1));
  box.addView(note);box.addView(v,new LinearLayout.LayoutParams(-1,0,1));box.addView(bar);a.addContentView(box,new ViewGroup.LayoutParams(-1,-1));}
 void open(String u){if(u==null||!u.startsWith("https://")){say("That link can’t be opened.");return;}if(box==null)build();box.setVisibility(View.VISIBLE);v.onResume();v.loadUrl(u);v.requestFocus();}
 boolean back(){if(box==null||box.getVisibility()!=View.VISIBLE)return false;if(v.canGoBack())v.goBack();else close();return true;}
 void close(){if(box!=null){box.setVisibility(View.GONE);v.onPause();v.loadUrl("about:blank");v.clearHistory();}}
 void read(){if(reading)return;try{if(grab==null)grab=new String(all(a.getAssets().open("grab.js"),1<<20),StandardCharsets.UTF_8);}catch(IOException e){say("Something is missing from the app.");return;}
  reading=true;use.setText("Reading the page…");v.evaluateJavascript(grab,r->{JSONObject o=null;try{Object t=new org.json.JSONTokener(r==null?"":r).nextValue();if(t instanceof String)o=new JSONObject((String)t);}catch(org.json.JSONException e){}
   if(o==null||!o.optBoolean("ok")){done();say(o==null?"I couldn’t read this page.":o.optString("why","I couldn’t read this page."));return;}
   final JSONObject q=o;new Thread(()->{try{picture(q);}catch(Exception e){}a.h.post(()->{done();close();a.w.evaluateJavascript("(()=>{const f=document.getElementById('hframe'),w=f&&f.contentWindow;if(w&&w.fromStore)w.fromStore("+Main.q(q.toString())+")})()",null);});}).start();});}
 void done(){reading=false;use.setText("Use this one");}
 /** The product's own picture, made small. */
 static void picture(JSONObject o)throws Exception{String u=o.optString("img");if(!u.startsWith("https://"))return;HttpURLConnection c=(HttpURLConnection)new URL(u).openConnection();try{c.setConnectTimeout(6000);c.setReadTimeout(6000);byte[] b;try(InputStream i=c.getInputStream()){b=all(i,8<<20);}BitmapFactory.Options p=new BitmapFactory.Options();p.inJustDecodeBounds=true;BitmapFactory.decodeByteArray(b,0,b.length,p);if(p.outWidth<1)return;p.inSampleSize=Math.max(1,Integer.highestOneBit(Math.max(1,Math.max(p.outWidth,p.outHeight)/192)));p.inJustDecodeBounds=false;Bitmap m=BitmapFactory.decodeByteArray(b,0,b.length,p);if(m==null)return;
  Bitmap z=Bitmap.createBitmap(192,192,Bitmap.Config.ARGB_8888);Canvas g=new Canvas(z);g.drawColor(-1);float k=Math.min(192f/m.getWidth(),192f/m.getHeight()),w=m.getWidth()*k,h=m.getHeight()*k;g.drawBitmap(m,null,new RectF((192-w)/2,(192-h)/2,(192+w)/2,(192+h)/2),new Paint(Paint.FILTER_BITMAP_FLAG));ByteArrayOutputStream t=new ByteArrayOutputStream();z.compress(Bitmap.CompressFormat.JPEG,72,t);o.put("pic","data:image/jpeg;base64,"+android.util.Base64.encodeToString(t.toByteArray(),android.util.Base64.NO_WRAP));}finally{c.disconnect();}}
 static byte[] all(InputStream i,int max)throws IOException{try(InputStream in=i){ByteArrayOutputStream o=new ByteArrayOutputStream();byte[] b=new byte[16384];int n;while((n=in.read(b))>0){if(o.size()+n>max)throw new IOException("big");o.write(b,0,n);}return o.toByteArray();}}
 class Bridge{
  @JavascriptInterface public void shop(String u){a.h.post(()->open(u));}
  @JavascriptInterface public void copy(String s){a.h.post(()->clip().setPrimaryClip(ClipData.newPlainText("My house",s)));}
  /** Copies a question and opens the person's own Claude app, or claude.ai, for them to send it. */
  @JavascriptInterface public void claude(String s){a.h.post(()->{clip().setPrimaryClip(ClipData.newPlainText("For Claude",s));say("Copied. Paste it into Claude and send it.");Intent i=a.getPackageManager().getLaunchIntentForPackage("com.anthropic.claude");try{if(i!=null){a.startActivity(i);return;}}catch(RuntimeException e){}a.open("https://claude.ai/new",0);});}
  @JavascriptInterface public String paste(){try{ClipData c=clip().getPrimaryClip();return c==null||c.getItemCount()<1?"":String.valueOf(c.getItemAt(0).coerceToText(a));}catch(RuntimeException e){return"";}}
  @JavascriptInterface public void cast(){a.h.post(()->{for(String s:new String[]{"com.samsung.wfd.LAUNCH_WFD_PICKER_DLG","android.settings.CAST_SETTINGS","android.settings.WIFI_DISPLAY_SETTINGS"})try{a.startActivity(new Intent(s));return;}catch(RuntimeException e){}say("Swipe down from the top of the phone and tap Cast or Smart View.");});}
  @JavascriptInterface public void share(String name,String mime,String text){send(name,mime,text.getBytes(StandardCharsets.UTF_8));}
  /** A picture of the house, to keep or send. */
  @JavascriptInterface public void picture(String name,String mime,String b64){byte[] b;try{b=android.util.Base64.decode(b64,android.util.Base64.DEFAULT);}catch(IllegalArgumentException e){return;}send(name,mime,b);}
  void send(String name,String mime,byte[] data){String n=name.replaceAll("[^\\w .-]","").replaceFirst("^\\.+","").trim();if(n.isEmpty())n="house.html";final String f=n;try{File d=Shares.dir(a);d.mkdirs();try(FileOutputStream o=new FileOutputStream(new File(d,f))){o.write(data);}}catch(IOException e){a.h.post(()->say("The file couldn’t be made."));return;}
   a.h.post(()->{Uri u=new Uri.Builder().scheme("content").authority(Shares.WHO).appendPath(f).build();Intent i=new Intent(Intent.ACTION_SEND).setType(mime).putExtra(Intent.EXTRA_STREAM,u).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);i.setClipData(ClipData.newRawUri(f,u));try{a.startActivity(Intent.createChooser(i,"Send "+f));}catch(RuntimeException e){say("No app here can send files.");}});}
  ClipboardManager clip(){return(ClipboardManager)a.getSystemService(Context.CLIPBOARD_SERVICE);}
 }
}
