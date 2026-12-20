package com.openbfme.modern.android

import android.content.Context
import android.content.Intent
import androidx.core.content.FileProvider
import java.io.File
import java.io.InputStream
import java.net.URL
import java.security.MessageDigest
import javax.net.ssl.HttpsURLConnection

object RuntimeArchive {
    const val URL_STRING = "https://github.com/brunodev85/winlator/releases/download/v11.3.0/Winlator_11.3.apk"
    const val SIZE = 157728899L
    const val HASH = "5593adf02d807874fed7a734bdc90b9bbbdd85aae1f4403c38369f17799630dc"

    fun verifyAndCopy(input: InputStream, file: File, size: Long, hash: String) {
        val digest = MessageDigest.getInstance("SHA-256")
        var count = 0L
        try {
            file.outputStream().use { output ->
                val buffer = ByteArray(65536)
                while (true) {
                    val n = input.read(buffer)
                    if (n < 0) break
                    count += n
                    check(count <= size) { "Download zu groß" }
                    digest.update(buffer, 0, n)
                    output.write(buffer, 0, n)
                }
            }
            check(count == size && digest.digest().joinToString("") { "%02x".format(it) } == hash) {
                "Winlator: Länge oder SHA-256 falsch"
            }
        } catch (e: Exception) {
            file.delete()
            throw e
        }
    }
}

class RuntimeInstaller(private val context: Context) {
    fun download(): Intent {
        val directory = File(context.cacheDir, "installer").apply { mkdirs() }
        val apk = File(directory, "Winlator-11.3.apk")
        val temp = File.createTempFile("download", ".apk", context.cacheDir)
        val connection = URL(RuntimeArchive.URL_STRING).openConnection() as HttpsURLConnection
        try {
            connection.connectTimeout = 20000
            connection.readTimeout = 60000
            check(connection.responseCode == 200) { "HTTP ${connection.responseCode}" }
            connection.inputStream.use {
                RuntimeArchive.verifyAndCopy(it, temp, RuntimeArchive.SIZE, RuntimeArchive.HASH)
            }
            check(context.packageManager.getPackageArchiveInfo(temp.path, 0)?.packageName == "com.winlator")
            check(temp.renameTo(apk))
        } finally {
            connection.disconnect()
            temp.delete()
        }
        val uri = FileProvider.getUriForFile(context, context.packageName + ".installer", apk)
        return Intent(Intent.ACTION_VIEW).setDataAndType(uri, "application/vnd.android.package-archive")
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    }
}
