package com.clipshelf.app

import android.app.Activity
import android.app.AlertDialog
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.ClipboardManager
import android.content.Intent
import android.content.res.Configuration
import android.content.pm.ServiceInfo
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.IBinder
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.ViewConfiguration
import android.view.WindowManager
import android.widget.ImageView
import android.widget.Toast
import kotlin.math.abs

/** Only text explicitly shared with us, or text read once in a focused, user-opened Activity. */
internal object QuickShare {
    fun sharedText(intent: Intent): String? {
        if (intent.action != Intent.ACTION_SEND) return null
        if (intent.type?.startsWith("text/") != true) return null
        val text = intent.getCharSequenceExtra(Intent.EXTRA_TEXT)?.toString()
        return text ?: intent.clipData?.takeIf {
            it.description.hasMimeType("text/plain") || it.description.hasMimeType("text/html")
        }?.takeIf { it.itemCount > 0 }?.getItemAt(0)?.text?.toString()
    }
    fun isPlaylist(url: String): Boolean = runCatching {
        Uri.parse(url).path == "/playlist"
    }.getOrDefault(false)
    fun openMain(activity: Activity, url: String) {
        activity.startActivity(Intent(activity, MainActivity::class.java).apply {
            action = Intent.ACTION_SEND
            type = "text/plain"
            putExtra(Intent.EXTRA_TEXT, url)
            addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)
        })
        activity.finish()
    }
}

/** Non-exported entry point: no clipboard listeners, polling, screen capture or accessibility. */
class QuickCaptureActivity : Activity() {
    private var handled = false
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setFinishOnTouchOutside(true)
    }
    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (!hasFocus || handled || isFinishing) return
        handled = true
        val text = runCatching {
            val clip = getSystemService(ClipboardManager::class.java)?.primaryClip
            clip?.takeIf { it.itemCount > 0 && (it.description.hasMimeType("text/plain") || it.description.hasMimeType("text/html")) }
                ?.getItemAt(0)?.text?.toString()
        }.getOrNull()
        val link = text?.let(PlatformLinks::resolve)
        val dialog = AlertDialog.Builder(this).setTitle("نزّلها · Quick Capture")
            .setMessage(if (link != null) "تم العثور على رابط من الحافظة · "+link.platform.label+"\n\n"+link.url
                else "مفيش رابط فيديو مدعوم في الحافظة.\nافتح مشاركة الفيديو من التطبيق اللي بتتفرج فيه واختار نزّلها. الرابط هيوصل مباشرة من غير نسخ.")
            .setNegativeButton("رجوع") { _, _ -> finish() }
            .setNeutralButton("إخفاء الأيقونة") { _, _ ->
                stopService(Intent(this, QuickBubbleService::class.java)); finish()
            }
        if (link != null) dialog.setPositiveButton("عرض الجودات") { _, _ -> QuickShare.openMain(this, link.url) }
        else dialog.setPositiveButton("فتح نزّلها") { _, _ ->
            startActivity(Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)); finish()
        }
        dialog.create().apply { setOnDismissListener { finish() }; show() }
    }
}

/** User-started, user-stoppable overlay; it never reads the foreground app or clipboard. */
class QuickBubbleService : Service() {
    companion object {
        @Volatile var running = false
            private set
        private const val STOP = "com.clipshelf.app.STOP_QUICK_BUBBLE"
        private const val CHANNEL = "quick_capture_bubble"
        private const val NOTIFICATION_ID = 4369
    }
    private var bubble: ImageView? = null
    private var params: WindowManager.LayoutParams? = null
    private val manager by lazy { getSystemService(WindowManager::class.java) }
    private fun dp(n: Int) = (n*resources.displayMetrics.density+0.5f).toInt()
    override fun onBind(intent: Intent?): IBinder? = null
    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == STOP || !Settings.canDrawOverlays(this)) { stopSelf(); return START_NOT_STICKY }
        if (bubble != null) return START_NOT_STICKY
        try {
            val notifications = getSystemService(NotificationManager::class.java)
            notifications.createNotificationChannel(NotificationChannel(CHANNEL,"الأيقونة العائمة",NotificationManager.IMPORTANCE_LOW))
            val hide = PendingIntent.getService(this, 11, Intent(this, QuickBubbleService::class.java).setAction(STOP),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
            val open = PendingIntent.getActivity(this, 12, Intent(this, QuickCaptureActivity::class.java),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
            val notification = Notification.Builder(this,CHANNEL).setSmallIcon(R.drawable.ic_logo)
                .setContentTitle("Nazzelha · الأيقونة العائمة")
                .setContentText("اضغط لاستيراد رابط أو أوقف الأيقونة")
                .setContentIntent(open).setOngoing(true)
                .addAction(Notification.Action.Builder(null,"إيقاف",hide).build()).build()
            if (Build.VERSION.SDK_INT >= 34) startForeground(NOTIFICATION_ID,notification,ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
            else startForeground(NOTIFICATION_ID,notification)
            addBubble()
            running = true
        } catch (_: Exception) {
            Toast.makeText(this,"تعذر تشغيل الأيقونة العائمة. تحقق من الصلاحية.",Toast.LENGTH_LONG).show()
            stopSelf()
        }
        return START_NOT_STICKY
    }
    private fun addBubble() {
        val size = dp(60)
        val bounds = resources.displayMetrics
        val prefs = getSharedPreferences("quick_bubble",MODE_PRIVATE)
        val p = WindowManager.LayoutParams(size,size,WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            PixelFormat.TRANSLUCENT).apply {
            gravity = Gravity.TOP or Gravity.LEFT
            x = prefs.getInt("x",bounds.widthPixels-size-dp(12)).coerceIn(0,(bounds.widthPixels-size).coerceAtLeast(0))
            y = prefs.getInt("y",bounds.heightPixels/3).coerceIn(0,(bounds.heightPixels-size).coerceAtLeast(0))
            title = "NazzelhaBubble"
        }
        val icon = ImageView(this).apply {
            setImageResource(R.drawable.ic_logo)
            setPadding(dp(9),dp(9),dp(9),dp(9))
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(Color.rgb(20,25,31));setStroke(dp(2),Color.rgb(255,128,117))
            }
            contentDescription = "Nazzelha · استيراد الرابط"
            elevation = dp(6).toFloat()
            isClickable = true
            setOnClickListener {
                if (!Settings.canDrawOverlays(this@QuickBubbleService)) { stopSelf();return@setOnClickListener }
                runCatching {
                    startActivity(Intent(this@QuickBubbleService,QuickCaptureActivity::class.java)
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP))
                }.onFailure { Toast.makeText(this@QuickBubbleService,"افتح نزّلها من قائمة المشاركة.",Toast.LENGTH_SHORT).show() }
            }
        }
        val slop = ViewConfiguration.get(this).scaledTouchSlop
        var startX=0;var startY=0;var fingerX=0f;var fingerY=0f;var moved=false
        icon.setOnTouchListener { v,event ->
            when(event.actionMasked) {
                MotionEvent.ACTION_DOWN -> { startX=p.x;startY=p.y;fingerX=event.rawX;fingerY=event.rawY;moved=false;true }
                MotionEvent.ACTION_MOVE -> {
                    val dx=event.rawX-fingerX;val dy=event.rawY-fingerY
                    if(abs(dx)>slop || abs(dy)>slop) moved=true
                    if(moved) {
                        val m=resources.displayMetrics
                        p.x=(startX+dx.toInt()).coerceIn(0,(m.widthPixels-size).coerceAtLeast(0))
                        p.y=(startY+dy.toInt()).coerceIn(0,(m.heightPixels-size).coerceAtLeast(0))
                        runCatching { manager.updateViewLayout(icon,p) }
                    };true
                }
                MotionEvent.ACTION_UP -> {
                    if(moved) prefs.edit().putInt("x",p.x).putInt("y",p.y).apply() else v.performClick()
                    true
                }
                MotionEvent.ACTION_CANCEL -> true
                else -> false
            }
        }
        manager.addView(icon,p);bubble=icon;params=p
    }
    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        val p=params?:return;val icon=bubble?:return;val m=resources.displayMetrics
        p.x=p.x.coerceIn(0,(m.widthPixels-p.width).coerceAtLeast(0))
        p.y=p.y.coerceIn(0,(m.heightPixels-p.height).coerceAtLeast(0))
        runCatching { manager.updateViewLayout(icon,p) }
    }
    override fun onDestroy() {
        running=false
        bubble?.let { runCatching { manager.removeViewImmediate(it) } }
        bubble=null;params=null
        stopForeground(STOP_FOREGROUND_REMOVE)
        super.onDestroy()
    }
}
