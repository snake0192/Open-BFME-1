param([switch]$SelfTest)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
. (Join-Path $PSScriptRoot 'ModernLauncher.Core.ps1')

$root = Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\Launcher-Original-Plus-1.0'
$game = Join-Path $root 'Spiel'
$reports = Join-Path $root 'Diagnosen'
$settingsPath = Join-Path $root 'Einstellungen.json'
$profileDir = Join-Path $env:APPDATA $ModernProfileLeaf

try {
    Assert-PlainPath $root
    New-Item -ItemType Directory -Force -Path $reports | Out-Null
    $savedSettings = if (Test-Path -LiteralPath $settingsPath) {
        Get-Content -LiteralPath $settingsPath -Raw | ConvertFrom-Json
    } else { $null }
    $settings = Merge-ModernSettings $savedSettings

    function Assert-GameStopped {
        if (Get-Process -Name 'lotrbfme', 'game.dat' -ErrorAction SilentlyContinue) {
            throw 'Bitte das laufende Spiel zuerst schließen.'
        }
    }

    function Format-SizeBytes([long]$Bytes) {
        '{0:N1} MB' -f ($Bytes / 1MB)
    }

    $form = New-Object Windows.Forms.Form
    $form.Text = 'BFME Modern – Original Plus 1.0'
    $form.ClientSize = New-Object Drawing.Size(800, 610)
    $form.FormBorderStyle = 'FixedDialog'
    $form.MaximizeBox = $false
    $form.StartPosition = 'CenterScreen'
    $form.Font = New-Object Drawing.Font('Segoe UI', 9)

    function Add-Label($Parent, [string]$Text, [int]$X, [int]$Y, [int]$W = 240, [int]$H = 22) {
        $l = New-Object Windows.Forms.Label
        $l.Text = $Text
        $l.Location = New-Object Drawing.Point($X, $Y)
        $l.Size = New-Object Drawing.Size($W, $H)
        $Parent.Controls.Add($l)
        $l
    }
    function Add-Combo($Parent, [int]$X, [int]$Y, [int]$W, [object[]]$Items) {
        $c = New-Object Windows.Forms.ComboBox
        $c.DropDownStyle = 'DropDownList'
        $c.Location = New-Object Drawing.Point($X, $Y)
        $c.Size = New-Object Drawing.Size($W, 24)
        $c.Items.AddRange($Items)
        $Parent.Controls.Add($c)
        $c
    }
    function Add-Check($Parent, [string]$Text, [int]$X, [int]$Y, [int]$W = 340) {
        $cb = New-Object Windows.Forms.CheckBox
        $cb.Text = $Text
        $cb.Location = New-Object Drawing.Point($X, $Y)
        $cb.Size = New-Object Drawing.Size($W, 22)
        $Parent.Controls.Add($cb)
        $cb
    }
    function Add-Button($Parent, [string]$Text, [int]$X, [int]$Y, [int]$W, [scriptblock]$Action, [int]$H = 30) {
        $b = New-Object Windows.Forms.Button
        $b.Text = $Text
        $b.Location = New-Object Drawing.Point($X, $Y)
        $b.Size = New-Object Drawing.Size($W, $H)
        $isSelfTest = [bool]$SelfTest
        $handler = {
            try { & $Action }
            catch {
                if ($isSelfTest) { throw }
                [Windows.Forms.MessageBox]::Show($_.Exception.Message, 'Original Plus 1.0')
            }
        }.GetNewClosure()
        $b.Tag = $handler
        $b.Add_Click($handler)
        $Parent.Controls.Add($b)
        $b
    }

    # --- Top Bar: Retail Source & Profile Presets ---
    $null = Add-Label $form 'Spielordner (Retail / Workshop 1.03):' 16 14 340
    $sourceBox = New-Object Windows.Forms.TextBox
    $sourceBox.Location = New-Object Drawing.Point(16, 36)
    $sourceBox.Size = New-Object Drawing.Size(610, 24)
    $sourceBox.Text = if ($settings.Source) { $settings.Source } else { Find-OriginalPlusGame }
    $form.Controls.Add($sourceBox)
    $null = Add-Button $form 'Ordner wählen' 636 33 148 {
        $dialog = New-Object Windows.Forms.FolderBrowserDialog
        $dialog.Description = 'Vollständige BFME-Installation auswählen'
        try {
            if ($dialog.ShowDialog($form) -eq 'OK') { $sourceBox.Text = $dialog.SelectedPath }
        } finally { $dialog.Dispose() }
    } 28

    $null = Add-Label $form 'Schnellprofil:' 16 74 96
    $profileBox = Add-Combo $form 116 70 210 @(
        'Original (Klassisch)', 'Modern Ausgewogen', 'Modern Hoch', 'Modern Ultra', 'Große Schlachten'
    )
    $profileBox.SelectedItem = if ($profileBox.Items.Contains($settings.Profile)) { $settings.Profile } else { 'Modern Hoch' }
    $applyProfileBtn = Add-Button $form 'Profil anwenden' 336 68 136 {
        $selected = [string]$profileBox.SelectedItem
        $preset = Get-ModernProfilePreset $selected
        Apply-SettingsToUI $preset
        $status.Text = "Profil '$selected' übernommen (zum Sichern auf Speichern oder Spielen klicken)."
    } 28

    $profileInfo = Add-Label $form "Isoliertes Spielprofil: %APPDATA%\$ModernProfileLeaf" 484 74 300 22
    $profileInfo.ForeColor = [Drawing.Color]::DarkSlateGray

    # --- Unified TabControl ---
    $tabs = New-Object Windows.Forms.TabControl
    $tabs.Location = New-Object Drawing.Point(16, 108)
    $tabs.Size = New-Object Drawing.Size(768, 412)
    $form.Controls.Add($tabs)

    $tabDisplay = New-Object Windows.Forms.TabPage 'Spiel & Anzeige'
    $tabGraphics = New-Object Windows.Forms.TabPage 'Grafik'
    $tabCamera = New-Object Windows.Forms.TabPage 'Kamera & Steuerung'
    $tabPerf = New-Object Windows.Forms.TabPage 'Performance & Verwaltung'
    $service = New-Object Windows.Forms.TabPage 'Installation'
    $tabs.TabPages.AddRange(@($tabDisplay, $tabGraphics, $tabCamera, $tabPerf, $service))

    # ==================== TAB 1: SPIEL & ANZEIGE ====================
    $null = Add-Label $tabDisplay 'Auflösung (16:9, 21:9 Ultrawide, 4K):' 20 24 270
    $resolutionBox = Add-Combo $tabDisplay 300 20 220 $ModernResolutions
    $resolutionBox.SelectedItem = if ($resolutionBox.Items.Contains($settings.Resolution)) { $settings.Resolution } else { '1920x1080' }

    $null = Add-Label $tabDisplay 'Anzeigemodus:' 20 66 270
    $displayModes = @('Rahmenloses Vollbild', 'Vollbild (Exklusiv)', 'Fenstermodus')
    $displayBox = Add-Combo $tabDisplay 300 62 220 $displayModes

    $null = Add-Label $tabDisplay 'Vertikale Synchronisation (VSync):' 20 108 270
    $vsyncBox = Add-Combo $tabDisplay 300 104 220 @('An', 'Aus', 'Standard (Retail)')

    $skipIntroCheck = Add-Check $tabDisplay 'EA-/New-Line-Startvideos überspringen (direkt ins Hauptmenü)' 20 154 520

    $dispHint = Add-Label $tabDisplay (
        "Hinweis: Rahmenloses Vollbild nutzt den stabilen D3D9-Fenstermodus (-win) ohne Fensterrahmen.`r`n" +
        "Alt+Tab funktioniert sofort ohne Direct3D-Device-Loss. Bei Auflösungswechseln oder Device-Reset`r`n" +
        "stellt 065-modern-gfx die anisotrope Filterung automatisch auf allen 8 Texturstufen wieder her."
    ) 20 202 710 72
    $dispHint.ForeColor = [Drawing.Color]::DimGray

    # ==================== TAB 2: GRAFIK ====================
    $null = Add-Label $tabGraphics 'Engine-Grafikqualität (StaticGameLOD):' 20 20 260
    $qualityBox = Add-Combo $tabGraphics 290 16 170 @('Custom', 'UltraHigh', 'High', 'Medium', 'Low')

    $null = Add-Label $tabGraphics 'Texturqualität (nur bei Custom):' 20 56 260
    $texItems = @('Volle Originaltexturen (100%)', 'Reduziert (50%)', 'Niedrig (0%)')
    $texBox = Add-Combo $tabGraphics 290 52 240 $texItems

    $null = Add-Label $tabGraphics 'Anisotrope Filterung (8 Stufen + Terrain):' 20 92 260
    $afItems = @('Aus', '2x (Retail)', '4x', '8x', '16x')
    $afBox = Add-Combo $tabGraphics 290 88 170 $afItems

    $null = Add-Label $tabGraphics 'Bloom-Auflösung (experimentell):' 20 128 260
    $bloomItems = @('256 px (Original)', '512 px (Scharf)', '1024 px (Ultra)')
    $bloomBox = Add-Combo $tabGraphics 290 124 170 $bloomItems

    $null = Add-Label $tabGraphics 'Partikel-Limit (nur bei Custom):' 20 164 260
    $partItems = @('Standard (~1000 / 31%)', 'Ausgewogen (~1550 / 50%)', 'Hoch (~2000 / 66%)', 'Maximum (~3000 / 100%)')
    $partBox = Add-Combo $tabGraphics 290 160 240 $partItems

    $shadowBufCheck = Add-Check $tabGraphics '4x Volumenschatten-Puffer (experimentell)' 20 202 440
    $shadows3DCheck = Add-Check $tabGraphics '3D-Volumenschatten (Custom: 3DShadows)' 20 232 340
    $shadows2DCheck = Add-Check $tabGraphics '2D-Schattendecals (Custom: 2DShadows)' 380 232 340
    $terrainLightCheck = Add-Check $tabGraphics 'Terrain-Beleuchtung & Lightmaps (TerrainLighting)' 20 262 340
    $softWaterCheck = Add-Check $tabGraphics 'Glatte Wasserkanten (SmoothWaterBorder)' 380 262 340
    $heatCheck = Add-Check $tabGraphics 'Hitzeeffekte (Custom: HeatEffects)' 20 292 340
    $dynLodCheck = Add-Check $tabGraphics 'Dynamisches LOD aktivieren (DynamicLOD)' 380 292 340

    $gfxHint = Add-Label $tabGraphics (
        "Hinweis: Bei Custom werden alle Einzeloptionen direkt über den nativen BFME-Pfad (TextureReduction=100 = volle Texturen)`r`n" +
        "und die 065-modern-gfx Hooks (Terrain-AF, Post-Reset-AF, Bloom, 4x Schattenpuffer) kombiniert."
    ) 20 328 720 44
    $gfxHint.ForeColor = [Drawing.Color]::DimGray

    function Update-CustomGraphicsEnabled {
        $isCustom = ([string]$qualityBox.SelectedItem -eq 'Custom')
        foreach ($ctrl in @($texBox, $partBox, $shadows3DCheck, $shadows2DCheck, $terrainLightCheck, $softWaterCheck, $heatCheck, $dynLodCheck)) {
            $ctrl.Enabled = $isCustom
        }
    }
    $qualityBox.Add_SelectedIndexChanged({ Update-CustomGraphicsEnabled })

    # ==================== TAB 3: KAMERA & STEUERUNG ====================
    $null = Add-Label $tabCamera 'Taktisches Zoom-Limit (Kampagne/Gefecht):' 20 24 280
    $zoomItems = @('100% (Original)', '125%', '150%', '175%')
    $zoomBox = Add-Combo $tabCamera 310 20 190 $zoomItems

    $null = Add-Label $tabCamera 'Sichtweite / Far-Clip-Distanz:' 20 64 280
    $clipItems = @('100% (Original)', '125%', '150%', '175%', '200%', '250%')
    $clipBox = Add-Combo $tabCamera 310 60 190 $clipItems

    $null = Add-Label $tabCamera 'Scroll-Profil (Nativer Retail-ScrollFactor):' 20 104 280
    $scrollFactorItems = @('Ruhig (25)', 'Normal (50)', 'Schnell (75)')
    $scrollFactorBox = Add-Combo $tabCamera 310 100 190 $scrollFactorItems

    $null = Add-Label $tabCamera 'Scroll-Feinabstimmung (Live-Multiplikator):' 20 144 280
    $scrollFineItems = @('85%', '100% (Standard)', '115%', '125%', '140%', '160%')
    $scrollFineBox = Add-Combo $tabCamera 310 140 190 $scrollFineItems

    $null = Add-Label $tabCamera 'Sichtfeld / Breitbild (Hor+ FOV):' 20 184 280
    $fovItems = @('Original 4:3 (Hor+ Aus)', '90%', '100% (Standard Hor+)', '105%', '110%', '115%', '120%')
    $fovBox = Add-Combo $tabCamera 310 180 220 $fovItems

    $freecamCheck = Add-Check $tabCamera 'Erweiterte Tastatur-Kamera aktivieren (Kampagne/Gefecht)' 20 228 660

    $camHint = Add-Label $tabCamera (
        "Tasten (bei aktivierter Tastatur-Kamera):  [ / ] Drehen  |  , / . Neigen  |  BildAuf / BildAb Zoom  |  Pos1 Kamera-Reset`r`n" +
        "Die Tastaturkamera prüft u. a. Letterbox, Skript-Kamerafahrten und modale Fenster.`r`n" +
        "Bitte Mausauswahl und Kameragrenzen bei geändertem Sichtfeld im Spiel prüfen."
    ) 20 264 720 74
    $camHint.ForeColor = [Drawing.Color]::DimGray

    # ==================== TAB 4: PERFORMANCE & VERWALTUNG ====================
    $null = Add-Label $tabPerf 'Zeitsteuerung / Frame-Pacing:' 20 22 220
    $pacerItems = @(
        'Original-Zeitsteuerung (Retail, 100% unverändert)',
        'CPU-schonend (native Wartefrist)',
        'Experimentell: QPC-Ziel 30,000 Hz'
    )
    $pacerBox = Add-Combo $tabPerf 246 18 486 $pacerItems

    $pacerHint = Add-Label $tabPerf (
        "Hinweis: Alle Pacing-Modi schalten sich im Multiplayer (TheNetwork != NULL) automatisch ab.`r`n" +
        "CPU-schonend verwendet die native Wartefrist. Windows kann beim Schlafen überziehen."
    ) 20 52 712 36
    $pacerHint.ForeColor = [Drawing.Color]::DimGray

    $diagnoseCheck = Add-Check $tabPerf 'Cadence-Diagnose beim Start aufzeichnen (Diagnose-*.json im Diagnoseordner)' 20 96 620

    $null = Add-Label $tabPerf 'Installation, Profil & Diagnose (G-01/G-02/G-03):' 20 136 400
    $null = Add-Button $tabPerf 'Profil / Spielstände importieren' 20 162 225 {
        Assert-GameStopped
        $dialog = New-Object Windows.Forms.FolderBrowserDialog
        $dialog.Description = 'Vorhandenes BFME-Profil mit Options.ini und Save auswählen (nichts wird überschrieben)'
        try {
            if ($dialog.ShowDialog($form) -ne 'OK') { return }
            $res = Import-ModernProfile $dialog.SelectedPath $profileDir
            $status.Text = "Import abgeschlossen: $($res.CopiedSaves) Spielstände kopiert, $($res.SkippedSaves) vorhandene behalten."
        } finally { $dialog.Dispose() }
    }
    $null = Add-Button $tabPerf 'Update installieren (Delta)' 258 162 225 {
        Assert-GameStopped
        $dialog = New-Object Windows.Forms.FolderBrowserDialog
        $dialog.Description = 'Entpackten Original-Plus-Paketordner mit Payload.json auswählen'
        try {
            if ($dialog.ShowDialog($form) -ne 'OK') { return }
            $info = Get-Content -LiteralPath (Join-Path $dialog.SelectedPath 'manifest.json') -Raw | ConvertFrom-Json
            if ($info.profile_leaf -ne $ModernProfileLeaf) { throw 'Bitte ein Original-Plus-Paket auswählen.' }
            Update-ModernPayload $dialog.SelectedPath $root
            Refresh-Storage
            $status.Text = 'Delta-Update geprüft und angewendet.'
        } finally { $dialog.Dispose() }
    }
    $null = Add-Button $tabPerf 'Dateien & Hashes prüfen' 496 162 225 {
        Assert-ModernPayload $game (Read-ModernHashes $root)
        $status.Text = 'Alle installierten Dateien stimmen mit den Prüfsummen überein.'
    }

    $null = Add-Button $tabPerf 'G-01/02/03 Asset-Diagnose' 20 204 225 {
        Assert-ManagedGame $game
        $diagScript = Join-Path $PSScriptRoot 'Start-ModernAssetDiagnosis.ps1'
        $out = & $diagScript -Installation $game
        Refresh-Storage
        $status.Text = "Asset-Diagnose erstellt: $out"
    }
    $null = Add-Button $tabPerf 'Rückfall wiederherstellen' 258 204 225 {
        Assert-GameStopped
        if ([Windows.Forms.MessageBox]::Show('Vorherige EXE und options.big aus der Rückfallsicherung wiederherstellen?', 'Rückfall', 'YesNo') -eq 'Yes') {
            Restore-ModernRollback $root
            Refresh-Storage
            $status.Text = 'Rückfallsicherung erfolgreich wiederhergestellt.'
        }
    }
    $null = Add-Button $tabPerf 'Originaleinstellungen laden' 496 204 225 {
        $preset = Get-ModernProfilePreset 'Original (Klassisch)'
        Apply-SettingsToUI $preset
        $profileBox.SelectedItem = 'Original (Klassisch)'
        $status.Text = 'Originaleinstellungen (Klassisch) geladen.'
    }

    $null = Add-Button $tabPerf 'Spielordner öffnen' 20 254 170 { Assert-ManagedGame $game; Invoke-Item -LiteralPath $game }
    $null = Add-Button $tabPerf 'Profilordner öffnen' 202 254 170 { Assert-PlainPath $profileDir; New-Item -ItemType Directory -Path $profileDir -Force | Out-Null; Invoke-Item -LiteralPath $profileDir }
    $null = Add-Button $tabPerf 'Diagnosen öffnen' 384 254 170 { Assert-PlainPath $reports; Invoke-Item -LiteralPath $reports }
    $null = Add-Button $tabPerf 'Bereinigen' 566 254 155 {
        if ([Windows.Forms.MessageBox]::Show('Rückfallsicherung und ältere Diagnoseberichte entfernen? Die letzten fünf Berichte bleiben erhalten.', 'Bereinigung', 'YesNo') -eq 'Yes') {
            Assert-GameStopped
            Assert-ManagedGame $game
            Remove-ModernBackup $root
            Remove-OldModernReports $reports
            Refresh-Storage
        }
    }

    $legalHint = Add-Label $tabPerf (
        "Delta-Distribution: Dieses Paket enthält keine Original-Spieldateien. Beim ersten Start werden lotrbfme.exe und`r`n" +
        "apt/options.big lokal aus einer geprüften Workshop- oder Modern-Basis per SHA-256-verifiziertem Delta rekonstruiert."
    ) 20 302 710 42
    $legalHint.ForeColor = [Drawing.Color]::DimGray

    # --- Helper mappings between UI controls and Settings hashtable ---
    function Select-ByPrefix($Combo, [string]$Prefix, [int]$FallbackIndex = 0) {
        for ($i = 0; $i -lt $Combo.Items.Count; $i++) {
            if ([string]$Combo.Items[$i] -like ($Prefix + '*')) { $Combo.SelectedIndex = $i; return }
        }
        $Combo.SelectedIndex = $FallbackIndex
    }

    function Apply-SettingsToUI($S) {
        if ($S.ContainsKey('Resolution') -and $resolutionBox.Items.Contains($S.Resolution)) {
            $resolutionBox.SelectedItem = $S.Resolution
        }
        $displayBox.SelectedIndex = switch ($S.DisplayMode) {
            'Rahmenlos' { 0 }
            'Vollbild'  { 1 }
            default     { 2 }
        }
        $vsyncBox.SelectedIndex = switch ($S.VSync) {
            'An'  { 0 }
            'Aus' { 1 }
            default { 2 }
        }
        if ($S.ContainsKey('SkipIntro')) { $skipIntroCheck.Checked = [bool]$S.SkipIntro }
        if ($qualityBox.Items.Contains($S.Quality)) { $qualityBox.SelectedItem = $S.Quality } else { $qualityBox.SelectedItem = 'Custom' }
        $texBox.SelectedIndex = if ([int]$S.TextureQuality -ge 75) { 0 } elseif ([int]$S.TextureQuality -ge 25) { 1 } else { 2 }
        $afBox.SelectedIndex = switch ([int]$S.AnisotropicLevel) {
            16 { 4 }
            8  { 3 }
            4  { 2 }
            2  { 1 }
            default { 0 }
        }
        $bloomBox.SelectedIndex = switch ([int]$S.BloomResolution) {
            1024 { 2 }
            512  { 1 }
            default { 0 }
        }
        $partBox.SelectedIndex = if ([int]$S.ParticleCapPct -ge 85) { 3 } elseif ([int]$S.ParticleCapPct -ge 58) { 2 } elseif ([int]$S.ParticleCapPct -ge 40) { 1 } else { 0 }
        $shadowBufCheck.Checked = [bool]$S.ShadowBufferExpanded
        $shadows3DCheck.Checked = [bool]$S.Shadows3D
        $shadows2DCheck.Checked = [bool]$S.Shadows2D
        $terrainLightCheck.Checked = [bool]$S.TerrainLighting
        $softWaterCheck.Checked = [bool]$S.SoftWater
        $heatCheck.Checked = [bool]$S.HeatEffects
        $dynLodCheck.Checked = [bool]$S.DynamicLOD
        Select-ByPrefix $zoomBox ("$([int]$S.ZoomScalePct)%") 0
        Select-ByPrefix $clipBox ("$([int]$S.ClipDistancePct)%") 0
        $scrollFactorBox.SelectedIndex = switch ([int]$S.ScrollFactor) {
            25 { 0 }
            75 { 2 }
            default { 1 }
        }
        Select-ByPrefix $scrollFineBox ("$([int]$S.ScrollFinePct)%") 1
        if ([int]$S.FovPct -eq 0) { $fovBox.SelectedIndex = 0 } else { Select-ByPrefix $fovBox ("$([int]$S.FovPct)%") 2 }
        $freecamCheck.Checked = [bool]$S.FreeCamera
        $pacerBox.SelectedIndex = switch ($S.PacerMode) {
            'CpuSchonend'        { 1 }
            'ExperimentellQpc30' { 2 }
            default              { 0 }
        }
        if ($S.ContainsKey('Diagnose')) { $diagnoseCheck.Checked = [bool]$S.Diagnose }
        Update-CustomGraphicsEnabled
    }

    function Read-SettingsFromUI {
        $s = @{}
        $s.Source = $sourceBox.Text.Trim()
        $s.Profile = [string]$profileBox.SelectedItem
        $s.Resolution = [string]$resolutionBox.SelectedItem
        $s.DisplayMode = switch ($displayBox.SelectedIndex) { 0 { 'Rahmenlos' } 1 { 'Vollbild' } default { 'Fenster' } }
        $s.VSync = switch ($vsyncBox.SelectedIndex) { 0 { 'An' } 1 { 'Aus' } default { 'Standard' } }
        $s.SkipIntro = [bool]$skipIntroCheck.Checked
        $s.Quality = [string]$qualityBox.SelectedItem
        $s.TextureQuality = switch ($texBox.SelectedIndex) { 0 { 100 } 1 { 50 } default { 0 } }
        $s.AnisotropicLevel = switch ($afBox.SelectedIndex) { 4 { 16 } 3 { 8 } 2 { 4 } 1 { 2 } default { 0 } }
        $s.BloomResolution = switch ($bloomBox.SelectedIndex) { 2 { 1024 } 1 { 512 } default { 256 } }
        $s.ParticleCapPct = switch ($partBox.SelectedIndex) { 3 { 100 } 2 { 66 } 1 { 50 } default { 31 } }
        $s.ShadowBufferExpanded = [bool]$shadowBufCheck.Checked
        $s.Shadows3D = [bool]$shadows3DCheck.Checked
        $s.Shadows2D = [bool]$shadows2DCheck.Checked
        $s.TerrainLighting = [bool]$terrainLightCheck.Checked
        $s.SoftWater = [bool]$softWaterCheck.Checked
        $s.HeatEffects = [bool]$heatCheck.Checked
        $s.DynamicLOD = [bool]$dynLodCheck.Checked
        $s.ZoomScalePct = [int]([regex]::Match([string]$zoomBox.SelectedItem, '^\d+').Value)
        $s.ClipDistancePct = [int]([regex]::Match([string]$clipBox.SelectedItem, '^\d+').Value)
        $s.ScrollFactor = switch ($scrollFactorBox.SelectedIndex) { 0 { 25 } 2 { 75 } default { 50 } }
        $s.ScrollFinePct = [int]([regex]::Match([string]$scrollFineBox.SelectedItem, '^\d+').Value)
        $s.FovPct = if ($fovBox.SelectedIndex -eq 0) { 0 } else { [int]([regex]::Match([string]$fovBox.SelectedItem, '^\d+').Value) }
        $s.FreeCamera = [bool]$freecamCheck.Checked
        $s.PacerMode = switch ($pacerBox.SelectedIndex) { 1 { 'CpuSchonend' } 2 { 'ExperimentellQpc30' } default { 'Original' } }
        $s.Diagnose = [bool]$diagnoseCheck.Checked
        $s
    }

    function Save-Settings {
        $script:settings = Read-SettingsFromUI
        Write-ModernJson $settingsPath $script:settings
        $script:settings
    }

    # --- Bottom Bar: Play, Save & Status ---
    $status = Add-Label $form '' 16 574 768 24
    $status.ForeColor = [Drawing.Color]::DarkSlateGray

    function Refresh-Storage {
        $bytes = Get-ModernTreeSizeBytes $root
        $backupBytes = Get-ModernTreeSizeBytes (Join-Path $root 'Rueckfall')
        $installedText = if ($dvdMode.Checked) { 'DVD-Profil' } elseif (Test-Path -LiteralPath (Join-Path $root 'Spielstand.json')) { 'Installiert (Original-Plus-1.0)' } else { 'Noch nicht eingerichtet' }
        $status.Text = "$installedText  |  Speicher: $(Format-SizeBytes $bytes)  |  Rückfall: $(Format-SizeBytes $backupBytes)"
    }

    $dvdMode = Add-Check $form 'DVD-Profil (ohne EXE-Patches)' 420 10 350
    $dvdMode.Checked = !(Test-Path -LiteralPath $game)
    $originalHints = @($dispHint.Text,$gfxHint.Text,$camHint.Text,$profileInfo.Text)
    function Show-DvdMode {
        $dvd = $dvdMode.Checked
        foreach ($control in @($displayBox,$vsyncBox,$skipIntroCheck,$bloomBox,$shadowBufCheck,$zoomBox,$clipBox,$scrollFineBox,$fovBox,$freecamCheck,$tabPerf,$repairBtn,$removeBtn)) {
            $control.Enabled = !$dvd
        }
        if ($dvd) {
            $dispHint.Text = 'DVD 1.03: Nur Auflösung, Grafik und Scroll-Profil. Der Originalstarter und sein Kopierschutz bleiben unverändert. Kein gesicherter DVD-Start unter Windows 11.'
            $gfxHint.Text = 'DVD: Bei Custom wirkt anisotrope Filterung nur als Ein/Aus. Keine erzwungenen 4x/8x/16x.'
            $camHint.Text = 'DVD: Nur Scroll-Profil. Kamera und Sichtfeld bleiben original.'
            $profileInfo.Text = 'DVD: gemeinsames Originalprofil'
        } else {
            $dispHint.Text = $originalHints[0]
            $gfxHint.Text = $originalHints[1]
            $camHint.Text = $originalHints[2]
            $profileInfo.Text = $originalHints[3]
        }
    }
    $dvdMode.Add_CheckedChanged({ Show-DvdMode })

    function Invoke-DvdSetup($current,[switch]$Play) {
        $start = Get-DvdLaunch $current.Source
        $profile = Get-DvdProfile
        $file = Join-Path $profile 'Options.ini'
        Assert-PlainPath $file
        $old = if ([IO.File]::Exists($file)) { [Text.Encoding]::GetEncoding(28591).GetString([IO.File]::ReadAllBytes($file)) } else { '' }
        if ($old -cne (Format-ModernOptionsIni $old $current)) {
            $question = "Grafik, Auflösung und Scrollen im gemeinsamen DVD-Profil einstellen? Die ursprüngliche Options.ini wird gesichert. Spielstände bleiben erhalten. Keine EXE-Patches.`r`n$file"
            if ([Windows.Forms.MessageBox]::Show($question,'DVD 1.03','YesNo') -ne 'Yes') { return }
            Set-DvdOptions $root $profile $current
        }
        $status.Text = 'DVD-Profil eingerichtet. Originalstarter erforderlich.'
        if ($Play) {
            $process = Start-Process @start
            if ($process.WaitForExit(1500) -and $process.ExitCode) {
                throw "DVD-Starter beendet (Code $($process.ExitCode)). Originalstart und DVD-Kompatibilität prüfen."
            }
            $status.Text = 'DVD-Starter aufgerufen. Falls kein Menü erscheint, Originalstart separat prüfen.'
        }
    }
    $null = Add-Button $tabDisplay 'DVD-Optionen wiederherstellen' 20 285 290 {
        Assert-GameStopped
        if ([Windows.Forms.MessageBox]::Show('Erste DVD-Einstellungen wiederherstellen und aktuelle Options.ini als BAK behalten?', 'DVD', 'YesNo') -eq 'Yes') {
            Restore-DvdOptions $root (Get-DvdProfile)
            $status.Text = 'DVD-Optionen wiederhergestellt.'
        }
    }
    function Initialize-Plus($current) {
        if (!(Test-Path -LiteralPath $game)) {
            if (!$current.Source) { throw 'Bitte zuerst einen vollständigen Spielordner auswählen.' }
            if (![IO.File]::Exists((Join-Path $current.Source 'ini.big'))) {
                throw 'ini.big fehlt. Bitte vollständigen installierten Spielordner wählen, keinen Ordner mit Einzeldateien.'
            }
            $engineSource = ''
            if ((Get-OriginalPlusSource $current.Source) -eq 'Retail-DE') {
                $dialog = New-Object Windows.Forms.OpenFileDialog
                $dialog.Title = 'Deutsche Retail erkannt – eigene Workshop 1.03 lotrbfme.exe als Delta-Basis wählen'
                $dialog.Filter = 'Workshop 1.03 (lotrbfme.exe)|lotrbfme.exe'
                try {
                    if ($dialog.ShowDialog($form) -ne 'OK') { throw 'Ohne separate Workshop-Basis ist die DVD-Installation nicht ausreichend.' }
                    $engineSource = $dialog.FileName
                } finally { $dialog.Dispose() }
            }
            $aptSource = ''
            if (![IO.File]::Exists((Join-Path $current.Source 'apt/options.big'))) {
                $sources = Get-UnifiedPayload $PSScriptRoot
                $null = Select-UnifiedBase (Join-Path $current.Source 'lotrbfme.exe') $sources['lotrbfme.exe'] 'lotrbfme.exe'
                $dialog = New-Object Windows.Forms.OpenFileDialog
                $dialog.Title = 'Fehlendes apt\options.big aus einer eigenen älteren Modern-Kopie wählen'
                $dialog.Filter = 'BFME-Optionsarchiv (*.big)|*.big'
                try {
                    if ($dialog.ShowDialog($form) -ne 'OK') { throw 'Archiv fehlt.' }
                    $aptSource = $dialog.FileName
                } finally { $dialog.Dispose() }
            }
            Install-ModernCopy $current.Source $root $PSScriptRoot $aptSource $engineSource
        }
        if (!(Test-Path -LiteralPath (Join-Path $root 'Spielstand.json'))) {
            Update-ModernPayload $PSScriptRoot $root
        }
    }
    $null = Add-Button $service 'Installieren' 14 12 158 {
        Assert-GameStopped
        $current = Save-Settings
        if ($dvdMode.Checked) { Invoke-DvdSetup $current; return }
        Initialize-Plus $current
        Assert-ModernPayload $game (Get-ModernPayload $PSScriptRoot)
        Refresh-Storage
    }
    $repairBtn = Add-Button $service 'EXE + APT reparieren' 182 12 172 {
        Assert-GameStopped
        Update-ModernPayload $PSScriptRoot $root -Repair
        $status.Text = 'EXE und Optionsarchiv aus der lokalen Basis wiederhergestellt.'
    }
    $exportBtn = Add-Button $service 'Profil exportieren' 364 12 166 {
        Assert-GameStopped
        $dialog = New-Object Windows.Forms.FolderBrowserDialog
        try {
            if ($dialog.ShowDialog($form) -ne 'OK') { return }
            $exportProfile = if ($dvdMode.Checked) { Get-DvdProfile } else { $profileDir }
            if (![IO.Directory]::Exists($exportProfile)) { throw 'Profil fehlt.' }
            $dest = Join-Path $dialog.SelectedPath ('Original-Plus-' + [Guid]::NewGuid().ToString('N'))
            if ($dest.StartsWith($exportProfile + '\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Ziel außerhalb des Profils wählen.' }
            $result = Import-ModernProfile $exportProfile $dest
            $status.Text = "Exportiert: $($result.CopiedSaves) Spielstände und vorhandene Options.ini."
        } finally { $dialog.Dispose() }
    }
    $removeBtn = Add-Button $service 'Deinstallieren' 540 12 185 {
        Assert-GameStopped
        if ([Windows.Forms.MessageBox]::Show('Zur Originalinstallation zurückkehren? Spielkopie und Basis werden lokal archiviert. Profil und Einstellungen bleiben erhalten.', 'Original Plus', 'YesNo') -eq 'Yes') {
            $archive = Disable-OriginalPlus $root
            [Windows.Forms.MessageBox]::Show("Deinstalliert. Archiv: $archive")
            Refresh-Storage
        }
    }
    $null = Add-Label $service 'Alte Versionen und Pakete bleiben geschützt. Nur ausgewählte Startberichte werden nach Sicherung entfernt.' 14 55 720 38
    $grid = New-Object Windows.Forms.DataGridView
    $grid.Location = New-Object Drawing.Point(14,100)
    $grid.Size = New-Object Drawing.Size(716,212)
    $grid.ReadOnly = $true
    $grid.AllowUserToAddRows = $false
    $grid.AllowUserToDeleteRows = $false
    $grid.MultiSelect = $false
    $grid.SelectionMode = 'FullRowSelect'
    foreach ($field in @('Version','Kategorie','Bytes','Pfad','Empfehlung')) { $null = $grid.Columns.Add($field,$field) }
    $grid.Columns[3].Width = 350
    $grid.Columns[4].Width = 360
    $service.Controls.Add($grid)
    $null = Add-Button $service 'Nur scannen' 14 325 190 {
        $grid.Rows.Clear()
        foreach ($item in Get-PlusInventory) {
            $index = $grid.Rows.Add($item.Version,$item.Kategorie,$item.Bytes,$item.Pfad,$item.Empfehlung)
            $grid.Rows[$index].Tag = $item
        }
        $grid.ClearSelection()
    }
    $null = Add-Button $service 'Startbericht sichern und entfernen' 220 325 295 {
        Assert-GameStopped
        if (!$grid.SelectedRows.Count) { throw 'Erst scannen und einen Startbericht wählen.' }
        $row = $grid.SelectedRows[0]
        if (!$row.Tag.Hash) { throw 'Geschützter Fund.' }
        if ([Windows.Forms.MessageBox]::Show("Sichern und danach löschen? $($row.Tag.Pfad)", 'Original Plus', 'YesNo') -eq 'Yes') {
            $folder = Backup-PlusReport $row.Tag
            $grid.Rows.Remove($row)
            [Windows.Forms.MessageBox]::Show("Sicherung: $folder")
        }
    }

    $playBtn = Add-Button $form 'Spielen (Original Plus 1.0)' 16 530 240 {
        Assert-GameStopped
        $current = Save-Settings
        if ($dvdMode.Checked) { Invoke-DvdSetup $current -Play; return }
        Initialize-Plus $current
        Assert-ManagedGame $game
        Assert-ModernPayload $game (Read-ModernHashes $root)
        # A first-install rollback can contain the vanilla EXE, which uses
        # the original AppData profile. Check identity before every launch.
        $diagnosticIdentity = Get-ModernDiagnosticIdentity $PSScriptRoot $game

        if ($profileDir.Length -gt 220) { throw 'Der AppData-Profilpfad ist zu lang.' }
        Assert-PlainPath $profileDir
        New-Item -ItemType Directory -Path $profileDir -Force | Out-Null
        $optionsPath = Join-Path $profileDir 'Options.ini'
        Set-ModernOptionsFile $optionsPath $current

        $launch = Get-ModernLaunchEnvironment $current
        $id = [Guid]::NewGuid().ToString('N')
        $log = Join-Path $reports "Lauf-$id.jsonl"
        $savedEnv = @{}
        $allKeys = @($launch.Environment.Keys) + @('BFME_CADENCE_PATH')
        foreach ($k in $allKeys) {
            $savedEnv[$k] = [Environment]::GetEnvironmentVariable($k, 'Process')
        }

        $form.Hide()
        try {
            foreach ($k in $launch.Environment.Keys) {
                [Environment]::SetEnvironmentVariable($k, $launch.Environment[$k], 'Process')
            }
            [Environment]::SetEnvironmentVariable('BFME_CADENCE_PATH', $(if ($current.Diagnose) { $log } else { $null }), 'Process')
            $arguments = if ($launch.UseWindowArg) { @{ ArgumentList='-win' } } else { @{} }
            $processStartUtc = [DateTime]::UtcNow.ToString('o')
            $process = Start-Process -FilePath (Join-Path $game 'lotrbfme.exe') -WorkingDirectory $game @arguments -PassThru
            $process.WaitForExit()
            if ($current.Diagnose -or $process.ExitCode) {
                $analysis = $null; $analysisError = $null; $analysisStderr = $null; $retainedLog = $null; $rawSha256 = $null
                if (Test-Path -LiteralPath $log) {
                    $python = Find-ModernPython
                    $analyzer = Join-Path $PSScriptRoot 'cadence_analyze.py'
                    $result = Invoke-ModernProcess $python.Executable ($python.Prefix + '"' + $analyzer + '" --json "' + $log + '"')
                    if ($result.ExitCode -eq 0) { $analysis = $result.Output | ConvertFrom-Json }
                    else { $analysisError = 'Auswertung fehlgeschlagen.'; $analysisStderr = $result.Error }
                    $retainedLog = "Diagnose-$id.jsonl"
                    $rawSha256 = (Get-FileHash -LiteralPath $log -Algorithm SHA256).Hash
                    Move-Item -LiteralPath $log -Destination (Join-Path $reports $retainedLog)
                } elseif ($current.Diagnose) { $analysisError = 'Keine Messdaten aus dem Spiel erhalten.' }
                Write-ModernJson (Join-Path $reports "Diagnose-$id.json") @{
                    Exitcode=$process.ExitCode; Auswertung=$analysis; Fehler=$analysisError
                    StandardError=$analysisStderr; Rohdaten=$retainedLog; Version=$ModernVersion
                    DiagnoseEXE=$diagnosticIdentity; ProzessID=$process.Id; ProzessStartUtc=$processStartUtc
                    RohdatenSha256=$rawSha256; StartvideosUebersprungen=$current.SkipIntro
                    Anzeigemodus=$current.DisplayMode; PacerModus=$current.PacerMode
                    Arbeitsverzeichnis=$game; Profilpfad=$profileDir; Quelle=$current.Source
                    Startparameter=$(if ($launch.UseWindowArg) { '-win' } else { '' })
                    LauncherEinstellungen=$current; NativeUmgebung=$launch.Environment
                    AptSha256=(Get-FileHash -LiteralPath (Join-Path $game 'apt/options.big')).Hash
                }
                Remove-OldModernReports $reports
            }
            if ($process.ExitCode) { throw "Spiel beendet mit Exitcode $($process.ExitCode)." }
        } finally {
            foreach ($k in $savedEnv.Keys) {
                [Environment]::SetEnvironmentVariable($k, $savedEnv[$k], 'Process')
            }
            $form.Show()
            Assert-PlainPath $log
            if ([IO.File]::Exists($log)) { [IO.File]::Delete($log) }
        }
        Refresh-Storage
    } 36
    $playBtn.Font = New-Object Drawing.Font('Segoe UI', 9.5, [Drawing.FontStyle]::Bold)

    $saveBtn = Add-Button $form 'Einstellungen speichern' 268 530 180 {
        $null = Save-Settings
        $status.Text = 'Einstellungen gespeichert.'
    } 36

    $null = Add-Button $form 'Beenden' 654 530 130 { $form.Close() } 36

    Apply-SettingsToUI $settings
    Show-DvdMode
    Refresh-Storage
    if ($SelfTest) {
        try {
            $dvdMode.Checked = $true
            if ($zoomBox.Enabled -or $vsyncBox.Enabled -or !$resolutionBox.Enabled) { throw 'DVD mode control mismatch' }
            $dvdMode.Checked = $false
            if (!$zoomBox.Enabled) { throw 'Native controls remained disabled' }
            foreach ($presetName in @('Original (Klassisch)', 'Modern Ausgewogen', 'Modern Hoch', 'Modern Ultra', 'Große Schlachten')) {
                $profileBox.SelectedItem = $presetName
                & $applyProfileBtn.Tag
                $readBack = Read-SettingsFromUI
                if ($readBack.Profile -ne $presetName) { throw "SelfTest profile mismatch: $presetName" }
                if ($presetName -eq 'Original (Klassisch)' -and ($readBack.DisplayMode -ne 'Vollbild' -or $readBack.FovPct -ne 0)) {
                    throw 'SelfTest Original preset did not update UI controls'
                }
                if ($presetName -eq 'Modern Ultra' -and ($readBack.BloomResolution -ne 1024 -or $readBack.AnisotropicLevel -ne 16)) {
                    throw 'SelfTest Modern Ultra preset did not update UI controls'
                }
            }
            $sourceBox.Text = 'C:\Temp\BFME-Dummy'
            & $saveBtn.Tag
            if (!(Test-Path -LiteralPath $settingsPath)) { throw 'SelfTest did not save Einstellungen.json' }
            $reloaded = Merge-ModernSettings (Get-Content -LiteralPath $settingsPath -Raw | ConvertFrom-Json)
            if ($reloaded.Source -ne 'C:\Temp\BFME-Dummy') { throw 'SelfTest saved source mismatch' }
            Refresh-Storage
            Write-Output 'ModernLauncher.ps1 WinForms SelfTest passed.'
        } finally {
            $form.Dispose()
        }
        exit 0
    }
    $null = $form.ShowDialog()
} catch {
    if ($SelfTest) { throw }
    [Windows.Forms.MessageBox]::Show($_.Exception.Message, 'Original Plus 1.0')
    exit 1
}
