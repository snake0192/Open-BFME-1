package com.openbfme.modern.android

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class SettingsAndDataTest {
    @Test
    fun defaultSettingsPreserveOriginalSimSpeedAndWidescreen() {
        val s = AppSettings()
        assertEquals(30, s.fpsLimit)
        assertTrue(s.widescreenHorPlus)
        assertEquals(8, s.anisotropicLevel)
    }

    @Test
    fun requiredGermanPcFilesIncludeCoreArchives() {
        assertTrue(GameDataManager.REQUIRED_FILES.contains("lotrbfme.exe"))
        assertTrue(GameDataManager.REQUIRED_FILES.contains("INI.big"))
        assertTrue(GameDataManager.REQUIRED_FILES.contains("German.big"))
    }

    @Test
    fun runtimeManifestDefinesWineWow64AndDxvk() {
        assertTrue(RuntimeManifest.WINE_WOW64.url.contains("wow64.tar.xz"))
        assertTrue(RuntimeManifest.DXVK.url.contains("dxvk-3.2.1.tar.gz"))
        assertEquals("MIT", RuntimeManifest.BOX64_LICENSE)
    }
}
