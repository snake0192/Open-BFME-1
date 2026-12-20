package com.openbfme.modern.android

import android.content.Context
import android.net.Uri
import android.os.Environment
import android.provider.DocumentsContract
import androidx.documentfile.provider.DocumentFile
import org.json.JSONObject
import java.io.File
import java.security.MessageDigest
import java.util.zip.ZipInputStream

internal fun safeChild(root: File, path: String): File {
    val parts = path.replace('\\', '/').split('/')
    require(parts.size <= 32 && parts.all {
        it.isNotBlank() && it != "." && it != ".." && ':' !in it && '\u0000' !in it
    }) { "Ungültiger Pfad: $path" }
    return File(root, parts.joinToString("/"))
}

class GameDataManager(private val context: Context) {
    private val game = File(context.filesDir, "installation")
    private val resolver = context.contentResolver

    private fun importTree(doc: DocumentFile, parent: File, depth: Int) {
        require(depth < 32)
        for (child in doc.listFiles()) {
            val name = requireNotNull(child.name)
            require('/' !in name && '\\' !in name)
            val dest = safeChild(parent, name)
            if (child.isDirectory) {
                check(dest.mkdir())
                importTree(child, dest, depth + 1)
            } else {
                check(dest.createNewFile())
                requireNotNull(resolver.openInputStream(child.uri)).use { input ->
                    dest.outputStream().use { input.copyTo(it) }
                }
            }
        }
    }

    private fun resolve(root: File, path: String): File =
        path.split('/').fold(root) { dir, part ->
            dir.listFiles()?.singleOrNull { it.name.equals(part, true) }
                ?: error("Fehlt oder mehrdeutig: $path")
        }

    private fun hash(bytes: ByteArray) = MessageDigest.getInstance("SHA-256")
        .digest(bytes).joinToString("") { "%02x".format(it) }

    private fun applyPayload(root: File, payload: File) {
        val manifest = resolve(payload, "Payload.json")
        require(manifest.length() in 1..1048576L)
        val entries = JSONObject(manifest.readText())
        for (name in listOf("lotrbfme.exe", "apt/options.big")) {
            val file = resolve(root, name)
            require(file.length() in 1..33554432L)
            val source = file.readBytes()
            val sourceHash = hash(source)
            val entry = entries.getJSONObject(name)
            val alternatives = entry.optJSONArray("alternatives")
            val candidates = listOf(entry) + (0 until (alternatives?.length() ?: 0)).map {
                alternatives!!.getJSONObject(it)
            }
            val match = candidates.firstOrNull { it.getString("source") == sourceHash }
                ?: error("Keine passende 1.03-Basis: $name")
            val delta = safeChild(payload, match.getString("patch"))
            require(delta.length() in 1..67108864L && delta.length() == match.getLong("patch_bytes"))
            val patch = delta.readBytes()
            check(hash(patch) == match.getString("sha256")) { "Delta beschädigt: $name" }
            val result = checkNotNull(NativeBridge.nativeApplyBfmd1Delta(source, patch))
            check(result.size.toLong() == match.getLong("target_bytes") &&
                hash(result) == entry.getString("target") && entry.getString("target") == match.getString("target"))
            file.writeBytes(result)
        }
    }

    fun importData(uri: Uri, zip: Boolean): String {
        val stage = File(context.filesDir, "incoming")
        check(stage.deleteRecursively() && stage.mkdir())
        try {
            if (zip) {
                ZipInputStream(requireNotNull(resolver.openInputStream(uri))).use { input ->
                    while (true) {
                        val entry = input.nextEntry ?: break
                        if (entry.isDirectory) continue
                        val file = safeChild(stage, entry.name)
                        file.parentFile!!.mkdirs()
                        check(file.createNewFile())
                        file.outputStream().use { input.copyTo(it) }
                    }
                }
            } else importTree(requireNotNull(DocumentFile.fromTreeUri(context, uri)), stage, 0)
            val root = stage.listFiles()?.singleOrNull()?.takeIf { it.isDirectory } ?: stage
            val payload = root.listFiles()?.singleOrNull { it.name.equals("Unified031", true) }
            if (payload != null) {
                applyPayload(root, payload)
                check(payload.deleteRecursively())
            }
            val status = inspect(root)
            val old = File(context.filesDir, "previous")
            check(old.deleteRecursively())
            if (game.exists()) check(game.renameTo(old))
            if (!root.renameTo(game)) {
                old.renameTo(game)
                error("Import konnte nicht aktiviert werden")
            }
            old.deleteRecursively()
            return if (payload == null) status else "BFMD1-Zielhashes geprüft. $status"
        } finally {
            stage.deleteRecursively()
        }
    }

    fun inspect(root: File = game): String {
        val exe = resolve(root, "lotrbfme.exe")
        require(exe.length() in 1..33554432L)
        java.io.RandomAccessFile(exe, "r").use { pe ->
            require(pe.readUnsignedShort() == 0x4d5a) { "Kein DOS-Header" }
            pe.seek(60)
            pe.seek(Integer.reverseBytes(pe.readInt()).toLong())
            require(pe.readInt() == 0x50450000 && pe.readUnsignedShort() == 0x4c01) { "Keine x86-PE-Datei" }
        }
        for (name in listOf("apt/options.big", "INI.big", "Textures.big")) resolve(root, name)
        for (file in root.walkTopDown().filter { it.isFile && it.extension.equals("big",true) }) {
            val name = file.relativeTo(root).path
            val header = ByteArray(minOf(file.length(), 65536L).toInt())
            file.inputStream().use { java.io.DataInputStream(it).readFully(header) }
            val result = NativeBridge.nativeValidateBigHeader(header)
            check(result.startsWith("OK|") && result.substringAfterLast("size=").toLong() == file.length()) {
                "BIG-Fehler: $name ($result)"
            }
        }
        val german = root.walkTopDown().filter { it.isFile && it.name.contains("german",true) }
            .take(5).joinToString { it.name }
        return "Basisprüfung OK. Deutsch: ${german.ifEmpty { "nicht erkannt" }}. EXE SHA-256: ${hash(exe.readBytes())}"
    }

    fun export(uri: Uri, probe: Boolean): String {
        require(uri.authority == "com.android.externalstorage.documents")
        val id = DocumentsContract.getTreeDocumentId(uri)
        require(id.startsWith("primary:Download/")) { "Unterordner in Download auswählen" }
        val dest = requireNotNull(DocumentFile.fromTreeUri(context, uri))
        require(dest.listFiles().isEmpty()) { "Leeren Zielordner wählen" }
        fun write(dir: DocumentFile, name: String, input: java.io.InputStream) {
            input.use {
                val child = requireNotNull(dir.createFile("application/octet-stream", name))
                check(child.name == name) { "Dateiname verändert: $name" }
                requireNotNull(resolver.openOutputStream(child.uri)).use { out -> it.copyTo(out) }
            }
        }
        fun copy(src: File, dir: DocumentFile) {
            for (file in requireNotNull(src.listFiles())) {
                if (file.isDirectory) copy(file, requireNotNull(dir.createDirectory(file.name)))
                else write(dir, file.name, file.inputStream())
            }
        }
        if (probe) write(dest, "smoke.exe", context.assets.open("smoke.exe"))
        else {
            inspect()
            require(game.listFiles()!!.none {
                it.name.equals("BFME-Options.ini",true) || it.name.equals("BFME-Start.exe",true)
            }) { "Reservierte Exportnamen bereits in Quelle" }
            copy(game, dest)
            write(dest, "BFME-Options.ini", File(context.filesDir,"profile/Options.ini").inputStream())
            write(dest, "BFME-Start.exe", context.assets.open("BFME-Start.exe"))
        }
        return safeChild(Environment.getExternalStorageDirectory(), id.substringAfter(':')).absolutePath
    }
}
