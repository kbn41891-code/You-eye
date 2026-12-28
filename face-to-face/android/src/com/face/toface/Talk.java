package com.face.toface;
import android.bluetooth.*;import android.content.Context;import android.util.Log;import java.util.List;
/** Opens the car's voice-command line, for cars that ignore a call they didn't expect. */
class Talk implements BluetoothProfile.ServiceListener{final Context c;BluetoothHeadset hs;BluetoothDevice d;boolean want;Talk(Context x){c=x;}
 void start(){want=true;try{if(hs!=null)go();else{BluetoothManager m=(BluetoothManager)c.getSystemService(Context.BLUETOOTH_SERVICE);if(m!=null&&m.getAdapter()!=null)m.getAdapter().getProfileProxy(c,this,BluetoothProfile.HEADSET);}}catch(RuntimeException e){Log.w("FACE","talk",e);}}
 void go(){try{List<BluetoothDevice> l=hs.getConnectedDevices();if(!l.isEmpty()){d=l.get(0);hs.startVoiceRecognition(d);}}catch(RuntimeException e){Log.w("FACE","talk",e);}}
 void stop(){want=false;try{if(hs!=null&&d!=null)hs.stopVoiceRecognition(d);}catch(RuntimeException e){}d=null;}
 @Override public void onServiceConnected(int p,BluetoothProfile x){hs=(BluetoothHeadset)x;if(want)go();}
 @Override public void onServiceDisconnected(int p){hs=null;}}
