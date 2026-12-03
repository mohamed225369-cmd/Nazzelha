#!/usr/bin/env python3
from pathlib import Path
import sys
project=Path(sys.argv[1]); here=Path(__file__).resolve().parent
main=project/"app/src/main";java=main/"java/com/clipshelf/app"
def edit(s,a,b):
    if s.count(a)!=1: raise SystemExit("Quick Capture anchor not unique: "+a[:150])
    return s.replace(a,b,1)
(java/"QuickCapture.kt").write_text((here/"overlays/QuickCapture.kt").read_text(encoding="utf-8"),encoding="utf-8")
p=java/"MainActivity.kt";s=p.read_text(encoding="utf-8")
s=edit(s,'''        if (savedInstanceState == null) handleShare(intent)
        QueueStore.listen(queueListener)
        showTab(Workspace.tab)
        appUpdates.autoCheck()''','''        val shared = savedInstanceState == null && handleShare(intent)
        QueueStore.listen(queueListener)
        showTab(Workspace.tab)
        if(shared) notifySharedLink() else appUpdates.autoCheck()''')
s=edit(s,'''    override fun onNewIntent(intent: Intent) { super.onNewIntent(intent); setIntent(intent); if (intent.action == Intent.ACTION_SEND) linkInput = null; handleShare(intent); showTab(Workspace.tab) }''','''    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent); setIntent(intent)
        if(intent.action==Intent.ACTION_SEND) {
            if(handleShare(intent)) { showTab(0);notifySharedLink() }
        } else showTab(Workspace.tab)
    }''')
s=edit(s,'''    private fun handleShare(intent: Intent?) {
        if (intent?.action == Intent.ACTION_SEND) {
            intent.getStringExtra(Intent.EXTRA_TEXT)?.let { PlatformLinks.resolve(it)?.url }?.let { Workspace.link = it; Workspace.tab = 0; Workspace.editingLink = true }
        }
    }''','''    private fun handleShare(intent: Intent?): Boolean {
        if(intent?.action!=Intent.ACTION_SEND) return false
        val link=runCatching { QuickShare.sharedText(intent)?.let(PlatformLinks::resolve) }.getOrNull()
        if(link==null) {
            Toast.makeText(this,"المشاركة لا تحتوي على رابط فيديو مدعوم.",Toast.LENGTH_LONG).show()
            return false
        }
        if(busy || QueueStore.running) {
            Toast.makeText(this,"فيه عملية شغالة. شارك الرابط مرة أخرى بعد انتهائها.",Toast.LENGTH_LONG).show()
            return false
        }
        linkInput=null
        Workspace.link=link.url;Workspace.tab=0;Workspace.editingLink=true
        Workspace.playlist=QuickShare.isPlaylist(link.url)
        return true
    }
    private fun notifySharedLink() {
        // The explicit user share supplies the URL; do not download without confirmation.
        status?.text="تم استيراد الرابط · اضغط تحميل لعرض الجودات"
        Toast.makeText(this,"تم استيراد الرابط",Toast.LENGTH_SHORT).show()
    }
    private fun quickBubbleSettings() {
        val running=QuickBubbleService.running
        val granted=android.provider.Settings.canDrawOverlays(this)
        val dialog=AlertDialog.Builder(this).setTitle("الأيقونة العائمة")
            .setMessage(if(running) "الأيقونة شغالة. اضغط عليها لاستيراد رابط من الحافظة أو حرّكها لأي مكان على الشاشة."
                else "اختصار اختياري فوق التطبيقات. يقرأ رابط الحافظة فقط بعد ضغطك على الأيقونة. لا يقرأ الشاشة أو نشاط التطبيقات الأخرى.")
            .setNegativeButton("رجوع",null)
        if(running) dialog.setPositiveButton("إيقاف الأيقونة"){_,_->
            stopService(Intent(this,QuickBubbleService::class.java))
            Toast.makeText(this,"تم إيقاف الأيقونة",Toast.LENGTH_SHORT).show()
        } else if(!granted) dialog.setPositiveButton("السماح بالظهور"){_,_->
            runCatching { startActivity(Intent(android.provider.Settings.ACTION_MANAGE_OVERLAY_PERMISSION,Uri.parse("package:"+packageName))) }
            Toast.makeText(this,"بعد السماح، ارجع للإعدادات واضغط تشغيل الأيقونة.",Toast.LENGTH_LONG).show()
        } else dialog.setPositiveButton("تشغيل الأيقونة"){_,_->
            runCatching { startForegroundService(Intent(this,QuickBubbleService::class.java)) }
                .onFailure{Toast.makeText(this,"تعذر تشغيل الأيقونة",Toast.LENGTH_LONG).show()}
        }
        dialog.showBranded()
    }''')
s=edit(s,'''        content.addView(settingsRow("تحديثات التطبيق","refresh"){appUpdates.settings()},lp(-1,56,8))''','''        content.addView(settingsRow("الأيقونة العائمة","info"){quickBubbleSettings()},lp(-1,56,8))
        content.addView(settingsRow("تحديثات التطبيق","refresh"){appUpdates.settings()},lp(-1,56,8))''')
p.write_text(s,encoding="utf-8")
p=main/"AndroidManifest.xml";s=p.read_text(encoding="utf-8")
s=edit(s,'    <uses-permission android:name="android.permission.INTERNET" />','''    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE" />''')
s=edit(s,'android:name=".MainActivity" android:exported="true"','android:name=".MainActivity" android:exported="true" android:launchMode="singleTop"')
s=edit(s,'<data android:mimeType="text/plain"/>','<data android:mimeType="text/plain"/><data android:mimeType="text/html"/>')
s=edit(s,'        <service android:name=".DownloadService"','''        <activity android:name=".QuickCaptureActivity" android:exported="false" android:excludeFromRecents="true" android:launchMode="singleTop" android:theme="@android:style/Theme.Material.Dialog.NoActionBar" />
        <service android:name=".QuickBubbleService" android:exported="false" android:foregroundServiceType="specialUse">
            <property android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE" android:value="User-started visible draggable quick capture shortcut; stops on explicit request" />
        </service>
        <service android:name=".DownloadService"''')
p.write_text(s,encoding="utf-8")
p=project/"app/build.gradle.kts";s=p.read_text(encoding="utf-8")
s=edit(s,'versionCode = 14','versionCode = 15')
s=edit(s,'versionName = "0.5.9"','versionName = "0.6.0"')
p.write_text(s,encoding="utf-8")
print("Installed opt-in Quick Capture bubble and direct share import for v0.6.0")
