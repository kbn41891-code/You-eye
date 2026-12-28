package com.face.toface;
import android.Manifest;import android.app.Activity;import android.app.SearchManager;import android.content.*;import android.content.pm.PackageManager;import android.media.AudioManager;import android.net.Uri;import android.os.*;import android.provider.MediaStore;import android.util.Log;import android.view.*;import android.webkit.*;import java.io.*;import java.util.*;
/** Holds the Face to face page, which is entirely inside the app, and gives it the music, the ear and the call speaker. */
public class Main extends Activity{
 static final String HOST="appassets.androidplatform.net",YTM="com.google.android.apps.youtube.music",WEB="https://claude.ai/artifact/G4FYZyH7evAC42iWMn7zjd";
 WebView w;AudioManager am;final Handler h=new Handler(Looper.getMainLooper());Ear ear;Call call;Chrome chrome;Store store;boolean wants;Vault vault;Mind mind;Playing.Watch songs;volatile String server="";
 @Override public void onCreate(Bundle b){super.onCreate(b);am=(AudioManager)getSystemService(AUDIO_SERVICE);call=new Call(this,am);ear=new Ear(this,this::tell);vault=new Vault(this);mind=new Mind(vault,this::answered);songs=new Playing.Watch(this,this::song);server=vault.get("server");getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);setVolumeControlStream(AudioManager.STREAM_MUSIC);
  w=new WebView(this);w.setBackgroundColor(0xFF141A2C);WebSettings s=w.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setMediaPlaybackRequiresUserGesture(false);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setTextZoom(100);
  w.addJavascriptInterface(new Bridge(),"AND");store=new Store(this);w.addJavascriptInterface(store.new Bridge(),"HomeApp");
  w.setWebViewClient(new Files(this));w.setWebChromeClient(chrome=new Chrome(this));
  w.setFitsSystemWindows(true);setContentView(w);ear.warm();mixed();w.loadUrl("https://"+HOST+"/index.html");}
 /** Passes what the ear heard to the page. */
 void tell(String kind,String text){h.post(()->w.evaluateJavascript("window.EAR&&EAR("+org.json.JSONObject.quote(kind)+","+org.json.JSONObject.quote(text)+")",null));}
 /** A server on the home network has no https; every other address stays blocked by Files. */
 void mixed(){w.getSettings().setMixedContentMode(server.startsWith("http://")?WebSettings.MIXED_CONTENT_ALWAYS_ALLOW:WebSettings.MIXED_CONTENT_NEVER_ALLOW);}
 void answered(String id,int code,String body){js("window.MIND&&MIND("+q(id)+","+code+","+q(body)+")");}
 void song(String json){js("window.SONG&&SONG("+json+")");}
 static String q(String s){return org.json.JSONObject.quote(s).replace("\u2028","\\u2028").replace("\u2029","\\u2029");}
 void js(String s){h.post(()->w.evaluateJavascript(s,null));}
 void key(int c){long t=SystemClock.uptimeMillis();am.dispatchMediaKeyEvent(new KeyEvent(t,t,KeyEvent.ACTION_DOWN,c,0));am.dispatchMediaKeyEvent(new KeyEvent(t,t,KeyEvent.ACTION_UP,c,0));}
 void vol(int d){int st=call.on?AudioManager.STREAM_VOICE_CALL:AudioManager.STREAM_MUSIC;am.adjustStreamVolume(st,d,AudioManager.FLAG_SHOW_UI);}
 class Bridge{
  @JavascriptInterface public void mind(String id,String who,String path,String body){mind.ask(id,who,path,body);}
  @JavascriptInterface public boolean setKey(String who,String k){return who.matches("claude|openai|gemini|other")&&vault.put("key."+who,k.trim());}
  @JavascriptInterface public boolean hasKey(String who){return vault.has("key."+who);}
  @JavascriptInterface public boolean base(String u){return Mind.fine(u)&&vault.put("base.other",u);}
  @JavascriptInterface public boolean vault(String name,String v){return name.equals("account")&&vault.put(name,v);}
  @JavascriptInterface public String unvault(String name){return name.equals("account")?vault.get(name):"";}
  @JavascriptInterface public void server(String u){if(Mind.fine(u)){server=u;vault.put("server",u);h.post(()->mixed());}}
  @JavascriptInterface public boolean songAllowed(){return songs.allowed();}
  @JavascriptInterface public void songAsk(){h.post(()->{try{startActivity(new Intent("android.settings.ACTION_NOTIFICATION_LISTENER_SETTINGS"));}catch(RuntimeException e){}});}
  @JavascriptInterface public void songStart(){h.post(()->songs.start());}
  @JavascriptInterface public long at(){return songs.at();}
  @JavascriptInterface public void seek(long ms){h.post(()->songs.seek(ms));}
  @JavascriptInterface public void cmd(String k){h.post(()->{switch(k){case"next":key(KeyEvent.KEYCODE_MEDIA_NEXT);break;case"back":key(KeyEvent.KEYCODE_MEDIA_PREVIOUS);break;case"rew":key(KeyEvent.KEYCODE_MEDIA_REWIND);break;case"fwd":key(KeyEvent.KEYCODE_MEDIA_FAST_FORWARD);break;case"play":key(KeyEvent.KEYCODE_MEDIA_PLAY);break;case"pause":key(KeyEvent.KEYCODE_MEDIA_PAUSE);break;case"toggle":key(KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE);break;case"up":vol(AudioManager.ADJUST_RAISE);break;case"down":vol(AudioManager.ADJUST_LOWER);break;}});}
  @JavascriptInterface public void find(String q){h.post(()->{
   try{startActivity(new Intent(MediaStore.INTENT_ACTION_MEDIA_PLAY_FROM_SEARCH).setPackage(YTM).putExtra(MediaStore.EXTRA_MEDIA_FOCUS,"vnd.android.cursor.item/*").putExtra(SearchManager.QUERY,q).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_LAUNCH_ADJACENT));return;}catch(RuntimeException e){}
   open("https://music.youtube.com/search?q="+Uri.encode(q),Intent.FLAG_ACTIVITY_LAUNCH_ADJACENT);});}
  @JavascriptInterface public void web(){h.post(()->{call.stop();open(WEB,0);});}
  @JavascriptInterface public boolean playing(){return am.isMusicActive();}
  @JavascriptInterface public void listen(){h.post(()->{wants=true;if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED)ear.start(call.on);else requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},5);});}
  @JavascriptInterface public void quiet(){h.post(()->{wants=false;ear.stop();});}
  @JavascriptInterface public void call(boolean on){h.post(()->{String r=on?call.start():call.stop();if(wants){ear.stop();h.postDelayed(()->{if(wants)ear.start(call.on);},on?1200:300);}w.evaluateJavascript("window.APP&&APP.called("+org.json.JSONObject.quote(r)+")",null);});}
 }
 void open(String u,int f){try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(u)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|f));}catch(RuntimeException e){}}
 @Override protected void onActivityResult(int r,int code,Intent d){if(r==7)chrome.picked(code,d);}
 @Override public void onRequestPermissionsResult(int r,String[] p,int[] g){if(r==6){boolean all=g.length>0;for(int x:g)all&=x==PackageManager.PERMISSION_GRANTED;chrome.camera(all);return;}if(r!=5)return;if(g.length>0&&g[0]==PackageManager.PERMISSION_GRANTED){if(wants)ear.start(call.on);}else{wants=false;tell("err","not-allowed");}}
 @Override protected void onStart(){super.onStart();if(songs!=null)songs.start();if(w!=null)w.onResume();if(wants&&checkSelfPermission(Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED)ear.start(call.on);}
 @Override protected void onStop(){ear.stop();w.onPause();super.onStop();}
 @Override protected void onDestroy(){ear.stop();call.stop();songs.stop();w.destroy();super.onDestroy();}
 @Override public void onBackPressed(){if(store.back())return;w.evaluateJavascript("!!(window.Social&&Social.back()||window.House&&House.back())",v->{if(!"true".equals(v))moveTaskToBack(true);});}
}
class Chrome extends WebChromeClient{final Main a;PermissionRequest want;ValueCallback<Uri[]> file;Chrome(Main x){a=x;}
 /** The camera (Snap, Be me) and the microphone (Be me), only for the app's own page and only when it asks. */
 @Override public void onPermissionRequest(PermissionRequest q){a.h.post(()->{java.util.List<String> need=new java.util.ArrayList<>();boolean ok=Main.HOST.equals(q.getOrigin().getHost())&&q.getResources().length>0;if(ok)for(String r:q.getResources()){String p=r.equals(PermissionRequest.RESOURCE_VIDEO_CAPTURE)?android.Manifest.permission.CAMERA:r.equals(PermissionRequest.RESOURCE_AUDIO_CAPTURE)?android.Manifest.permission.RECORD_AUDIO:null;if(p==null){ok=false;break;}if(a.checkSelfPermission(p)!=PackageManager.PERMISSION_GRANTED)need.add(p);}if(!ok){q.deny();return;}if(need.isEmpty())q.grant(q.getResources());else{if(want!=null)want.deny();want=q;a.requestPermissions(need.toArray(new String[0]),6);}});}
 @Override public void onPermissionRequestCanceled(PermissionRequest q){a.h.post(()->{if(want==q)want=null;});}
 void camera(boolean ok){PermissionRequest q=want;want=null;if(q!=null){if(ok)q.grant(q.getResources());else q.deny();}}
 @Override public boolean onShowFileChooser(WebView v,ValueCallback<Uri[]> cb,FileChooserParams p){if(file!=null)file.onReceiveValue(null);file=cb;try{a.startActivityForResult(p.createIntent(),7);return true;}catch(RuntimeException e){file=null;return false;}}
 void picked(int code,Intent d){ValueCallback<Uri[]> f=file;file=null;if(f!=null)f.onReceiveValue(FileChooserParams.parseResult(code,d));}
 @Override public boolean onConsoleMessage(ConsoleMessage m){Log.i("FACE",m.message()+" @"+m.sourceId()+":"+m.lineNumber());return true;}}
/** Serves the page's own files from inside the app; nothing is fetched from the internet. */
class Files extends WebViewClient{final Main a;Files(Main x){a=x;}
 @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest q){Uri u=q.getUrl();String p=u.getPath();try{if(!a.server.isEmpty()&&u.toString().startsWith(a.server.replaceAll("/+$","")+"/v1/"))return null;}catch(RuntimeException e){}if(!Main.HOST.equals(u.getHost())||p==null||p.contains(".."))return none();
  try{InputStream i=a.getAssets().open("www"+(p.equals("/")?"/index.html":p));Map<String,String> hd=new HashMap<>();hd.put("Cache-Control","no-store");return new WebResourceResponse(type(p),p.endsWith(".html")||p.endsWith(".js")||p.endsWith(".json")?"utf-8":null,200,"OK",hd,i);}catch(IOException e){return none();}}
 static WebResourceResponse none(){return new WebResourceResponse("text/plain","utf-8",404,"Not found",new HashMap<>(),new ByteArrayInputStream(new byte[0]));}
 static String type(String p){return p.endsWith(".html")||p.equals("/")?"text/html":p.endsWith(".js")||p.endsWith(".mjs")?"text/javascript":p.endsWith(".json")?"application/json":p.endsWith(".wasm")?"application/wasm":p.endsWith(".mp4")?"video/mp4":p.endsWith(".css")?"text/css":p.endsWith(".jpg")?"image/jpeg":p.endsWith(".woff2")?"font/woff2":p.endsWith(".webp")?"image/webp":"application/octet-stream";}
 @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest q){return !Main.HOST.equals(q.getUrl().getHost());}
}
