package com.openbfme.modern.android

import android.content.Context
import android.content.Intent
import android.hardware.display.DisplayManager
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import java.io.File

class MainActivity : AppCompatActivity() {
    private lateinit var settingsRepo: SettingsRepository
    private lateinit var dataManager: GameDataManager
    private lateinit var contentContainer: LinearLayout
    private lateinit var statusBanner: TextView
    private var currentSettings = AppSettings()

    private val folderPicker = registerForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        if (uri != null) {
            val msg = dataManager.importFromFolderUri(uri)
            Toast.makeText(this, msg, Toast.LENGTH_LONG).show()
            renderHomeSection()
        }
    }

    private val zipPicker = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            val msg = dataManager.importFromZipUri(uri)
            Toast.makeText(this, msg, Toast.LENGTH_LONG).show()
            renderHomeSection()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        settingsRepo = SettingsRepository(this)
        dataManager = GameDataManager(this)
        currentSettings = settingsRepo.load()
        settingsRepo.syncOptionsIni(currentSettings)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 24, 24, 24)
        }

        val header = TextView(this).apply {
            text = "BFME Modern Android 1.0"
            textSize = 22f
            setPadding(0, 0, 0, 8)
        }
        root.addView(header)

        statusBanner = TextView(this).apply {
            textSize = 13f
            setPadding(0, 0, 0, 12)
        }
        root.addView(statusBanner)

        // Navigation bar: Startseite, Grafik, Anzeige, Steuerung, Performance, Verwaltung
        val navBar = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val tabs = listOf(
            "Start" to { renderHomeSection() },
            "Grafik" to { renderGraphicsSection() },
            "Anzeige" to { renderDisplaySection() },
            "Steuerung" to { renderControlsSection() },
            "Perf" to { renderPerformanceSection() },
            "Daten" to { renderManagementSection() }
        )
        for ((label, action) in tabs) {
            val btn = Button(this).apply {
                text = label
                textSize = 11f
                setOnClickListener { action() }
                layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
            }
            navBar.addView(btn)
        }
        root.addView(navBar)

        contentContainer = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, 16, 0, 16)
        }
        val scroll = ScrollView(this).apply {
            addView(contentContainer)
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f
            )
        }
        root.addView(scroll)

        setContentView(root)
        renderHomeSection()
    }

    private fun refreshBanner(): InstallationStatus {
        val st = dataManager.inspectInstallation()
        val nativeVer = NativeBridge.nativeGetVersion()
        val gpu = NativeBridge.nativeProbeGpu()
        val dm = getSystemService(Context.DISPLAY_SERVICE) as DisplayManager
        val displays = dm.displays.size
        statusBanner.text = buildString {
            appendLine(nativeVer)
            appendLine(gpu)
            append("Displays: $displays | Speicher frei: ${st.freeSpaceMb} MB | ")
            append(if (st.isDataComplete) "Spieldaten: OK" else "Spieldaten fehlen (${st.missingRequiredFiles.size})")
        }
        return st
    }

    private fun addSectionTitle(title: String) {
        contentContainer.addView(TextView(this).apply {
            text = title
            textSize = 18f
            setPadding(0, 8, 0, 12)
        })
    }

    private fun addInfo(text: String) {
        contentContainer.addView(TextView(this).apply {
            this.text = text
            textSize = 14f
            setPadding(0, 4, 0, 8)
        })
    }

    private fun addActionButton(label: String, onClick: () -> Unit) {
        contentContainer.addView(Button(this).apply {
            text = label
            setOnClickListener { onClick() }
        })
    }

    private fun renderHomeSection() {
        contentContainer.removeAllViews()
        val st = refreshBanner()
        addSectionTitle("Startseite")

        val launchGame: (String) -> Unit = { mode ->
            settingsRepo.syncOptionsIni(currentSettings)
            val intent = Intent(this, GameActivity::class.java).apply {
                putExtra("launch_mode", mode)
            }
            startActivity(intent)
        }

        val rtInstaller = RuntimeInstaller(this)
        val rt = rtInstaller.inspect()

        addActionButton("Spiel starten (Box64 + Wine WoW64 + DXVK)") { launchGame("normal") }
        val saves = dataManager.listSaveGames()
        if (saves.isNotEmpty()) {
            addActionButton("Kampagne fortsetzen (${saves.first().name})") { launchGame("continue") }
        }
        addActionButton("Gefecht starten") { launchGame("skirmish") }
        addActionButton("Runtime automatisch einrichten (Wine WoW64 + DXVK)") {
            Toast.makeText(this, "Starte automatische Runtime-Einrichtung...", Toast.LENGTH_SHORT).show()
            Thread {
                val res = rtInstaller.installAll { msg ->
                    runOnUiThread { statusBanner.text = msg }
                }
                runOnUiThread {
                    val text = res.fold(
                        onSuccess = { "Runtime bereit: Box64=${it.hasBox64}, Wine=${it.hasWine}, DXVK=${it.hasDxvk}" },
                        onFailure = { "Runtime-Fehler: ${it.message}" }
                    )
                    Toast.makeText(this, text, Toast.LENGTH_LONG).show()
                    renderHomeSection()
                }
            }.start()
        }
        addActionButton("32-Bit Windows Smoke-Test starten") { launchGame("smoke_test") }
        addActionButton("Original-Spieldaten verwalten") { renderManagementSection() }

        addInfo(
            "Runtime-Status: Box64 ARM64=${if (rt.hasBox64) "OK (eingebettet)" else "FEHLT"} | " +
                "Wine WoW64=${if (rt.hasWine) "OK" else "nicht installiert"} | " +
                "DXVK=${if (rt.hasDxvk) "OK" else "WineD3D-Fallback"}\n" +
                if (st.isDataComplete) {
                    "Spieldaten: Vollständig verifiziert."
                } else {
                    "Benötigte Originaldateien (deutsche PC-Version 1.03):\n" +
                        st.missingRequiredFiles.joinToString("\n") { "• $it" }
                }
        )
    }

    private fun renderGraphicsSection() {
        contentContainer.removeAllViews()
        refreshBanner()
        addSectionTitle("Grafik (BFME Modern 0.31 Unified)")
        val presets = listOf("Original", "Ausgewogen", "Hoch", "Ultra", "Energiesparend", "Individuell")
        addInfo("Aktives Profil: ${presets.getOrElse(currentSettings.graphicsPreset) { "Hoch" }} | " +
            "Aniso: ${currentSettings.anisotropicLevel}x | Bloom: ${currentSettings.bloomEnabled} | Hor+: ${currentSettings.widescreenHorPlus}")

        presets.forEachIndexed { idx, name ->
            addActionButton("Profil: $name") {
                val aniso = when (idx) { 0 -> 2; 1 -> 4; 2 -> 8; 3 -> 16; 4 -> 2; else -> currentSettings.anisotropicLevel }
                val bloom = idx in listOf(1, 2, 3)
                val fps = if (idx in listOf(2, 3)) 60 else 30
                currentSettings = currentSettings.copy(
                    graphicsPreset = idx,
                    anisotropicLevel = aniso,
                    bloomEnabled = bloom,
                    fpsLimit = fps
                )
                settingsRepo.save(currentSettings)
                Toast.makeText(this, "Grafikprofil '$name' in Options.ini gespeichert.", Toast.LENGTH_SHORT).show()
                renderGraphicsSection()
            }
        }
    }

    private fun renderDisplaySection() {
        contentContainer.removeAllViews()
        refreshBanner()
        addSectionTitle("Anzeige & Externe Displays / RayNeo AR")
        val dm = getSystemService(Context.DISPLAY_SERVICE) as DisplayManager
        val displaySummary = dm.displays.joinToString("\n") { d ->
            "• Display #${d.displayId}: ${d.name} (${d.mode.physicalWidth}x${d.mode.physicalHeight} @ ${d.mode.refreshRate.toInt()} Hz)"
        }
        addInfo("Erkannte Displays:\n$displaySummary")
        addInfo("Interne Renderauflösung: ${currentSettings.renderWidth}x${currentSettings.renderHeight} | UI-Skalierung: ${currentSettings.uiScale}x")

        val resolutions = listOf(
            "1280x720 (Handheld Energiesparend)" to (1280 to 720),
            "1920x1080 (Retroid Pocket 6 / RayNeo AR)" to (1920 to 1080),
            "2160x1856 (Galaxy Fold Innen-Display)" to (2160 to 1856)
        )
        for ((label, wh) in resolutions) {
            addActionButton(label) {
                currentSettings = currentSettings.copy(renderWidth = wh.first, renderHeight = wh.second)
                settingsRepo.save(currentSettings)
                renderDisplaySection()
            }
        }
    }

    private fun renderControlsSection() {
        contentContainer.removeAllViews()
        refreshBanner()
        addSectionTitle("Steuerung (Controller / Touch / Maus & Tastatur)")
        val modes = listOf("Controller (Retroid Pocket 6)", "Touchscreen (Galaxy Fold 8)", "Maus & Tastatur")
        addInfo("Aktiver Eingabemodus: ${modes.getOrElse(currentSettings.inputMode) { modes[0] }}\n" +
            "Deadzone: ${currentSettings.stickDeadzone} | Empfindlichkeit: ${currentSettings.cursorSensitivity}x\n" +
            "Controller-Standard: Linker Stick = Cursor, A = Auswahl/Rahmen, B = Befehl, Rechter Stick = Kamera, LT/RT = Zoom, D-Pad = Einheiten-Gruppen.")

        modes.forEachIndexed { idx, name ->
            addActionButton("Modus: $name") {
                currentSettings = currentSettings.copy(inputMode = idx)
                settingsRepo.save(currentSettings)
                renderControlsSection()
            }
        }
    }

    private fun renderPerformanceSection() {
        contentContainer.removeAllViews()
        refreshBanner()
        addSectionTitle("Performance & Frame-Pacing")
        addInfo("Aktuelles Bildratenlimit: ${currentSettings.fpsLimit} FPS (Simulationsgeschwindigkeit bleibt auf Original 30 Hz fixiert)\n" +
            "FPS-Zähler: ${if (currentSettings.showFpsCounter) "Aktiv" else "Aus"}")

        addActionButton("30 FPS (Stabil / Energiesparend)") {
            currentSettings = currentSettings.copy(fpsLimit = 30, powerProfile = 0)
            settingsRepo.save(currentSettings)
            renderPerformanceSection()
        }
        addActionButton("60 FPS (Flüssige Kamera / Leistung)") {
            currentSettings = currentSettings.copy(fpsLimit = 60, powerProfile = 2)
            settingsRepo.save(currentSettings)
            renderPerformanceSection()
        }
        addActionButton("FPS-Zähler umschalten") {
            currentSettings = currentSettings.copy(showFpsCounter = !currentSettings.showFpsCounter)
            settingsRepo.save(currentSettings)
            renderPerformanceSection()
        }
    }

    private fun renderManagementSection() {
        contentContainer.removeAllViews()
        val st = refreshBanner()
        addSectionTitle("Spieldaten- & Spielstandverwaltung")
        addActionButton("Spielordner importieren (SAF)") { folderPicker.launch(null) }
        addActionButton("ZIP-Archiv importieren (SAF)") { zipPicker.launch(arrayOf("application/zip")) }
        addActionButton("Installation prüfen") {
            val fresh = dataManager.inspectInstallation()
            val msg = if (fresh.isDataComplete) "Alle Pflichtdateien + BIG-Archive gültig!" else "Fehlend: ${fresh.missingRequiredFiles.joinToString(", ")}"
            Toast.makeText(this, msg, Toast.LENGTH_LONG).show()
            renderManagementSection()
        }
        addActionButton("Einstellungen sichern (JSON)") {
            val backup = File(dataManager.profileDir, "settings_backup.json")
            backup.writeText(settingsRepo.exportJson(currentSettings))
            Toast.makeText(this, "Gesichert nach ${backup.name}", Toast.LENGTH_SHORT).show()
        }
        addInfo("Spielstände im isolierten Profil: ${dataManager.listSaveGames().size}\n" +
            "EXE SHA-256: ${st.exeSha256 ?: "nicht importiert"}")
    }
}
