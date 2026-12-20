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

    private val worker = java.util.concurrent.Executors.newSingleThreadExecutor()

    private fun background(work: () -> String) {
        statusBanner.text = "Verarbeitung läuft …"
        worker.execute {
            val result = runCatching(work).getOrElse { "Fehler: ${it.message}" }
            runOnUiThread { statusBanner.text = result }
        }
    }

    private val folderPicker = registerForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        if (uri != null) background { dataManager.importData(uri, false) }
    }
    private val zipPicker = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) background { dataManager.importData(uri, true) }
    }

    private fun exportPicker(probe: Boolean) =
        registerForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
            if (uri != null) background {
                val path = dataManager.export(uri, probe)
                getSharedPreferences("export", MODE_PRIVATE).edit().putString("path", path).apply()
                "Export abgeschlossen: $path"
            }
        }

    private val probePicker = exportPicker(true)
    private val gamePicker = exportPicker(false)

    override fun onDestroy() {
        worker.shutdown()
        super.onDestroy()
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
            text = "BFME Modern Android Testbuild"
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

    private fun refreshBanner() {
        statusBanner.text = NativeBridge.nativeGetVersion()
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
        refreshBanner()
        addInfo("Externe Runtime • Winlator 11.3. Nach Installation zuerst öffnen und einen eigenen Container anlegen.")
        addActionButton("Winlator laden und SHA-256 prüfen") {
            background {
                val intent = RuntimeInstaller(this).download()
                runOnUiThread {
                    runCatching { startActivity(intent) }.onFailure { statusBanner.text = it.message }
                }
                "APK geprüft. Installation in Android bestätigen."
            }
        }
        addActionButton("Winlator öffnen") {
            val intent = packageManager.getLaunchIntentForPackage("com.winlator")
            if (intent != null) startActivity(intent) else statusBanner.text = "Winlator fehlt"
        }
        addInfo("Für jeden Export einen leeren Unterordner in Download auswählen. EXE in Winlator selbst öffnen.")
        addActionButton("Win32 / Direct3D 9 Test exportieren") { probePicker.launch(null) }
        addActionButton("Importiertes Spiel exportieren") { gamePicker.launch(null) }
        addActionButton("Letzten Export in Winlator öffnen") {
            val path = getSharedPreferences("export", MODE_PRIVATE).getString("path", null)
            if (path == null) {
                statusBanner.text = "Zuerst exportieren"
            } else {
                val id = android.widget.EditText(this).apply {
                    inputType = android.text.InputType.TYPE_CLASS_NUMBER
                    hint = "Vorhandene Container-ID"
                }
                androidx.appcompat.app.AlertDialog.Builder(this).setTitle(path).setView(id)
                    .setPositiveButton("Öffnen") { _, _ ->
                        runCatching {
                            val number = id.text.toString().toInt()
                            require(number > 0)
                            startActivity(Intent().setClassName("com.winlator", "com.winlator.MainActivity")
                                .putExtra("container_id", number).putExtra("start_path", path))
                        }.onFailure { statusBanner.text = it.message }
                    }.setNegativeButton("Abbrechen", null).show()
            }
        }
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
                val fps = 30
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

    private fun renderManagementSection() {
        contentContainer.removeAllViews()
        refreshBanner()
        addInfo("Nur vertrauenswürdige eigene Daten verwenden. Optional Unified031 mit Payload.json und Deltas im Spielordner ablegen. Ein erfolgreicher Import ersetzt die interne Kopie.")
        addActionButton("Spielordner importieren") { folderPicker.launch(null) }
        addActionButton("ZIP importieren") { zipPicker.launch(arrayOf("application/zip")) }
        addActionButton("Basisdateien prüfen") { background { dataManager.inspect() } }
    }
}
