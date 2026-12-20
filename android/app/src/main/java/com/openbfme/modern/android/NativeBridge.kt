package com.openbfme.modern.android

object NativeBridge {
    init {
        System.loadLibrary("bfme_android")
    }

    external fun nativeGetVersion(): String
    external fun nativeApplyBfmd1Delta(source: ByteArray, patch: ByteArray): ByteArray?
    external fun nativeValidateBigHeader(data: ByteArray): String
    external fun nativeGenerateOptionsIni(
        preset: Int,
        width: Int,
        height: Int,
        fpsLimit: Int,
        aniso: Int,
        bloom: Boolean,
        horPlus: Boolean,
        fov: Float
    ): String
    external fun nativeSetViewport(width: Int, height: Int)
    external fun nativeUpdateGamepad(
        lx: Float, ly: Float,
        rx: Float, ry: Float,
        lt: Float, rt: Float,
        dtSec: Float
    ): FloatArray
    external fun nativeUpdateTouch(
        action: Int,
        x: Float,
        y: Float,
        pointers: Int,
        pinchDelta: Float
    ): FloatArray
    external fun nativeProbeGpu(): String
}
