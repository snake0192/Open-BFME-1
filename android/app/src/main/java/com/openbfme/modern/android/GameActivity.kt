package com.openbfme.modern.android

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.os.Bundle
import android.view.InputDevice
import android.view.MotionEvent
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.view.View
import android.widget.FrameLayout
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity

class GameActivity : AppCompatActivity(), SurfaceHolder.Callback {
    private lateinit var surfaceView: SurfaceView
    private lateinit var hudText: TextView
    private lateinit var audioManager: AudioManager
    private lateinit var dataManager: GameDataManager
    private lateinit var settingsRepo: SettingsRepository
    private var audioFocusRequest: AudioFocusRequest? = null
    private var paused = false
    private var cursorX = 960f
    private var cursorY = 540f
    private var boxSelecting = false
    private var boxStartX = 0f
    private var boxStartY = 0f
    private var lastFrameNs = System.nanoTime()
    private var measuredFps = 0f

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        dataManager = GameDataManager(this)
        settingsRepo = SettingsRepository(this)
        audioManager = getSystemService(Context.AUDIO_SERVICE) as AudioManager

        val container = FrameLayout(this)
        surfaceView = SurfaceView(this).apply {
            holder.addCallback(this@GameActivity)
        }
        container.addView(surfaceView)

        hudText = TextView(this).apply {
            setTextColor(Color.WHITE)
            setBackgroundColor(0x99000000.toInt())
            setPadding(16, 12, 16, 12)
            textSize = 12f
        }
        container.addView(hudText)
        setContentView(container)

        requestAudioFocus()
        updateHud()
    }

    private fun requestAudioFocus() {
        val req = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_GAME)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                    .build()
            )
            .setOnAudioFocusChangeListener { change ->
                paused = (change == AudioManager.AUDIOFOCUS_LOSS || change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT)
            }
            .build()
        audioFocusRequest = req
        audioManager.requestAudioFocus(req)
    }

    override fun onPause() {
        super.onPause()
        paused = true
    }

    override fun onResume() {
        super.onResume()
        paused = false
        updateHud()
    }

    override fun onDestroy() {
        audioFocusRequest?.let { audioManager.abandonAudioFocusRequest(it) }
        super.onDestroy()
    }

    override fun surfaceCreated(holder: SurfaceHolder) {
        drawFrame(holder)
    }

    override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {
        NativeBridge.nativeSetViewport(width, height)
        cursorX = width * 0.5f
        cursorY = height * 0.5f
        drawFrame(holder)
    }

    override fun surfaceDestroyed(holder: SurfaceHolder) {
        paused = true
    }

    override fun onGenericMotionEvent(event: MotionEvent): Boolean {
        if ((event.source and InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK &&
            event.action == MotionEvent.ACTION_MOVE
        ) {
            val lx = event.getAxisValue(MotionEvent.AXIS_X)
            val ly = event.getAxisValue(MotionEvent.AXIS_Y)
            val rx = event.getAxisValue(MotionEvent.AXIS_Z)
            val ry = event.getAxisValue(MotionEvent.AXIS_RZ)
            val lt = event.getAxisValue(MotionEvent.AXIS_LTRIGGER)
            val rt = event.getAxisValue(MotionEvent.AXIS_RTRIGGER)
            val res = NativeBridge.nativeUpdateGamepad(lx, ly, rx, ry, lt, rt, 0.016f)
            cursorX = res[0]
            cursorY = res[1]
            boxSelecting = res[5] > 0.5f
            drawFrame(surfaceView.holder)
            return true
        }
        return super.onGenericMotionEvent(event)
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        val action = when (event.actionMasked) {
            MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN -> 0
            MotionEvent.ACTION_MOVE -> 1
            else -> 2
        }
        val res = NativeBridge.nativeUpdateTouch(action, event.x, event.y, event.pointerCount, 0f)
        cursorX = res[0]
        cursorY = res[1]
        boxStartX = res[2]
        boxStartY = res[3]
        boxSelecting = res[4] > 0.5f
        drawFrame(surfaceView.holder)
        return true
    }

    private fun drawFrame(holder: SurfaceHolder) {
        if (paused) return
        val canvas: Canvas = holder.lockCanvas() ?: return
        try {
            val now = System.nanoTime()
            val dt = (now - lastFrameNs) / 1_000_000_000f
            lastFrameNs = now
            if (dt > 0f) measuredFps = 1f / dt

            canvas.drawColor(0xFF101820.toInt())
            val paint = Paint(Paint.ANTI_ALIAS_FLAG)

            if (boxSelecting) {
                paint.style = Paint.Style.STROKE
                paint.strokeWidth = 3f
                paint.color = 0xFF66FF99.toInt()
                canvas.drawRect(
                    minOf(boxStartX, cursorX), minOf(boxStartY, cursorY),
                    maxOf(boxStartX, cursorX), maxOf(boxStartY, cursorY),
                    paint
                )
            }

            paint.style = Paint.Style.FILL
            paint.color = 0xFFFFD700.toInt()
            canvas.drawCircle(cursorX, cursorY, 10f, paint)
        } finally {
            holder.unlockCanvasAndPost(canvas)
        }
        updateHud()
    }

    private fun updateHud() {
        val st = dataManager.inspectInstallation()
        val cfg = settingsRepo.load()
        hudText.text = buildString {
            append("BFME Modern Android 1.0 | Mode: ${intent.getStringExtra("launch_mode") ?: "normal"}")
            if (cfg.showFpsCounter) append(" | Surface: ${"%.0f".format(measuredFps)} FPS (Cap ${cfg.fpsLimit})")
            append("\nCursor: (${cursorX.toInt()}, ${cursorY.toInt()}) | ")
            append(
                if (st.isReadyToLaunchEngine) "Engine Runtime: Bereit"
                else if (st.isDataComplete) "Spieldaten OK – Box64/Wine/DXVK Runtime fehlt in compat_runtime/"
                else "Original-Spieldaten bitte unter 'Daten' importieren"
            )
        }
    }
}
