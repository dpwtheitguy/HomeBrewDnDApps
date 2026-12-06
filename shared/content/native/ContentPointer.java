package org.kahns.content;

import android.util.AtomicFile;
import org.json.JSONObject;
import java.io.*;

/** Tiny atomic, non-backed-up selector; never contains player data. */
final class ContentPointer {
    private final AtomicFile file;
    ContentPointer(File path){file=new AtomicFile(path);}
    private synchronized JSONObject read(){
        if(!file.getBaseFile().exists()&&!new File(file.getBaseFile().getPath()+".bak").exists())return new JSONObject();
        try(InputStream in=file.openRead();ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] b=new byte[1024];int n;while((n=in.read(b))!=-1){if(out.size()+n>8192)throw new IOException("Invalid content selector size.");out.write(b,0,n);}return new JSONObject(out.toString("UTF-8"));
        }catch(Exception error){throw new IllegalStateException("The content selector could not be read. Player saves were not changed.",error);}
    }
    synchronized String getString(String key,String fallback){return read().optString(key,fallback);}
    synchronized Editor edit(){return new Editor(read());}
    final class Editor {
        private final JSONObject value;
        Editor(JSONObject value){this.value=value;}
        Editor putString(String key,String text){try{value.put(key,text);}catch(Exception error){throw new IllegalArgumentException(error);}return this;}
        boolean commit(){synchronized(ContentPointer.this){FileOutputStream out=null;try{File parent=file.getBaseFile().getParentFile();if(!parent.isDirectory()&&!parent.mkdirs())throw new IOException("Content selector storage is unavailable.");out=file.startWrite();out.write(value.toString().getBytes("UTF-8"));file.finishWrite(out);return true;}catch(Exception error){if(out!=null)file.failWrite(out);return false;}}}
    }
}
