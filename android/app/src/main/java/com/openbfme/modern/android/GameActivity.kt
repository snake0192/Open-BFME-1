package com.openbfme.modern.android

import android.content.Context
import android.graphics.Color
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.os.Bundle
import android.view.InputDevice
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.widget.FrameLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import java.io.File

class GameActivity : AppCompatActivity(), SurfaceHolder.Callback {
    private lateinit var surfaceView: SurfaceView
    private lateinit var logView: TextView
    private lateinit var audioManager: AudioManager
    private lateinit var dataManager: GameDataManager
    private lateinit var settingsRepo: SettingsRepository
    private lateinit var runtimeInstaller: RuntimeInstaller
    private lateinit var launcher: WineProcessLauncher
    private val inputBridge = X11InputBridge()
    private var audioFocusRequest: AudioFocusRequest? = null
    private val logLines = ArrayDeque<String>(40)
    private var cursorX = 960
    private var cursorY = 540
    private var wasBoxSelecting = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        dataManager = GameDataManager(this)
        settingsRepo = SettingsRepository(this)
        runtimeInstaller = RuntimeInstaller(this)
        launcher = WineProcessLauncher(this, runtimeInstaller, dataManager)
        audioManager = getSystemService(Context.AUDIO_SERVICE) as AudioManager

        val container = FrameLayout(this)
        surfaceView = SurfaceView(this).apply {
            holder.addCallback(this@GameActivity)
        }
        container.addView(surfaceView)

        logView = TextView(this).apply {
            setTextColor(Color.WHITE)
            setBackgroundColor(0xB3000000.toInt())
            setPadding(16, 12, 16, 12)
            textSize = 11f
        }
        val scroll = ScrollView(this).apply { addView(logView) }
        container.addView(scroll)
        setContentView(container)

        requestAudioFocus()
        inputBridge.start()
        startEngineSession()
    }

    private fun appendLog(line: String) {
        runOnUiThread {
            if (logLines.size >= 35) logLines.removeFirst()
            logLines.addLast(line)
            logView.text = logLines.joinToString("\n")
        }
    }

    private fun startEngineSession() {
        val settings = settingsRepo.load()
        settingsRepo.syncOptionsIni(settings)
        val mode = intent.getStringExtra("launch_mode") ?: "normal"
        val targetExe = if (mode == "smoke_test") {
            File(dataManager.gameDir, "bfme_win32_smoke.exe")
        } else {
            dataManager.gameDir.listFiles()?.firstOrNull {
                it.name.equals("lotrbfme.exe", ignoreCase = true)
            } ?: File(dataManager.gameDir, "lotrbfme.exe")
        }

        appendLog("BFME Modern Android – Runtime-Session ($mode)")
        appendLog("Ziel-EXE: ${targetExe.absolutePath}")
        val res = launcher.launchExecutable(
            exePath = targetExe,
            settings = settings,
            useDxvk = true,
            onLogLine = { appendLog(it) },
            onExit = { code -> appendLog("Engine beendet (Exit $code).") }
        )
        appendLog(res.message)
    }

    private fun requestAudioFocus() {
        val req = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_GAME)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                    .build()
            )
            .build()
        audioFocusRequest = req
        audioManager.requestAudioFocus(req)
    }

    override fun surfaceCreated(holder: SurfaceHolder) {
        appendLog("Android Surface bereit für Wine/DXVK-Ausgabe.")
    }

    override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {
        NativeBridge.nativeSetViewport(width, height)
        appendLog("Surface-Größe: ${width}x${height}")
    }

    override fun surfaceDestroyed(holder: SurfaceHolder) {
        launcher.stop()
    }

    override fun onGenericMotionEvent(event: MotionEvent): Boolean {
        if ((event.source and InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK &&
            event.action == MotionEvent.ACTION_MOVE
        ) {
            val res = NativeBridge.nativeUpdateGamepad(
                event.getAxisValue(MotionEvent.AXIS_X),
                event.getAxisValue(MotionEvent.AXIS_Y),
                event.getAxisValue(MotionEvent.AXIS_Z),
                event.getAxisValue(MotionEvent.AXIS_RZ),
                event.getAxisValue(MotionEvent.AXIS_LTRIGGER),
                event.getAxisValue(MotionEvent.AXIS_RTRIGGER),
                0.016f
            )
            cursorX = res[0].toInt()
            cursorY = res[1].toInt()
            inputBridge.sendPointerMove(cursorX, cursorY)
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
        cursorX = res[0].toInt()
        cursorY = res[1].toInt()
        val boxNow = res[4] > 0.5f
        inputBridge.sendPointerMove(cursorX, cursorY)
        if (boxNow && !wasBoxSelecting) {
            inputBridge.sendMouseButton(1, true, res[2].toInt(), res[3].toInt())
        } else if (!boxNow && wasBoxSelecting) {
            inputBridge.sendMouseButton(1, false, cursorX, cursorY)
        }
        wasBoxSelecting = boxNow
        return true
    }

    override fun onKeyDown(keyCode: Int, event: KeyEvent?): Boolean {
        if (keyCode == KeyEvent.KEYCODE_BUTTON_A) {
            inputBridge.sendMouseButton(1, true, cursorX, cursorY)
            return true
        }
        if (keyCode == KeyEvent.KEYCODE_BUTTON_B) {
            inputBridge.sendMouseButton(3, true, cursorX, cursorY)
            return true
        }
        inputBridge.sendKey(keyCode, true)
        return super.onKeyDown(keyCode, event)
    }

    override fun onKeyUp(keyCode: Int, event: KeyEvent?): Boolean {
        if (keyCode == KeyEvent.KEYCODE_BUTTON_A) {
            inputBridge.sendMouseButton(1, false, cursorX, cursorY)
            return true
        }
        if (keyCode == KeyEvent.KEYCODE_BUTTON_B) {
            inputBridge.sendMouseButton(3, false, cursorX, cursorY)
            return true
        }
        inputBridge.sendKey(keyCode, false)
        return super.onKeyUp(keyCode, event)
    }

    override fun onDestroy() {
        launcher.stop()
        inputBridge.stop()
        audioFocusRequest?.let { audioManager.abandonAudioFocusRequest(it) }
        super.onDestroy()
    }
}
