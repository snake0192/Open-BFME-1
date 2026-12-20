package com.openbfme.modern.android

import android.content.Context
import android.net.Uri
import androidx.documentfile.provider.DocumentFile
import java.io.File
import java.io.FileOutputStream
import java.security.MessageDigest
import java.util.zip.ZipInputStream

data class InstallationStatus(
    val gameDirExists: Boolean,
    val hasExe: Boolean,
    val validBigCount: Int,
    val missingRequiredFiles: List<String>,
    val hasCompatibilityRuntime: Boolean,
    val exeSha256: String?,
    val freeSpaceMb: Long
) {
    val isDataComplete: Boolean get() = hasExe && missingRequiredFiles.isEmpty()
    val isReadyToLaunchEngine: Boolean get() = isDataComplete && hasCompatibilityRuntime
}

class GameDataManager(private val context: Context) {
    val gameDir: File get() = File(context.filesDir, "bfme1_data").apply { mkdirs() }
    val profileDir: File get() = File(context.filesDir, "profile").apply { mkdirs() }
    val savesDir: File get() = File(profileDir, "Save").apply { mkdirs() }
    val runtimeDir: File get() = File(context.filesDir, "compat_runtime").apply { mkdirs() }

    companion object {
        val REQUIRED_FILES = listOf(
            "lotrbfme.exe",
            "INI.big",
            "Textures.big",
            "Audio.big",
            "German.big"
        )
    }

    fun inspectInstallation(): InstallationStatus {
        val missing = mutableListOf<String>()
        var validBigs = 0
        var exeHash: String? = null

        val exeFile = findCaseInsensitive(gameDir, "lotrbfme.exe")
        if (exeFile != null && exeFile.isFile) {
            exeHash = sha256(exeFile)
        } else {
            missing.add("lotrbfme.exe")
        }

        for (req in REQUIRED_FILES.drop(1)) {
            val f = findCaseInsensitive(gameDir, req)
            if (f == null || !f.isFile) {
                missing.add(req)
            } else {
                val header = ByteArray(minOf(f.length().toInt(), 4096))
                f.inputStream().use { it.read(header) }
                if (NativeBridge.nativeValidateBigHeader(header).startsWith("OK|")) {
                    validBigs++
                } else {
                    missing.add("$req (ungültiger BIG-Header)")
                }
            }
        }

        val hasRuntime = File(runtimeDir, "box64").exists() && File(runtimeDir, "wine").exists()
        val freeMb = context.filesDir.usableSpace / (1024L * 1024L)
        return InstallationStatus(
            gameDirExists = gameDir.exists(),
            hasExe = exeFile != null && exeFile.isFile,
            validBigCount = validBigs,
            missingRequiredFiles = missing,
            hasCompatibilityRuntime = hasRuntime,
            exeSha256 = exeHash,
            freeSpaceMb = freeMb
        )
    }

    fun importFromFolderUri(treeUri: Uri): String {
        val root = DocumentFile.fromTreeUri(context, treeUri)
            ?: return "Fehler: Ausgewählter Ordner konnte nicht geöffnet werden."
        var copied = 0
        for (doc in root.listFiles()) {
            val name = doc.name ?: continue
            if (doc.isFile) {
                val dest = File(gameDir, name)
                context.contentResolver.openInputStream(doc.uri)?.use { input ->
                    FileOutputStream(dest).use { output -> input.copyTo(output) }
                }
                copied++
            }
        }
        return "Import abgeschlossen: $copied Dateien nach ${gameDir.name} kopiert."
    }

    fun importFromZipUri(zipUri: Uri): String {
        var extracted = 0
        context.contentResolver.openInputStream(zipUri)?.use { raw ->
            ZipInputStream(raw).use { zis ->
                var entry = zis.nextEntry
                while (entry != null) {
                    if (!entry.isDirectory) {
                        val safeName = File(entry.name).name
                        val dest = File(gameDir, safeName)
                        FileOutputStream(dest).use { out -> zis.copyTo(out) }
                        extracted++
                    }
                    zis.closeEntry()
                    entry = zis.nextEntry
                }
            }
        } ?: return "Fehler: ZIP-Archiv konnte nicht geöffnet werden."
        return "ZIP-Import abgeschlossen: $extracted Dateien entpackt."
    }

    fun listSaveGames(): List<File> =
        savesDir.listFiles()?.filter { it.isFile && it.name.endsWith(".BfME1Save", ignoreCase = true) }
            ?.sortedByDescending { it.lastModified() } ?: emptyList()

    private fun findCaseInsensitive(dir: File, target: String): File? =
        dir.listFiles()?.firstOrNull { it.name.equals(target, ignoreCase = true) }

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
