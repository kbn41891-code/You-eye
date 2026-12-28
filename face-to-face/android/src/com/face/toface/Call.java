package com.face.toface;
import android.content.Context;import android.media.*;import android.os.Build;
/** Plays the phone's sound through a Bluetooth device that only takes calls, by opening the same channel a call uses. */
class Call{final AudioManager am;boolean on;AudioTrack hush;Call(Context c,AudioManager a){am=a;}
 static boolean bt(AudioDeviceInfo d){int t=d.getType();return t==AudioDeviceInfo.TYPE_BLUETOOTH_SCO||t==26/*BLE headset*/||t==23/*hearing aid*/;}
 String start(){if(on)return"on";try{
   if(Build.VERSION.SDK_INT>=31){AudioDeviceInfo f=null;for(AudioDeviceInfo d:am.getAvailableCommunicationDevices())if(bt(d)){f=d;break;}if(f==null)return"none";am.setMode(AudioManager.MODE_IN_COMMUNICATION);if(!am.setCommunicationDevice(f)){am.setMode(AudioManager.MODE_NORMAL);return"refused";}}
   else{boolean f=false;for(AudioDeviceInfo d:am.getDevices(AudioManager.GET_DEVICES_OUTPUTS))f|=bt(d);if(!f)return"none";if(!am.isBluetoothScoAvailableOffCall())return"refused";am.setMode(AudioManager.MODE_IN_COMMUNICATION);am.startBluetoothSco();am.setBluetoothScoOn(true);}
   keep();on=true;return"on";}catch(RuntimeException e){stop();return"refused";}}
 // Android closes a call channel that carries no call sound, so silence is played on it.
 void keep(){hush=new AudioTrack.Builder().setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_VOICE_COMMUNICATION).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build()).setAudioFormat(new AudioFormat.Builder().setSampleRate(16000).setEncoding(AudioFormat.ENCODING_PCM_16BIT).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build()).setBufferSizeInBytes(32000).setTransferMode(AudioTrack.MODE_STATIC).build();hush.write(new short[16000],0,16000);hush.setLoopPoints(0,16000,-1);hush.play();}
 String stop(){on=false;if(hush!=null){try{hush.stop();}catch(RuntimeException e){}hush.release();hush=null;}try{if(Build.VERSION.SDK_INT>=31)am.clearCommunicationDevice();else{am.setBluetoothScoOn(false);am.stopBluetoothSco();}am.setMode(AudioManager.MODE_NORMAL);}catch(RuntimeException e){}return"off";}
}
