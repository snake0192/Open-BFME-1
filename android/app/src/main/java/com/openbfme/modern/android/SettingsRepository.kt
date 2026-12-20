package com.openbfme.modern.android

import android.content.Context
import org.json.JSONObject
import java.io.File

data class AppSettings(
    val graphicsPreset: Int = 2, // 0=Original, 1=Ausgewogen, 2=Hoch, 3=Ultra, 4=Energiesparend, 5=Individuell
    val renderWidth: Int = 1920,
    val renderHeight: Int = 1080,
    val fpsLimit: Int = 30,
    val anisotropicLevel: Int = 8,
    val bloomEnabled: Boolean = true,
    val widescreenHorPlus: Boolean = true,
    val cameraFov: Float = 50f,
    val uiScale: Float = 1.0f,
    val inputMode: Int = 0, // 0=Controller, 1=Touchscreen, 2=Maus & Tastatur
    val stickDeadzone: Float = 0.14f,
    val cursorSensitivity: Float = 1.0f,
    val showFpsCounter: Boolean = true,
    val powerProfile: Int = 1, // 0=Energiesparend, 1=Ausgewogen, 2=Leistung
    val preferExternalDisplay: Boolean = true
)

class SettingsRepository(private val context: Context) {
    private val prefs = context.getSharedPreferences("bfme_modern_android", Context.MODE_PRIVATE)

    fun load(): AppSettings = AppSettings(
        graphicsPreset = prefs.getInt("graphicsPreset", 2),
        renderWidth = prefs.getInt("renderWidth", 1920),
        renderHeight = prefs.getInt("renderHeight", 1080),
        fpsLimit = prefs.getInt("fpsLimit", 30),
        anisotropicLevel = prefs.getInt("anisotropicLevel", 8),
        bloomEnabled = prefs.getBoolean("bloomEnabled", true),
        widescreenHorPlus = prefs.getBoolean("widescreenHorPlus", true),
        cameraFov = prefs.getFloat("cameraFov", 50f),
        uiScale = prefs.getFloat("uiScale", 1.0f),
        inputMode = prefs.getInt("inputMode", 0),
        stickDeadzone = prefs.getFloat("stickDeadzone", 0.14f),
        cursorSensitivity = prefs.getFloat("cursorSensitivity", 1.0f),
        showFpsCounter = prefs.getBoolean("showFpsCounter", true),
        powerProfile = prefs.getInt("powerProfile", 1),
        preferExternalDisplay = prefs.getBoolean("preferExternalDisplay", true)
    )

    fun save(s: AppSettings) {
        prefs.edit()
            .putInt("graphicsPreset", s.graphicsPreset)
            .putInt("renderWidth", s.renderWidth)
            .putInt("renderHeight", s.renderHeight)
            .putInt("fpsLimit", s.fpsLimit)
            .putInt("anisotropicLevel", s.anisotropicLevel)
            .putBoolean("bloomEnabled", s.bloomEnabled)
            .putBoolean("widescreenHorPlus", s.widescreenHorPlus)
            .putFloat("cameraFov", s.cameraFov)
            .putFloat("uiScale", s.uiScale)
            .putInt("inputMode", s.inputMode)
            .putFloat("stickDeadzone", s.stickDeadzone)
            .putFloat("cursorSensitivity", s.cursorSensitivity)
            .putBoolean("showFpsCounter", s.showFpsCounter)
            .putInt("powerProfile", s.powerProfile)
            .putBoolean("preferExternalDisplay", s.preferExternalDisplay)
            .apply()
        syncOptionsIni(s)
    }

    fun syncOptionsIni(s: AppSettings): File {
        val profileDir = File(context.filesDir, "profile").apply { mkdirs() }
        val iniFile = File(profileDir, "Options.ini")
        val content = NativeBridge.nativeGenerateOptionsIni(
            s.graphicsPreset,
            s.renderWidth,
            s.renderHeight,
            s.fpsLimit,
            s.anisotropicLevel,
            s.bloomEnabled,
            s.widescreenHorPlus,
            s.cameraFov
        )
        iniFile.writeText(content)
        return iniFile
    }

    fun exportJson(s: AppSettings): String = JSONObject().apply {
        put("graphicsPreset", s.graphicsPreset)
        put("renderWidth", s.renderWidth)
        put("renderHeight", s.renderHeight)
        put("fpsLimit", s.fpsLimit)
        put("anisotropicLevel", s.anisotropicLevel)
        put("bloomEnabled", s.bloomEnabled)
        put("widescreenHorPlus", s.widescreenHorPlus)
        put("cameraFov", s.cameraFov.toDouble())
        put("uiScale", s.uiScale.toDouble())
        put("inputMode", s.inputMode)
        put("stickDeadzone", s.stickDeadzone.toDouble())
        put("cursorSensitivity", s.cursorSensitivity.toDouble())
        put("showFpsCounter", s.showFpsCounter)
        put("powerProfile", s.powerProfile)
        put("preferExternalDisplay", s.preferExternalDisplay)
    }.toString(2)
}
