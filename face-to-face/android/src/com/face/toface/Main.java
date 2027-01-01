package com.face.toface;
import android.Manifest;import android.app.Activity;import android.app.SearchManager;import android.content.*;import android.content.pm.PackageManager;import android.media.AudioManager;import android.net.Uri;import android.os.*;import android.provider.MediaStore;import android.util.Log;import android.view.*;import android.webkit.*;import java.io.*;import java.util.*;
/** Holds the Face to face page, which is entirely inside the app, and gives it the music, the ear and the call speaker. */
public class Main extends Activity{
 static final String HOST="appassets.androidplatform.net",YTM="com.google.android.apps.youtube.music",YT="com.google.android.youtube",WEB="https://claude.ai/artifact/G4FYZyH7evAC42iWMn7zjd";
 WebView w;Page page;AudioManager am;final Handler h=new Handler(Looper.getMainLooper());Ear ear;Call call;Chrome chrome;Store store;boolean wants;Vault vault;Mind mind;Playing.Watch songs;volatile String server="";boolean shown,auto;String lastTitle="",endAt;long sleepAt;final Runnable sleeper=()->{pauseNow();timer(0);};
 @Override public void onCreate(Bundle b){super.onCreate(b);am=(AudioManager)getSystemService(AUDIO_SERVICE);call=new Call(this,am,s->js("window.APP&&APP.called("+q(s)+")"));Keep.off=()->h.post(()->{timer(0);if(call.on){call.stop();js("window.APP&&APP.called('off')");}});ear=new Ear(this,this::tell);vault=new Vault(this);mind=new Mind(vault,this::answered);mind.local=new Local(this,(a,s)->js("window.MINDLOCAL&&MINDLOCAL("+q(a)+","+q(s)+")"));songs=new Playing.Watch(this,this::song);server=vault.get("server");auto=vault.get("truck.auto").equals("1");am.registerAudioDeviceCallback(new android.media.AudioDeviceCallback(){@Override public void onAudioDevicesAdded(android.media.AudioDeviceInfo[] d){if(shown)h.postDelayed(()->truck(),1500);}},h);getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);setVolumeControlStream(AudioManager.STREAM_MUSIC);
  w=new WebView(this);w.setBackgroundColor(0xFF141A2C);WebSettings s=w.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setMediaPlaybackRequiresUserGesture(false);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setTextZoom(100);
  w.addJavascriptInterface(new Bridge(),"AND");store=new Store(this);w.addJavascriptInterface(store.new Bridge(),"HomeApp");
  w.setWebViewClient(new Files(this));w.setWebChromeClient(chrome=new Chrome(this));
  page=new Page(this);setContentView(page);ear.warm();mixed();w.loadUrl("https://"+HOST+"/index.html");page.take(getIntent());}
 /** Android lets an app read what was copied only once it is in front again. */
 @Override public void onWindowFocusChanged(boolean on){super.onWindowFocusChanged(on);if(on&&w!=null)h.postDelayed(()->js("window.dispatchEvent(new Event('appback'))"),250);}
 @Override protected void onNewIntent(Intent i){super.onNewIntent(i);if(page.take(i))js("window.Play&&Play.shared()");}
 /** Passes what the ear heard to the page. */
 void tell(String kind,String text){h.post(()->w.evaluateJavascript("window.EAR&&EAR("+org.json.JSONObject.quote(kind)+","+org.json.JSONObject.quote(text)+")",null));}
 /** A server on the home network has no https; every other address stays blocked by Files. */
 void mixed(){w.getSettings().setMixedContentMode(server.startsWith("http://")?WebSettings.MIXED_CONTENT_ALWAYS_ALLOW:WebSettings.MIXED_CONTENT_NEVER_ALLOW);}
 void answered(String id,int code,String body){js("window.MIND&&MIND("+q(id)+","+code+","+q(body)+")");}
 void song(String json){js("window.SONG&&SONG("+json+")");String t=songs.title();if(!t.isEmpty()){if(endAt!=null&&!t.equals(endAt)){pauseNow();timer(0);}lastTitle=t;}}
 void pauseNow(){if(!songs.ctl("pause","").equals("ok"))key(KeyEvent.KEYCODE_MEDIA_PAUSE);}
 /** Stops the music after so many minutes; 0 clears it, -1 means when this song ends. */
 void timer(int min){h.removeCallbacks(sleeper);sleepAt=0;endAt=null;if(min>0){sleepAt=System.currentTimeMillis()+min*60000L;h.postDelayed(sleeper,min*60000L);}else if(min<0&&!songs.title().isEmpty())endAt=songs.title();Keep.hold(this,"sleep",sleepAt>0||endAt!=null);js("window.APP&&APP.slept&&APP.slept()");}
 /** Opens the call line by itself when a car that only takes calls connects, if the owner chose that. A car that plays music normally is left alone. */
 void truck(){if(!auto||!shown||call.on||call.find()==null)return;for(android.media.AudioDeviceInfo d:am.getDevices(AudioManager.GET_DEVICES_OUTPUTS))if(d.getType()==android.media.AudioDeviceInfo.TYPE_BLUETOOTH_A2DP)return;line(true,false);}
 void line(boolean on,boolean other){if(on&&call.on&&call.other!=other)call.stop();String r=on?call.start(other):call.stop();if(wants){ear.stop();h.postDelayed(()->{if(wants)ear.start(call.on);},on?1200:300);}js("window.APP&&APP.called("+q(r)+")");}
 int[] streams(){return call.on?new int[]{AudioManager.STREAM_VOICE_CALL,AudioManager.STREAM_MUSIC}:new int[]{AudioManager.STREAM_MUSIC};}
 boolean go(Intent i){try{startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));return true;}catch(RuntimeException e){return false;}}
 void show(String app,String url){if(!go(new Intent(Intent.ACTION_VIEW,Uri.parse(url)).setPackage(app)))open(url,0);}
 /** Plays a song, artist, album or playlist. The player is asked quietly first; if nothing starts, its own search opens. */
 void find(String kind,String s){Bundle b=new Bundle();String f=kind.equals("artist")?MediaStore.Audio.Artists.ENTRY_CONTENT_TYPE:kind.equals("album")?MediaStore.Audio.Albums.ENTRY_CONTENT_TYPE:kind.equals("playlist")?MediaStore.Audio.Playlists.ENTRY_CONTENT_TYPE:"vnd.android.cursor.item/*";b.putString(MediaStore.EXTRA_MEDIA_FOCUS,f);b.putString(SearchManager.QUERY,s);if(kind.equals("artist"))b.putString(MediaStore.EXTRA_MEDIA_ARTIST,s);if(kind.equals("album"))b.putString(MediaStore.EXTRA_MEDIA_ALBUM,s);if(kind.equals("playlist"))b.putString("android.intent.extra.playlist",s);
  String was=songs.title();if(songs.search(s,b)){h.postDelayed(()->{if(shown&&(songs.title().equals(was)||!am.isMusicActive()))seek(s,b);},5000);}else seek(s,b);}
 void seek(String s,Bundle b){try{startActivity(new Intent(MediaStore.INTENT_ACTION_MEDIA_PLAY_FROM_SEARCH).setPackage(YTM).putExtras(b).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_LAUNCH_ADJACENT));}catch(RuntimeException e){open("https://music.youtube.com/search?q="+Uri.encode(s),Intent.FLAG_ACTIVITY_LAUNCH_ADJACENT);}}
 static String q(String s){return org.json.JSONObject.quote(s).replace("\u2028","\\u2028").replace("\u2029","\\u2029");}
 void js(String s){h.post(()->w.evaluateJavascript(s,null));}
 void key(int c){long t=SystemClock.uptimeMillis();am.dispatchMediaKeyEvent(new KeyEvent(t,t,KeyEvent.ACTION_DOWN,c,0));am.dispatchMediaKeyEvent(new KeyEvent(t,t,KeyEvent.ACTION_UP,c,0));}
 void vol(int d){int f=AudioManager.FLAG_SHOW_UI;for(int s:streams()){am.adjustStreamVolume(s,d,f);f=0;}}
 class Bridge{
  @JavascriptInterface public void mind(String id,String who,String path,String body){mind.ask(id,who,path,body);}
  @JavascriptInterface public boolean setKey(String who,String k){return who.matches("claude|openai|gemini|openrouter|groq|mistral|hf|other")&&vault.put("key."+who,k.trim());}
  /** Opens the sign-in page of OpenRouter; the answer comes back through MIND with this id. */
  @JavascriptInterface public boolean joinRouter(String id){String u=mind.join(id);if(u.isEmpty())return false;h.post(()->open(u,0));return true;}
  /** The AI that lives in the phone: state, get, stop, drop. */
  @JavascriptInterface public String local(String k,String id){return mind.local.act(k,id);}
  @JavascriptInterface public boolean hasKey(String who){return vault.has("key."+who);}
  @JavascriptInterface public boolean base(String u){return Mind.fine(u)&&vault.put("base.other",u);}
  @JavascriptInterface public boolean vault(String name,String v){return name.equals("account")&&vault.put(name,v);}
  @JavascriptInterface public String unvault(String name){return name.equals("account")?vault.get(name):"";}
  @JavascriptInterface public void server(String u){if(Mind.fine(u)){server=u;vault.put("server",u);h.post(()->mixed());}}
  @JavascriptInterface public boolean songAllowed(){return songs.allowed();}
  @JavascriptInterface public void songAsk(){h.post(()->{try{startActivity(new Intent("android.settings.ACTION_NOTIFICATION_LISTENER_SETTINGS"));}catch(RuntimeException e){}});}
  @JavascriptInterface public void songStart(){h.post(()->{songs.start();songs.again();});}
  @JavascriptInterface public long at(){return songs.at();}
  @JavascriptInterface public void seek(long ms){h.post(()->songs.seek(ms));}
  @JavascriptInterface public void cmd(String k){h.post(()->{switch(k){case"next":key(KeyEvent.KEYCODE_MEDIA_NEXT);break;case"back":key(KeyEvent.KEYCODE_MEDIA_PREVIOUS);break;case"rew":key(KeyEvent.KEYCODE_MEDIA_REWIND);break;case"fwd":key(KeyEvent.KEYCODE_MEDIA_FAST_FORWARD);break;case"play":key(KeyEvent.KEYCODE_MEDIA_PLAY);break;case"pause":key(KeyEvent.KEYCODE_MEDIA_PAUSE);break;case"toggle":key(KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE);break;case"up":vol(AudioManager.ADJUST_RAISE);break;case"down":vol(AudioManager.ADJUST_LOWER);break;}});}
  @JavascriptInterface public String ctl(String k,String v){return songs.ctl(k,v);}
  @JavascriptInterface public String musicMore(){return songs.more();}
  @JavascriptInterface public void level(int p){for(int s:streams())try{int lo=s==AudioManager.STREAM_VOICE_CALL&&Build.VERSION.SDK_INT>=28?am.getStreamMinVolume(s):0;am.setStreamVolume(s,Math.max(lo,Math.round(am.getStreamMaxVolume(s)*Math.max(0,Math.min(100,p))/100f)),0);}catch(RuntimeException e){}}
  @JavascriptInterface public int volume(){int s=streams()[0];return Math.round(100f*am.getStreamVolume(s)/am.getStreamMaxVolume(s));}
  @JavascriptInterface public void sleep(int min){h.post(()->timer(Math.min(720,min)));}
  @JavascriptInterface public String sleeping(){return endAt!=null?"song":sleepAt>0?String.valueOf(Math.max(1,Math.round((sleepAt-System.currentTimeMillis())/60000.))):"";}
  @JavascriptInterface public void look(String kind,String q){h.post(()->Main.this.find(kind,q));}
  @JavascriptInterface public void video(String q){h.post(()->{if(!go(new Intent(Intent.ACTION_SEARCH).setPackage(YT).putExtra("query",q)))open("https://www.youtube.com/results?search_query="+Uri.encode(q),0);});}
  @JavascriptInterface public void page(String k){h.post(()->{String m="https://music.youtube.com/",y="https://www.youtube.com/";switch(k){case"home":show(YTM,m);break;case"charts":show(YTM,m+"charts");break;case"new":show(YTM,m+"new_releases");break;case"explore":show(YTM,m+"explore");break;case"library":show(YTM,m+"library");break;case"liked":show(YTM,m+"playlist?list=LM");break;case"history":show(YTM,m+"history");break;case"ythome":show(YT,y);break;case"subs":show(YT,y+"feed/subscriptions");break;case"ythistory":show(YT,y+"feed/history");break;case"later":show(YT,y+"playlist?list=WL");break;}});}
  @JavascriptInterface public void pageOpen(String u){h.post(()->page.open(u));}
  @JavascriptInterface public void pageTv(int top,int end){h.post(()->page.tv(top,end));}
  @JavascriptInterface public boolean tvHas(String p){return p.matches("[a-z0-9.]{5,80}")&&getPackageManager().getLaunchIntentForPackage(p)!=null;}
  @JavascriptInterface public boolean tvApp(String p,String u){return tvHas(p)&&open(p,u,Intent.FLAG_ACTIVITY_LAUNCH_ADJACENT);}
  @JavascriptInterface public void tvWatch(String p){h.post(()->songs.only(p));}
  @JavascriptInterface public void tvTurn(boolean wide){h.post(()->turn(wide));}
  @JavascriptInterface public void tvOn(boolean y){h.post(()->{tvOn=y;if(y){getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);halves(half());}else{getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);turn(false);duck(false);}});}
  @JavascriptInterface public void duck(boolean y){h.post(()->Main.this.duck(y));}
  @JavascriptInterface public void pageHits(String t){h.post(()->page.hits(t));}
  @JavascriptInterface public boolean tvOverOk(){return android.provider.Settings.canDrawOverlays(Main.this);}
  @JavascriptInterface public void tvOverAsk(){h.post(()->go(new Intent(android.provider.Settings.ACTION_MANAGE_OVERLAY_PERMISSION,Uri.parse("package:"+getPackageName()))));}
  /** The couch in front of another app's full screen. No app name brings it home; no size keeps the one it has. */
  @JavascriptInterface public boolean tvOver(String p,String u,int wide,int tall){if(p.isEmpty()){h.post(()->{home();go(new Intent(Main.this,Main.class).addFlags(Intent.FLAG_ACTIVITY_REORDER_TO_FRONT));});return true;}if(!tvHas(p)||!tvOverOk())return false;h.post(()->{if(wide>0)front(wide,tall);open(p,u,0);});return true;}
  @JavascriptInterface public void tvOverFull(boolean y){h.post(()->{if(glass==null)return;WindowManager.LayoutParams l=(WindowManager.LayoutParams)glass.getLayoutParams();l.width=y?-1:glassW;l.height=y?-1:glassH;getSystemService(WindowManager.class).updateViewLayout(glass,l);});}
  @JavascriptInterface public void tvOverKeys(boolean y){h.post(()->{if(glass==null)return;WindowManager.LayoutParams l=(WindowManager.LayoutParams)glass.getLayoutParams();l.flags=y?l.flags&~WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE:l.flags|WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE;getSystemService(WindowManager.class).updateViewLayout(glass,l);});}
  @JavascriptInterface public void pageDo(String k){h.post(()->page.act(k));}
  @JavascriptInterface public void pageTap(double x,double y){h.post(()->page.tap(x,y));}
  @JavascriptInterface public void pageRun(String id,String code){h.post(()->page.run(id,code));}
  @JavascriptInterface public void pageGrab(String id,double x,double y,double w,double t){h.post(()->page.grab(id,x,y,w,t));}
  /** Pictures of a thing for sale, from the shop's own addresses, made small enough to study. The answer is a list, one text each. */
  @JavascriptInterface public void pagePics(String id,String urls){new Thread(()->{String s="[]";try{s=Store.pics(new org.json.JSONArray(urls)).toString();}catch(Exception e){}final String v=s;h.post(()->js("window.Play&&Play.got("+q(id)+","+q(v)+")"));}).start();}
  @JavascriptInterface public String pageShared(){String u=page.shared;page.shared="";return u;}
  @JavascriptInterface public void appInfo(){h.post(()->go(new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,Uri.parse("package:"+getPackageName()))));}
  @JavascriptInterface public void bluetooth(){h.post(()->go(new Intent(android.provider.Settings.ACTION_BLUETOOTH_SETTINGS)));}
  @JavascriptInterface public void callOther(){h.post(()->{if(Build.VERSION.SDK_INT>=31&&checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT)!=PackageManager.PERMISSION_GRANTED)requestPermissions(new String[]{Manifest.permission.BLUETOOTH_CONNECT},8);else line(true,true);});}
  @JavascriptInterface public void callTest(){h.post(()->call.test());}
  @JavascriptInterface public String callName(){return Call.name(call.find());}
  @JavascriptInterface public boolean truckAuto(){return auto;}
  @JavascriptInterface public void setTruckAuto(boolean on){auto=on;vault.put("truck.auto",on?"1":"");if(on)h.post(()->truck());}
  @JavascriptInterface public void find(String q){h.post(()->Main.this.find("any",q));}
  @JavascriptInterface public void web(){h.post(()->{call.stop();open(WEB,0);});}
  @JavascriptInterface public boolean playing(){return am.isMusicActive();}
  @JavascriptInterface public void listen(){h.post(()->{wants=true;if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED)ear.start(call.on);else requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},5);});}
  @JavascriptInterface public void quiet(){h.post(()->{wants=false;ear.stop();});}
  @JavascriptInterface public void call(boolean on){h.post(()->line(on,false));}
 }
 boolean tvOn;android.media.AudioFocusRequest soft;
 /** Another app's sound steps back while somebody here talks, and comes back after. Android does the lowering. */
 void duck(boolean y){if(y&&soft==null){android.media.AudioFocusRequest r=new android.media.AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK).setAudioAttributes(new android.media.AudioAttributes.Builder().setUsage(android.media.AudioAttributes.USAGE_ASSISTANCE_NAVIGATION_GUIDANCE).setContentType(android.media.AudioAttributes.CONTENT_TYPE_SPEECH).build()).build();if(am.requestAudioFocus(r)==AudioManager.AUDIOFOCUS_REQUEST_GRANTED)soft=r;}else if(!y&&soft!=null){am.abandonAudioFocusRequest(soft);soft=null;}}
 boolean half(){return isInMultiWindowMode();}
 void halves(boolean y){js("window.TV&&TV.half("+y+")");}
 @Override public void onMultiWindowModeChanged(boolean y,android.content.res.Configuration c){super.onMultiWindowModeChanged(y,c);halves(y);}
 /** The big screen: sideways, with the phone's own bars out of the way. */
 void turn(boolean wide){setRequestedOrientation(wide?android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE:android.content.pm.ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED);View v=getWindow().getDecorView();v.setSystemUiVisibility(wide?View.SYSTEM_UI_FLAG_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY:0);}
 /** A service's own app, in the other half of the screen where the phone allows it. */
 /** Holds the couch while it is in front of another app: a clear window along the bottom, no bigger than the couch itself. */
 android.widget.FrameLayout glass;int glassW,glassH;
 void front(int wide,int tall){if(glass!=null)return;float d=getResources().getDisplayMetrics().density;WindowManager.LayoutParams l=new WindowManager.LayoutParams(Math.round(wide*d),Math.round(tall*d),WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE|WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL|WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS|WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED,android.graphics.PixelFormat.TRANSLUCENT);glassW=l.width;glassH=l.height;l.gravity=Gravity.BOTTOM|Gravity.CENTER_HORIZONTAL;l.setTitle("U&I couch");
  android.widget.FrameLayout g=new android.widget.FrameLayout(this);page.removeView(w);w.setBackgroundColor(0);g.addView(w,new android.widget.FrameLayout.LayoutParams(-1,-1));try{getSystemService(WindowManager.class).addView(g,l);glass=g;js("window.TV&&TV.overed(true)");}catch(RuntimeException e){g.removeView(w);page.addView(w,new android.widget.FrameLayout.LayoutParams(-1,-1));js("window.TV&&TV.overed(false)");}}
 void home(){if(glass==null)return;android.widget.FrameLayout g=glass;glass=null;g.removeView(w);try{getSystemService(WindowManager.class).removeViewImmediate(g);}catch(RuntimeException e){}page.addView(w,new android.widget.FrameLayout.LayoutParams(-1,-1));js("window.TV&&TV.overed(false)");}
 boolean open(String p,String u,int side){int f=Intent.FLAG_ACTIVITY_NEW_TASK|side;try{if(u!=null&&u.startsWith("https://")){try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(u)).setPackage(p).addFlags(f));return true;}catch(RuntimeException e){}}Intent i=getPackageManager().getLaunchIntentForPackage(p);if(i==null)return false;startActivity(i.addFlags(f));return true;}catch(RuntimeException e){return false;}}
 void open(String u,int f){try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(u)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|f));}catch(RuntimeException e){}}
 @Override protected void onActivityResult(int r,int code,Intent d){if(r==7)chrome.picked(code,d);}
 @Override public void onRequestPermissionsResult(int r,String[] p,int[] g){if(r==6){boolean all=g.length>0;for(int x:g)all&=x==PackageManager.PERMISSION_GRANTED;chrome.camera(all);return;}if(r==8){if(g.length>0&&g[0]==PackageManager.PERMISSION_GRANTED)line(true,true);else js("window.APP&&APP.called('nearby')");return;}if(r!=5)return;if(g.length>0&&g[0]==PackageManager.PERMISSION_GRANTED){if(wants)ear.start(call.on);}else{wants=false;tell("err","not-allowed");}}
 @Override protected void onStart(){super.onStart();shown=true;home();h.postDelayed(()->truck(),2500);if(songs!=null)songs.start();if(w!=null)w.onResume();if(page!=null)page.awake(true);if(wants&&checkSelfPermission(Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED)ear.start(call.on);}
 @Override protected void onStop(){shown=false;duck(false);ear.stop();if(glass==null)w.onPause();page.awake(false);super.onStop();}
 @Override protected void onDestroy(){home();timer(0);Keep.off=null;ear.stop();call.stop();songs.stop();page.close();mind.local.stop();w.destroy();super.onDestroy();}
 @Override public void onBackPressed(){if(store.back())return;w.evaluateJavascript("!!(window.Play&&Play.back()||window.Social&&Social.back()||window.House&&House.back()||window.Pick&&Pick.close()||window.APP&&APP.shut&&APP.shut())",v->{if(!"true".equals(v))moveTaskToBack(true);});}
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
 static String type(String p){return p.endsWith(".html")||p.equals("/")?"text/html":p.endsWith(".js")||p.endsWith(".mjs")?"text/javascript":p.endsWith(".json")?"application/json":p.endsWith(".wasm")?"application/wasm":p.endsWith(".mp4")?"video/mp4":p.endsWith(".mp3")?"audio/mpeg":p.endsWith(".css")?"text/css":p.endsWith(".jpg")?"image/jpeg":p.endsWith(".woff2")?"font/woff2":p.endsWith(".webp")?"image/webp":"application/octet-stream";}
 @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest q){return !Main.HOST.equals(q.getUrl().getHost());}
}
