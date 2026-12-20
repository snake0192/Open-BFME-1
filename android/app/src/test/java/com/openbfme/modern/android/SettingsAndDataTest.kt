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
    fun rejectsTraversal() {
        val root = java.io.File("game")
        for (path in listOf("../a", "a/../b", "/a", "C:/a", "..\\a", "a//b")) {
            assertTrue(runCatching { safeChild(root, path) }.isFailure)
        }
        assertEquals("game/apt/options.big", safeChild(root,"apt/options.big").path)
    }

    @Test
    fun rejectsCorruptCachedOrTruncatedBytes() {
        val file = java.io.File.createTempFile("apk", ".tmp")
        val hash = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        RuntimeArchive.verifyAndCopy("abc".byteInputStream(), file, 3L, hash)
        assertEquals("abc", file.readText())
        for (data in listOf("abd", "ab", "abcd")) {
            assertTrue(runCatching {
                RuntimeArchive.verifyAndCopy(data.byteInputStream(), file, 3L, hash)
            }.isFailure)
            assertTrue(!file.exists())
        }
    }
}
