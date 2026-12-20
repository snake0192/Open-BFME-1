package com.openbfme.modern.android

import android.content.Context
import java.io.BufferedReader
import java.io.File
import java.io.InputStreamReader
import kotlin.concurrent.thread

data class LaunchResult(
    val started: Boolean,
    val pid: Long = -1L,
    val message: String
)

class WineProcessLauncher(
    private val context: Context,
    private val installer: RuntimeInstaller,
    private val dataManager: GameDataManager
) {
    @Volatile
    private var activeProcess: Process? = null

    fun preparePrefixAndPaths(settings: AppSettings) {
        val prefix = installer.prefixDir.apply { mkdirs() }
        val driveC = File(prefix, "drive_c").apply { mkdirs() }
        val bfmeLink = File(driveC, "BFME1")
        if (!bfmeLink.exists()) {
            try {
                Runtime.getRuntime().exec(arrayOf("ln", "-s", dataManager.gameDir.absolutePath, bfmeLink.absolutePath)).waitFor()
            } catch (_: Throwable) {
                bfmeLink.mkdirs()
            }
        }
        val appData = File(driveC, "users/android/AppData/Roaming/BFME-Modern-031").apply { mkdirs() }
        val iniSrc = File(dataManager.profileDir, "Options.ini")
        if (iniSrc.exists()) {
            iniSrc.copyTo(File(appData, "Options.ini"), overwrite = true)
        }
    }

    fun buildEnvironment(
        runtime: RuntimeCheckResult,
        settings: AppSettings,
        useDxvk: Boolean
    ): Map<String, String> {
        val env = mutableMapOf<String, String>()
        env["HOME"] = context.filesDir.absolutePath
        env["TMPDIR"] = runtime.tmpDir.absolutePath
        env["WINEPREFIX"] = runtime.prefixDir.absolutePath
        env["WINEARCH"] = "win64"
        env["DISPLAY"] = ":0"
        env["PULSE_SERVER"] = "unix:${File(runtime.tmpDir, "pulse.sock").absolutePath}"
        env["BOX64_DYNAREC"] = "1"
        env["BOX64_DYNAREC_STRONGMEM"] = "1"
        env["BOX64_NOBANNER"] = "0"
        env["BOX64_LOG"] = "1"
        env["WINEDEBUG"] = "-all,err+all"
        if (useDxvk && runtime.hasDxvk) {
            env["WINEDLLOVERRIDES"] = "d3d9=n,b;dxgi=n,b"
            env["DXVK_HUD"] = if (settings.showFpsCounter) "fps,devinfo" else "0"
            env["DXVK_FRAME_RATE"] = settings.fpsLimit.toString()
        } else {
            // WineD3D fallback
            env["WINEDLLOVERRIDES"] = "d3d9=b"
            env["MESA_GL_VERSION_OVERRIDE"] = "3.3"
        }
        return env
    }

    fun launchExecutable(
        exePath: File,
        settings: AppSettings,
        useDxvk: Boolean,
        onLogLine: (String) -> Unit,
        onExit: (Int) -> Unit
    ): LaunchResult {
        val rt = installer.inspect()
        if (!rt.hasBox64) {
            return LaunchResult(false, message = "Box64 ARM64 nicht gefunden (${context.applicationInfo.nativeLibraryDir}/libbox64.so).")
        }
        if (!rt.hasWine) {
            return LaunchResult(false, message = "Wine WoW64 nicht installiert. Bitte zuerst unter 'Daten -> Runtime automatisch einrichten' ausführen.")
        }
        if (!exePath.exists()) {
            return LaunchResult(false, message = "Ziel-EXE nicht gefunden: ${exePath.absolutePath}")
        }

        preparePrefixAndPaths(settings)
        val cmd = listOf(rt.box64Path!!.absolutePath, rt.wineBinPath!!.absolutePath, exePath.absolutePath)
        val pb = ProcessBuilder(cmd)
            .directory(exePath.parentFile ?: dataManager.gameDir)
            .redirectErrorStream(true)
        pb.environment().putAll(buildEnvironment(rt, settings, useDxvk))

        return try {
            val proc = pb.start()
            activeProcess = proc
            onLogLine("Gestartet: ${cmd.joinToString(" ")}")
            thread(name = "bfme-proc-supervisor", isDaemon = true) {
                try {
                    BufferedReader(InputStreamReader(proc.inputStream)).use { br ->
                        var line: String?
                        while (br.readLine().also { line = it } != null) {
                            onLogLine(line!!)
                        }
                    }
                    val code = proc.waitFor()
                    onLogLine("Prozess beendet mit Exit-Code $code")
                    onExit(code)
                } catch (t: Throwable) {
                    onLogLine("Supervisor-Fehler: ${t.message}")
                    onExit(-1)
                }
            }
            LaunchResult(true, message = "BFME-Engine über Box64 + Wine WoW64 gestartet.")
        } catch (t: Throwable) {
            LaunchResult(false, message = "Start fehlgeschlagen: ${t.message}")
        }
    }

    fun stop() {
        activeProcess?.destroy()
        activeProcess = null
    }
}
