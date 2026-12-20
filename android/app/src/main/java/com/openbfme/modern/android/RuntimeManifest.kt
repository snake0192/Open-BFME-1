package com.openbfme.modern.android

data class RuntimeComponent(
    val id: String,
    val name: String,
    val version: String,
    val license: String,
    val url: String,
    val archiveName: String,
    val sizeBytes: Long,
    val targetSubdir: String
)

object RuntimeManifest {
    const val BOX64_VERSION = "v0.4.4-arm64-box32"
    const val BOX64_LICENSE = "MIT"

    val WINE_WOW64 = RuntimeComponent(
        id = "wine-wow64",
        name = "Wine WoW64 (x86-32 on x86-64/Box64)",
        version = "12.0-rc2",
        license = "LGPL-2.1",
        url = "https://github.com/Kron4ek/Wine-Builds/releases/download/12.0-rc2/wine-12.0-rc2-amd64-wow64.tar.xz",
        archiveName = "wine-12.0-rc2-amd64-wow64.tar.xz",
        sizeBytes = 98535308L,
        targetSubdir = "wine"
    )

    val DXVK = RuntimeComponent(
        id = "dxvk",
        name = "DXVK (Direct3D 9 -> Vulkan)",
        version = "3.2.1",
        license = "zlib/libpng",
        url = "https://github.com/doitsujin/dxvk/releases/download/v3.2.1/dxvk-3.2.1.tar.gz",
        archiveName = "dxvk-3.2.1.tar.gz",
        sizeBytes = 18671440L,
        targetSubdir = "dxvk"
    )

    val ALL_DOWNLOADABLE = listOf(WINE_WOW64, DXVK)
}
