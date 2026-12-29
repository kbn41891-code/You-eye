package com.face.toface;
import android.content.Intent;import android.net.Uri;import android.view.*;import android.webkit.*;import android.widget.FrameLayout;
/** The app's page, with room for a live web page behind it. The web page is a plain browser: it is given none of the app's own bridges, and may not use the camera, microphone, location or files. */
class Page extends FrameLayout{final Main a;WebView b;boolean use,passing;volatile String shared="";static final int BAR=56;
 Page(Main m){super(m);a=m;setFitsSystemWindows(true);setBackgroundColor(0xFF141A2C);addView(m.w,new LayoutParams(-1,-1));}
 static boolean fine(Uri u){String s=u.getScheme(),h=u.getHost();return s!=null&&h!=null&&(s.equalsIgnoreCase("https")||s.equalsIgnoreCase("http"))&&!h.equalsIgnoreCase(Main.HOST);}
 void open(String u){if(u==null||!fine(Uri.parse(u)))return;if(b==null)make();b.loadUrl(u);}
 private void make(){b=new WebView(a);WebSettings s=b.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setUseWideViewPort(true);s.setLoadWithOverviewMode(true);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
  b.setWebViewClient(new WebViewClient(){@Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest q){return !fine(q.getUrl());}@Override public void doUpdateVisitedHistory(WebView v,String u,boolean r){tell();}@Override public void onPageFinished(WebView v,String u){tell();}
   @Override public boolean onRenderProcessGone(WebView v,RenderProcessGoneDetail d){if(v==b){close();a.js("window.Play&&Play.back()");}return true;}});
  b.setWebChromeClient(new WebChromeClient(){@Override public void onReceivedTitle(WebView v,String t){tell();}});
  LayoutParams p=new LayoutParams(-1,-1);p.topMargin=Math.round(BAR*getResources().getDisplayMetrics().density);addView(b,0,p);a.w.setBackgroundColor(0);}
 void tell(){if(b==null)return;try{a.js("window.Play&&Play.paged("+new org.json.JSONObject().put("url",String.valueOf(b.getUrl())).put("title",String.valueOf(b.getTitle())).put("back",b.canGoBack())+")");}catch(org.json.JSONException e){}}
 void act(String k){if(b==null)return;switch(k){case"use":use=true;break;case"people":use=false;keys();a.w.requestFocus();break;case"back":if(b.canGoBack())b.goBack();break;case"close":close();break;}}
 /** Runs one of the room's own small scripts in the web page: what pictures are there, dim one, follow a link, scroll. The answer is text the page could have made up, so it goes on as a quoted string. */
 void run(String id,String code){if(b==null){got(id,"");return;}b.evaluateJavascript(code,v->{String s="";try{Object o=new org.json.JSONTokener(v==null?"null":v).nextValue();if(o instanceof String)s=(String)o;}catch(org.json.JSONException e){}got(id,s.length()>60000?"":s);});}
 private void got(String id,String s){a.js("window.Play&&Play.got("+Main.q(id)+","+Main.q(s)+")");}
 /** A picture of one part of the web page, given as fractions of what is on show. */
 void grab(String id,double x,double y,double w,double t){if(b==null||!(w>0&&t>0)){got(id,"");return;}int W=b.getWidth(),H=b.getHeight(),l=(int)Math.max(0,x*W),u=(int)Math.max(0,y*H),r=(int)Math.min(W,(x+w)*W),d=(int)Math.min(H,(y+t)*H);if(r-l<8||d-u<8){got(id,"");return;}
  try{android.graphics.Bitmap m=android.graphics.Bitmap.createBitmap(r-l,d-u,android.graphics.Bitmap.Config.ARGB_8888);android.graphics.Canvas c=new android.graphics.Canvas(m);c.drawColor(-1);c.translate(-l-b.getScrollX(),-u-b.getScrollY());b.draw(c);java.io.ByteArrayOutputStream o=new java.io.ByteArrayOutputStream();m.compress(android.graphics.Bitmap.CompressFormat.JPEG,90,o);m.recycle();got(id,"data:image/jpeg;base64,"+android.util.Base64.encodeToString(o.toByteArray(),2));}catch(RuntimeException|OutOfMemoryError e){got(id,"");}}
 private void keys(){((android.view.inputmethod.InputMethodManager)a.getSystemService(android.content.Context.INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(getWindowToken(),0);}
 void close(){use=false;passing=false;if(b==null)return;WebView x=b;b=null;keys();removeView(x);x.stopLoading();x.destroy();a.w.setBackgroundColor(0xFF141A2C);}
 void awake(boolean on){if(b!=null){if(on)b.onResume();else b.onPause();}}
 /** While the page is in use, a finger that lands below the bar goes to it, right through the people. */
 @Override public boolean dispatchTouchEvent(MotionEvent e){if(e.getActionMasked()==MotionEvent.ACTION_DOWN)passing=use&&b!=null&&e.getY()>b.getTop();if(!passing||b==null)return super.dispatchTouchEvent(e);if(e.getActionMasked()==MotionEvent.ACTION_DOWN)b.requestFocus();MotionEvent m=MotionEvent.obtain(e);m.offsetLocation(-b.getLeft(),-b.getTop());b.dispatchTouchEvent(m);m.recycle();return true;}
 /** A page shared from another browser. true: there was one */
 boolean take(Intent i){if(i==null||!Intent.ACTION_SEND.equals(i.getAction()))return false;String t=i.getStringExtra(Intent.EXTRA_TEXT);if(t==null)return false;java.util.regex.Matcher m=java.util.regex.Pattern.compile("https?://\\S+").matcher(t);if(!m.find()||!fine(Uri.parse(m.group())))return false;shared=m.group();i.setAction(Intent.ACTION_MAIN);return true;}
}
