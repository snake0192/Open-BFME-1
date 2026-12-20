package com.openbfme.modern.android

import android.net.LocalServerSocket
import android.net.LocalSocket
import java.io.DataOutputStream
import java.util.concurrent.LinkedBlockingQueue
import kotlin.concurrent.thread

/**
 * Bridges native RTS input events (Controller virtual cursor, box-select, camera pan/zoom,
 * Touch gestures, Mouse & Keyboard) to the running X11 / Wine compatibility bridge socket.
 */
class X11InputBridge(private val socketName: String = "bfme_modern_x11_input") {
    private val queue = LinkedBlockingQueue<ByteArray>(256)
    @Volatile private var running = false
    private var server: LocalServerSocket? = null

    fun start() {
        if (running) return
        running = true
        thread(name = "bfme-x11-input-bridge", isDaemon = true) {
            try {
                server = LocalServerSocket(socketName)
                while (running) {
                    val client: LocalSocket = server?.accept() ?: break
                    DataOutputStream(client.outputStream).use { out ->
                        while (running) {
                            val pkt = queue.poll() ?: break
                            out.write(pkt)
                            out.flush()
                        }
                    }
                    client.close()
                }
            } catch (_: Throwable) {
                // Socket closed cleanly on stop()
            }
        }
    }

    fun sendPointerMove(x: Int, y: Int) {
        val msg = "MOVE $x $y\n".toByteArray()
        queue.offer(msg)
    }

    fun sendMouseButton(button: Int, down: Boolean, x: Int, y: Int) {
        val state = if (down) "DOWN" else "UP"
        queue.offer("BTN $button $state $x $y\n".toByteArray())
    }

    fun sendKey(keyCode: Int, down: Boolean) {
        val state = if (down) "DOWN" else "UP"
        queue.offer("KEY $keyCode $state\n".toByteArray())
    }

    fun stop() {
        running = false
        try {
            server?.close()
        } catch (_: Throwable) {
        }
        server = null
    }
}
