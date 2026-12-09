package org.voicepractice.suite;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.view.WindowManager;
import android.webkit.*;
import androidx.webkit.WebViewAssetLoader;
import java.io.ByteArrayInputStream;
import java.io.IOException;

/** Offline practice surface. Only packaged assets may load; no network permission. */
public final class PracticeActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final int PICK_AUDIO = 21, AUDIO_PERMISSION = 22;
    private WebView view;
    private ValueCallback<Uri[]> picker;
    private PermissionRequest mic;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        view = new WebView(this);
        setContentView(view);
        view.setOnApplyWindowInsetsListener((v, insets) -> {
            v.setPadding(insets.getSystemWindowInsetLeft(), insets.getSystemWindowInsetTop(),
                    insets.getSystemWindowInsetRight(), insets.getSystemWindowInsetBottom());
            return insets;
        });
        view.getSettings().setJavaScriptEnabled(true);
        view.getSettings().setAllowFileAccess(false);
        view.getSettings().setAllowContentAccess(false);
        view.getSettings().setDomStorageEnabled(false);
        WebViewAssetLoader loader = new WebViewAssetLoader.Builder().addPathHandler("/assets/", path -> {
            if (!path.matches("(index\\.html|practice\\.css|practice\\.mjs|signal\\.mjs)")) return blocked();
            String mime = path.endsWith(".mjs") ? "text/javascript" : path.endsWith(".css") ? "text/css" : "text/html";
            try { return new WebResourceResponse(mime, "utf-8", getAssets().open(path)); }
            catch (IOException ex) { return blocked(); }
        }).build();
        view.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest request) { return true; }
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                WebResourceResponse result = loader.shouldInterceptRequest(r.getUrl());
                return result == null ? blocked() : result;
            }
        });
        view.setWebChromeClient(new WebChromeClient() {
            @Override public void onPermissionRequest(PermissionRequest r) {
                if (mic != null || !"https".equals(r.getOrigin().getScheme()) ||
                    !HOST.equals(r.getOrigin().getHost()) || r.getResources().length != 1 ||
                    !PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(r.getResources()[0])) { r.deny(); return; }
                mic = r;
                if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED) finishMic(true);
                else requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, AUDIO_PERMISSION);
            }
            @Override public void onPermissionRequestCanceled(PermissionRequest r) { if(mic==r) mic=null; }
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (picker != null) picker.onReceiveValue(null);
                picker = callback;
                Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("audio/*");
                try { startActivityForResult(intent, PICK_AUDIO); }
                catch (android.content.ActivityNotFoundException ex) { picker.onReceiveValue(null); picker=null; }
                return true;
            }
        });
        view.loadUrl("https://"+HOST+"/assets/index.html");
    }
    private static WebResourceResponse blocked() {
        return new WebResourceResponse("text/plain", "utf-8", 404, "Unavailable", null, new ByteArrayInputStream(new byte[0]));
    }
    private void finishMic(boolean allowed) {
        if(mic == null) return;
        if(allowed) mic.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE}); else mic.deny();
        mic=null;
    }
    @Override public void onRequestPermissionsResult(int code, String[] names, int[] values) {
        super.onRequestPermissionsResult(code,names,values);
        if(code==AUDIO_PERMISSION) finishMic(values.length==1 && values[0]==PackageManager.PERMISSION_GRANTED);
    }
    @Override protected void onActivityResult(int code,int result,Intent data) {
        super.onActivityResult(code,result,data);
        if(code!=PICK_AUDIO || picker==null) return;
        Uri uri = result==RESULT_OK && data!=null ? data.getData() : null;
        picker.onReceiveValue(uri!=null && "content".equals(uri.getScheme()) ? new Uri[]{uri} : null);
        picker=null;
    }
    @Override protected void onDestroy() {
        finishMic(false);
        if(picker!=null) picker.onReceiveValue(null);
        view.destroy(); super.onDestroy();
    }
}
