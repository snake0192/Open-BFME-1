package com.openbfme.modern.android

import android.content.Context
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

data class RuntimeCheckResult(
    val box64Path: File?,
    val wineBinPath: File?,
    val dxvkD3d9Path: File?,
    val tmpDir: File,
    val prefixDir: File
) {
    val hasBox64: Boolean get() = box64Path != null && box64Path.exists()
    val hasWine: Boolean get() = wineBinPath != null && wineBinPath.exists()
    val hasDxvk: Boolean get() = dxvkD3d9Path != null && dxvkD3d9Path.exists()
    val isReady: Boolean get() = hasBox64 && hasWine
}

class RuntimeInstaller(private val context: Context) {
    val runtimeRoot: File get() = File(context.filesDir, "compat_runtime").apply { mkdirs() }
    val wineDir: File get() = File(runtimeRoot, "wine").apply { mkdirs() }
    val dxvkDir: File get() = File(runtimeRoot, "dxvk").apply { mkdirs() }
    val prefixDir: File get() = File(context.filesDir, "wineprefix").apply { mkdirs() }
    val tmpDir: File get() = File(context.filesDir, "tmp").apply { mkdirs() }

    /**
     * Locates the Android-10+-SELinux-compliant Box64 ARM64 executable packaged as libbox64.so
     * in applicationInfo.nativeLibraryDir (no root required).
     */
    fun findBox64Executable(): File? {
        val nativeDir = File(context.applicationInfo.nativeLibraryDir)
        val bundled = File(nativeDir, "libbox64.so")
        if (bundled.exists() && bundled.canExecute()) return bundled
        val fallback = File(runtimeRoot, "box64")
        if (fallback.exists()) return fallback
        return null
    }

    fun findWineBinary(): File? {
        val direct = File(wineDir, "bin/wine")
        if (direct.exists()) return direct
        return wineDir.walkTopDown().maxDepth(3).firstOrNull {
            it.isFile && (it.name == "wine" || it.name == "wine64") && it.parentFile?.name == "bin"
        }
    }

    fun findDxvkD3d9(): File? {
        return dxvkDir.walkTopDown().maxDepth(4).firstOrNull {
            it.isFile && it.name.equals("d3d9.dll", ignoreCase = true) &&
                (it.parentFile?.name == "x32" || it.parentFile?.name == "x86")
        }
    }

    fun inspect(): RuntimeCheckResult = RuntimeCheckResult(
        box64Path = findBox64Executable(),
        wineBinPath = findWineBinary(),
        dxvkD3d9Path = findDxvkD3d9(),
        tmpDir = tmpDir,
        prefixDir = prefixDir
    )

    fun installAll(onProgress: (String) -> Unit): Result<RuntimeCheckResult> {
        return runCatching {
            val box64 = findBox64Executable()
                ?: error("Eingebettete Box64-ARM64-Binary (libbox64.so) fehlt in nativeLibraryDir.")
            onProgress("Box64 ARM64 gefunden: ${box64.absolutePath}")

            for (comp in RuntimeManifest.ALL_DOWNLOADABLE) {
                val archive = File(runtimeRoot, comp.archiveName)
                if (!archive.exists() || archive.length() != comp.sizeBytes) {
                    onProgress("Lade ${comp.name} ${comp.version} (${comp.sizeBytes / (1024 * 1024)} MB)...")
                    downloadFile(comp.url, archive)
                }
                val digest = sha256(archive)
                onProgress("${comp.id} SHA-256: ${digest.take(16)}… – entpacke...")
                val target = File(runtimeRoot, comp.targetSubdir).apply { mkdirs() }
                extractArchive(archive, target)
            }

            // Stage DXVK d3d9.dll into Wine prefix system directories if present
            val d3d9 = findDxvkD3d9()
            if (d3d9 != null) {
                val sys32 = File(prefixDir, "drive_c/windows/system32").apply { mkdirs() }
                val syswow = File(prefixDir, "drive_c/windows/syswow64").apply { mkdirs() }
                d3d9.copyTo(File(sys32, "d3d9.dll"), overwrite = true)
                d3d9.copyTo(File(syswow, "d3d9.dll"), overwrite = true)
                onProgress("DXVK d3d9.dll im Wine-Prefix installiert.")
            }

            inspect()
        }
    }

    private fun downloadFile(urlStr: String, dest: File) {
        val conn = URL(urlStr).openConnection() as HttpURLConnection
        conn.instanceFollowRedirects = true
        conn.connectTimeout = 20_000
        conn.readTimeout = 60_000
        conn.connect()
        if (conn.responseCode !in 200..299) {
            error("Download fehlgeschlagen (HTTP ${conn.responseCode}) für $urlStr")
        }
        conn.inputStream.use { input ->
            FileOutputStream(dest).use { output -> input.copyTo(output) }
        }
    }

    private fun extractArchive(archive: File, targetDir: File) {
        val flag = if (archive.name.endsWith(".tar.xz")) "-xJf" else "-xzf"
        val proc = ProcessBuilder("tar", flag, archive.absolutePath, "-C", targetDir.absolutePath)
            .redirectErrorStream(true)
            .start()
        val out = proc.inputStream.bufferedReader().readText()
        val code = proc.waitFor()
        if (code != 0) {
            error("Entpacken von ${archive.name} fehlgeschlagen (Exit $code): $out")
        }
    }

    private fun sha256(file: File): String {
        val md = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { fis ->
            val buf = ByteArray(65536)
            while (true) {
                val n = fis.read(buf)
                if (n <= 0) break
                md.update(buf, 0, n)
            }
        }
        return md.digest().joinToString("") { "%02x".format(it) }
    }
}
