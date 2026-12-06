package org.kahns.content;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.Binder;
import android.os.Bundle;
import android.os.ParcelFileDescriptor;
import android.os.Process;
import java.io.FileNotFoundException;

/** Same-signed suite apps may copy a verified immutable pack, never mutate it. */
public final class ContentPackProvider extends ContentProvider {
    @Override public boolean onCreate(){return true;}
    private void trusted() {
        int caller=Binder.getCallingUid();
        if(caller!=Process.myUid()&&getContext().getPackageManager().checkSignatures(caller,Process.myUid())!=PackageManager.SIGNATURE_MATCH)
            throw new SecurityException("Only same-signed Kahn's apps can read this content pack.");
    }
    @Override public Bundle call(String method,String arg,Bundle extras){
        trusted();if(!"manifest".equals(method))throw new IllegalArgumentException("Unsupported content operation.");
        try{Bundle out=new Bundle();out.putString("manifest",ContentRepository.get(getContext()).manifest().toString());return out;}
        catch(Exception error){throw new IllegalStateException("Verified content is unavailable.",error);}
    }
    @Override public Cursor query(Uri uri,String[] projection,String selection,String[] args,String order){
        trusted();if(!"/manifest".equals(uri.getPath()))throw new IllegalArgumentException("Unsupported content query.");
        try{MatrixCursor out=new MatrixCursor(new String[]{"manifest"});out.addRow(new Object[]{ContentRepository.get(getContext()).manifest().toString()});return out;}
        catch(Exception error){throw new IllegalStateException("Verified content is unavailable.",error);}
    }
    @Override public ParcelFileDescriptor openFile(Uri uri,String mode)throws FileNotFoundException {
        trusted();if(!"r".equals(mode)||!"/pack".equals(uri.getPath()))throw new FileNotFoundException("Only read-only content-pack access is supported.");
        try{return ParcelFileDescriptor.open(ContentRepository.get(getContext()).activePack(),ParcelFileDescriptor.MODE_READ_ONLY);}
        catch(Exception error){throw new FileNotFoundException("Verified content pack is unavailable: "+error.getMessage());}
    }
    @Override public String getType(Uri uri){trusted();return "/pack".equals(uri.getPath())?"application/zip":"application/json";}
    @Override public Uri insert(Uri uri,ContentValues values){throw new UnsupportedOperationException("Content is read-only.");}
    @Override public int delete(Uri uri,String selection,String[] args){throw new UnsupportedOperationException("Content is read-only.");}
    @Override public int update(Uri uri,ContentValues values,String selection,String[] args){throw new UnsupportedOperationException("Content is read-only.");}
}
