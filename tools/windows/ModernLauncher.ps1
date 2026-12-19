Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
. (Join-Path $PSScriptRoot 'ModernLauncher.Core.ps1')

# Isolated 0.30-Gemini managed directory and mutex so 0.30-Gemini never collides
# with existing 0.10/0.29 installations or any parallel test branch.
$root = Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\Launcher-0.30-Gemini'
$game = Join-Path $root 'Spiel'
$reports = Join-Path $root 'Diagnosen'
$settingsPath = Join-Path $root 'Einstellungen.json'
$mutex = [Threading.Mutex]::new($false, 'Local\Open-BFME-Modern-Launcher-030-Gemini')
try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
if (!$locked) { [Windows.Forms.MessageBox]::Show('Der BFME Modern 0.30-Gemini Launcher läuft bereits.') | Out-Null; return }

try {
Assert-PlainPath $root
Assert-PlainPath $reports
New-Item -ItemType Directory -Path $reports -Force | Out-Null

$saved = $null
Assert-PlainPath $settingsPath
if (Test-Path -LiteralPath $settingsPath) {
    $saved = Get-Content -LiteralPath $settingsPath -Raw | ConvertFrom-Json
}
$settings = Merge-ModernSettings $saved

# Detect native primary monitor resolution for convenient selection.
$nativeRes = $null
try {
    $bounds = [Windows.Forms.Screen]::PrimaryScreen.Bounds
    if ($bounds.Width -ge 800 -and $bounds.Height -ge 600) {
        $nativeRes = "$($bounds.Width)x$($bounds.Height)"
    }
} catch { }
if ($null -eq $saved -and $nativeRes) {
    $settings.Resolution = $nativeRes
}

if (!$settings.Source) {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\Launcher-0.10\Spiel'),
        (Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\0.1-dev-Test'),
        (Join-Path ${env:ProgramFiles(x86)} 'EA GAMES\Die Schlacht um Mittelerde'),
        (Join-Path ${env:ProgramFiles(x86)} 'EA GAMES\The Battle for Middle-earth')
    )
    foreach ($key in @('HKLM:\SOFTWARE\WOW6432Node\EA GAMES\The Battle for Middle-earth',
                       'HKLM:\SOFTWARE\EA GAMES\The Battle for Middle-earth')) {
        $entry = Get-ItemProperty -LiteralPath $key -Name InstallPath -ErrorAction SilentlyContinue
        if ($entry) { $candidates += $entry.InstallPath }
    }
    foreach ($candidate in $candidates) {
        if ($candidate -and (Test-Path -LiteralPath (Join-Path $candidate 'lotrbfme.exe'))) {
            $settings.Source = $candidate
            break
        }
    }
}

$bgDark = [Drawing.ColorTranslator]::FromHtml('#15181D')
$panelBg = [Drawing.ColorTranslator]::FromHtml('#22262E')
$gold = [Drawing.ColorTranslator]::FromHtml('#C8A972')
$textLight = [Drawing.ColorTranslator]::FromHtml('#EDE9E1')
$textMuted = [Drawing.ColorTranslator]::FromHtml('#A7AFBC')

$form = New-Object Windows.Forms.Form
$form.Text = "BFME Modern $ModernVersion"
$form.ClientSize = [Drawing.Size]::new(760, 620)
$form.AutoScaleMode = 'Dpi'
$form.StartPosition = 'CenterScreen'
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.BackColor = $bgDark
$form.ForeColor = $textLight
$form.Font = [Drawing.Font]::new('Segoe UI', 9.5)

function Add-To($parent, $control, $x, $y, $w, $h) {
    $control.SetBounds($x, $y, $w, $h)
    $parent.Controls.Add($control)
    $control
}
function Add-Label($parent, $caption, $x, $y, $w, $h = 24) {
    $c = New-Object Windows.Forms.Label
    $c.Text = $caption
    $c.ForeColor = $textLight
    Add-To $parent $c $x $y $w $h
}
function Add-Choice($parent, $values, $selected, $x, $y, $w) {
    $c = New-Object Windows.Forms.ComboBox
    $c.DropDownStyle = 'DropDownList'
    $c.BackColor = $panelBg
    $c.ForeColor = $textLight
    $c.Items.AddRange($values)
    $idx = $c.Items.IndexOf($selected)
    $c.SelectedIndex = [Math]::Max(0, $idx)
    Add-To $parent $c $x $y $w 28
}
function Add-Check($parent, $caption, $checked, $x, $y, $w) {
    $c = New-Object Windows.Forms.CheckBox
    $c.Text = $caption
    $c.Checked = [bool]$checked
    $c.ForeColor = $textLight
    Add-To $parent $c $x $y $w 26
}
function Add-Button($parent, $caption, $x, $y, $w, $action, $primary = $false) {
    $c = New-Object Windows.Forms.Button
    $c.Text = $caption
    $c.FlatStyle = 'Flat'
    $c.BackColor = if ($primary) { [Drawing.ColorTranslator]::FromHtml('#3A3122') } else { $panelBg }
    $c.ForeColor = if ($primary) { $gold } else { $textLight }
    $c.FlatAppearance.BorderColor = $gold
    $c.Tag = $action
    $c.Add_Click({
        param($sender, $eventArgs)
        try { & $sender.Tag } catch {
            [Windows.Forms.MessageBox]::Show($_.Exception.Message, "BFME Modern $ModernVersion") | Out-Null
        }
    })
    Add-To $parent $c $x $y $w 34
}

# Header
$title = Add-Label $form 'BFME Modern' 22 14 360 38
$title.Font = [Drawing.Font]::new('Segoe UI', 19, [Drawing.FontStyle]::Bold)
$title.ForeColor = $gold
$verLbl = Add-Label $form $ModernVersion 580 24 158 26
$verLbl.TextAlign = 'MiddleRight'
$verLbl.ForeColor = $textMuted

# Source installation row
$null = Add-Label $form 'Ausgangsinstallation (Original 1.03 oder geprüfte Testfassung – wird unverändert kopiert)' 22 58 716 22
$sourceBox = New-Object Windows.Forms.TextBox
$sourceBox.Text = $settings.Source
$sourceBox.BackColor = $panelBg
$sourceBox.ForeColor = $textLight
$null = Add-To $form $sourceBox 22 82 574 28
$null = Add-Button $form 'Durchsuchen' 608 79 130 {
    $dialog = New-Object Windows.Forms.FolderBrowserDialog
    try { if ($dialog.ShowDialog($form) -eq 'OK') { $sourceBox.Text = $dialog.SelectedPath } }
    finally { $dialog.Dispose() }
}

# Tabs
$tabs = New-Object Windows.Forms.TabControl
$null = Add-To $form $tabs 22 122 716 330

$tabGfx = New-Object Windows.Forms.TabPage 'Grafik & Anzeige'
$tabCam = New-Object Windows.Forms.TabPage 'Kamera & Komfort'
$tabPerf = New-Object Windows.Forms.TabPage 'Performance & Diagnose'
foreach ($t in @($tabGfx, $tabCam, $tabPerf)) {
    $t.BackColor = $bgDark
    $t.ForeColor = $textLight
    $tabs.TabPages.Add($t)
}

# --- Tab 1: Grafik & Anzeige ---
$profileNames = @('Modern Hoch', 'Modern Ultra', 'Modern Ausgewogen', 'Große Schlachten', 'Original (Klassisch)', 'Benutzerdefiniert')
$null = Add-Label $tabGfx 'Grafikprofil' 16 14 190
$profileBox = Add-Choice $tabGfx $profileNames $settings.Profile 16 38 190

$resOptions = [System.Collections.ArrayList]@('1024x768','1280x720','1600x900','1920x1080','2560x1080','2560x1440','3440x1440','3840x2160')
if ($nativeRes -and !$resOptions.Contains($nativeRes)) { [void]$resOptions.Insert(0, $nativeRes) }
if ($settings.Resolution -and !$resOptions.Contains($settings.Resolution)) { [void]$resOptions.Add($settings.Resolution) }
$null = Add-Label $tabGfx 'Auflösung' 222 14 145
$resolutionBox = Add-Choice $tabGfx ($resOptions.ToArray()) $settings.Resolution 222 38 145

$null = Add-Label $tabGfx 'Anzeigemodus' 383 14 150
$displayModeBox = Add-Choice $tabGfx @('Rahmenlos','Vollbild','Fenster') $settings.DisplayMode 383 38 150

$null = Add-Label $tabGfx 'Engine-LOD' 549 14 140
$qualityBox = Add-Choice $tabGfx @('Custom','UltraHigh','High','Medium','Low') $settings.Quality 549 38 140

$afLabels = @('Original (2x)','4x','8x','16x (Empfohlen)')
$afValues = @(0, 4, 8, 16)
$afSel = switch ([int]$settings.AnisotropicLevel) { 4 {'4x'} 8 {'8x'} 16 {'16x (Empfohlen)'} default {'Original (2x)'} }
$null = Add-Label $tabGfx 'Anisotrope Filterung' 16 78 155
$afBox = Add-Choice $tabGfx $afLabels $afSel 16 102 155

$bloomLabels = @('Original (256 px)','Hoch (512 px)','Ultra (1024 px)')
$bloomValues = @(256, 512, 1024)
$bloomSel = switch ([int]$settings.BloomResolution) { 512 {'Hoch (512 px)'} 1024 {'Ultra (1024 px)'} default {'Original (256 px)'} }
$null = Add-Label $tabGfx 'Bloom-/Glow-Auflösung' 187 78 155
$bloomBox = Add-Choice $tabGfx $bloomLabels $bloomSel 187 102 155

$clipLabels = @('Original (1.0x)','Erweitert (1.25x)','Weit (1.5x)','Sehr weit (2.0x)','Maximal (2.5x)')
$clipValues = @(100, 125, 150, 200, 250)
$clipSel = switch ([int]$settings.ClipDistancePct) { 125 {'Erweitert (1.25x)'} 150 {'Weit (1.5x)'} 200 {'Sehr weit (2.0x)'} 250 {'Maximal (2.5x)'} default {'Original (1.0x)'} }
$null = Add-Label $tabGfx 'Sichtweite (Clip-Distanz)' 358 78 165
$clipBox = Add-Choice $tabGfx $clipLabels $clipSel 358 102 165

$particleLabels = @('500','1000','1500','2000','3000')
$particleSel = if ($particleLabels -contains [string]$settings.ParticleCap) { [string]$settings.ParticleCap } else { '2000' }
$null = Add-Label $tabGfx 'Partikellimit' 539 78 150
$particleBox = Add-Choice $tabGfx $particleLabels $particleSel 539 102 150

$chkShadowBuf = Add-Check $tabGfx 'Schattenpuffer 4x für große Schlachten (16384V / 32768I)' $settings.ShadowBufferExpanded 16 146 420
$chkFullTex   = Add-Check $tabGfx 'Volle Texturauflösung (keine Reduktion)' $settings.FullTextures 16 176 310
$chk3DShadow  = Add-Check $tabGfx '3D-Schatten (Volumetrisch)' $settings.Shadows3D 16 206 230
$chk2DShadow  = Add-Check $tabGfx '2D-Schatten / Decals' $settings.Shadows2D 16 236 230
$chkSoftWater = Add-Check $tabGfx 'Weiche Wasserkanten' $settings.SoftWater 358 176 230
$chkHeat      = Add-Check $tabGfx 'Hitzeeffekte' $settings.HeatEffects 358 206 230
$chkDynLod    = Add-Check $tabGfx 'Dynamisches LOD (Performance)' $settings.DynamicLOD 358 236 260

$gfxHint = Add-Label $tabGfx 'Hinweis: Im Spiel ist zusätzlich der Custom-Graphics-Tab per F11 erreichbar. Alle Options.ini-Änderungen werden nach Spielende automatisch zurückgesetzt.' 16 268 672 30
$gfxHint.ForeColor = $textMuted

# --- Tab 2: Kamera & Komfort ---
$fovLabels = @('Aus (Original 4:3)','Hor+ 95%','Hor+ 100% (Empfohlen)','Hor+ 105%','Hor+ 110%','Hor+ 115%')
$fovValues = @(0, 95, 100, 105, 110, 115)
$fovSel = switch ([int]$settings.FovPct) { 0 {'Aus (Original 4:3)'} 95 {'Hor+ 95%'} 105 {'Hor+ 105%'} 110 {'Hor+ 110%'} 115 {'Hor+ 115%'} default {'Hor+ 100% (Empfohlen)'} }
$null = Add-Label $tabCam 'Breitbild Hor+ & Sichtfeld (FOV)' 16 18 220
$fovBox = Add-Choice $tabCam $fovLabels $fovSel 16 44 210

$zoomLabels = @('Original (1.0x)','Komfort (1.25x)','Taktisch (1.5x)','Große Schlachten (1.75x)')
$zoomValues = @(100, 125, 150, 175)
$zoomSel = switch ([int]$settings.ZoomScalePct) { 125 {'Komfort (1.25x)'} 150 {'Taktisch (1.5x)'} 175 {'Große Schlachten (1.75x)'} default {'Original (1.0x)'} }
$null = Add-Label $tabCam 'Taktischer Zoom-Bereich (Mausrad & Taste)' 246 18 260
$zoomBox = Add-Choice $tabCam $zoomLabels $zoomSel 246 44 210

$scrollLabels = @('Sanft (0.85x)','Original (1.0x)','Komfort (1.25x)','Schnell (1.35x)','Sehr schnell (1.75x)')
$scrollValues = @(85, 100, 125, 135, 175)
$scrollSel = switch ([int]$settings.ScrollSpeedPct) { 85 {'Sanft (0.85x)'} 125 {'Komfort (1.25x)'} 135 {'Schnell (1.35x)'} 175 {'Sehr schnell (1.75x)'} default {'Original (1.0x)'} }
$null = Add-Label $tabCam 'Kamera-Scrollgeschwindigkeit' 476 18 210
$scrollBox = Add-Choice $tabCam $scrollLabels $scrollSel 476 44 210

$chkFreeCam = Add-Check $tabCam 'Freie Spieler-Kamera in Kampagne & Gefecht aktivieren (12 Sicherheits-Gates)' $settings.FreeCamera 16 96 660
$camKeys = Add-Label $tabCam "Tastenbelegung (nur im freien Spiel – Cutscenes, Menüs & Multiplayer bleiben geschützt):`r`n  [  /  ]  Kamera drehen    ·    ,  /  .  Kamera neigen    ·    Bild↑ / Bild↓  Zoom    ·    Pos1  Standardansicht" 34 126 654 46
$camKeys.ForeColor = $textMuted

$chkSkipIntro = Add-Check $tabCam 'EA-/Logo-Startvideos beim Spielstart überspringen (Kampagnenvideos bleiben erhalten)' $settings.SkipIntro 16 188 660

$camSafety = Add-Label $tabCam 'Sicherheit: Original-Spielgeschwindigkeit, Mausprojektion/Einheitenauswahl und alle Kampagnenskripte bleiben unverändert. Bei erweitertem Zoom wird die Clip-Distanz automatisch mitgeführt.' 16 232 670 48
$camSafety.ForeColor = $textMuted

# --- Tab 3: Performance & Diagnose ---
$pacerLabels = @('Präzisions-Pacer 30 Hz (Empfohlen – weniger CPU & Ruckler)','Original-Limiter (30 Hz)')
$pacerSel = if ($settings.PrecisionPacer) { $pacerLabels[0] } else { $pacerLabels[1] }
$null = Add-Label $tabPerf 'Frame-Pacing & CPU-Entlastung' 16 18 420
$pacerBox = Add-Choice $tabPerf $pacerLabels $pacerSel 16 44 430

$null = Add-Label $tabPerf 'VSync (Bildsynchronisation)' 468 18 220
$vsyncBox = Add-Choice $tabPerf @('An','Aus','Standard') $settings.VSync 468 44 220

$fpsInfo = Add-Label $tabPerf 'Bildrate: 30,000 Hz Original-Takt (5,000 Hz Logik). Der Präzisions-Pacer ersetzt die 100%-CPU-Warteschleife (Sleep(0)) durch QPC + Sleep(1) ohne Änderung der Spielgeschwindigkeit. Native 60 FPS bleibt gesperrt (siehe RENDER_EVIDENCE.md).' 16 86 672 50
$fpsInfo.ForeColor = $textMuted

$chkDiagnose = Add-Check $tabPerf 'Diagnose beim Spielstart aufzeichnen (Cadence-JSONL & Bericht)' $settings.Diagnose 16 150 640

$isoInfo = Add-Label $tabPerf "Isoliertes Profil: $root`r`nUnabhängig von 0.10/0.29-dev, 0.30-Codex und der Originalinstallation." 16 190 672 44
$isoInfo.ForeColor = $textMuted
$null = Add-Button $tabPerf 'Rückfall & alte Berichte bereinigen' 16 244 270 {
    if ([Windows.Forms.MessageBox]::Show('Rückfallsicherung und ältere Diagnoseberichte entfernen? Die letzten fünf Berichte bleiben erhalten.', 'Bereinigung', 'YesNo') -eq 'Yes') {
        Assert-GameStopped
        Assert-ManagedGame $game
        Assert-ModernPayload $game (Read-ModernHashes $root)
        Remove-ModernBackup $root
        Remove-OldModernReports $reports
        Refresh-Storage
    }
}

$script:applyingPreset = $false
function Apply-SettingsToUi($s) {
    $script:applyingPreset = $true
    try {
        $displayModeBox.SelectedIndex = [Math]::Max(0, $displayModeBox.Items.IndexOf($s.DisplayMode))
        $qualityBox.SelectedIndex = [Math]::Max(0, $qualityBox.Items.IndexOf($s.Quality))
        $afIdx = [Array]::IndexOf($afValues, [int]$s.AnisotropicLevel)
        $afBox.SelectedIndex = if ($afIdx -ge 0) { $afIdx } else { 0 }
        $blIdx = [Array]::IndexOf($bloomValues, [int]$s.BloomResolution)
        $bloomBox.SelectedIndex = if ($blIdx -ge 0) { $blIdx } else { 0 }
        $clIdx = [Array]::IndexOf($clipValues, [int]$s.ClipDistancePct)
        $clipBox.SelectedIndex = if ($clIdx -ge 0) { $clIdx } else { 0 }
        $pIdx = $particleBox.Items.IndexOf([string]$s.ParticleCap)
        $particleBox.SelectedIndex = if ($pIdx -ge 0) { $pIdx } else { 3 }
        $chkShadowBuf.Checked = [bool]$s.ShadowBufferExpanded
        $chkFullTex.Checked = [bool]$s.FullTextures
        $chk3DShadow.Checked = [bool]$s.Shadows3D
        $chk2DShadow.Checked = [bool]$s.Shadows2D
        $chkSoftWater.Checked = [bool]$s.SoftWater
        $chkHeat.Checked = [bool]$s.HeatEffects
        $chkDynLod.Checked = [bool]$s.DynamicLOD

        $fIdx = [Array]::IndexOf($fovValues, [int]$s.FovPct)
        $fovBox.SelectedIndex = if ($fIdx -ge 0) { $fIdx } else { 2 }
        $zIdx = [Array]::IndexOf($zoomValues, [int]$s.ZoomScalePct)
        $zoomBox.SelectedIndex = if ($zIdx -ge 0) { $zIdx } else { 0 }
        $scIdx = [Array]::IndexOf($scrollValues, [int]$s.ScrollSpeedPct)
        $scrollBox.SelectedIndex = if ($scIdx -ge 0) { $scIdx } else { 1 }
        $chkFreeCam.Checked = [bool]$s.FreeCamera

        $pacerBox.SelectedIndex = if ($s.PrecisionPacer) { 0 } else { 1 }
        $vsyncBox.SelectedIndex = [Math]::Max(0, $vsyncBox.Items.IndexOf($s.VSync))
    } finally {
        $script:applyingPreset = $false
    }
}

$profileBox.Add_SelectedIndexChanged({
    if ($script:applyingPreset) { return }
    $selected = [string]$profileBox.SelectedItem
    if ($selected -eq 'Benutzerdefiniert') { return }
    $preset = Get-ModernProfilePreset $selected
    Apply-SettingsToUi $preset
    $status.Text = "Profil '$selected' übernommen."
})

function Read-SettingsFromUi {
    $settings.Source = $sourceBox.Text.Trim()
    $settings.Profile = [string]$profileBox.SelectedItem
    $settings.Resolution = [string]$resolutionBox.SelectedItem
    $settings.DisplayMode = [string]$displayModeBox.SelectedItem
    $settings.Quality = [string]$qualityBox.SelectedItem
    $settings.AnisotropicLevel = $afValues[$afBox.SelectedIndex]
    $settings.BloomResolution = $bloomValues[$bloomBox.SelectedIndex]
    $settings.ClipDistancePct = $clipValues[$clipBox.SelectedIndex]
    $settings.ParticleCap = [int]$particleBox.SelectedItem
    $settings.ShadowBufferExpanded = $chkShadowBuf.Checked
    $settings.FullTextures = $chkFullTex.Checked
    $settings.Shadows3D = $chk3DShadow.Checked
    $settings.Shadows2D = $chk2DShadow.Checked
    $settings.SoftWater = $chkSoftWater.Checked
    $settings.HeatEffects = $chkHeat.Checked
    $settings.DynamicLOD = $chkDynLod.Checked
    $settings.FovPct = $fovValues[$fovBox.SelectedIndex]
    $settings.ZoomScalePct = $zoomValues[$zoomBox.SelectedIndex]
    $settings.ScrollSpeedPct = $scrollValues[$scrollBox.SelectedIndex]
    $settings.FreeCamera = $chkFreeCam.Checked
    $settings.SkipIntro = $chkSkipIntro.Checked
    $settings.PrecisionPacer = ($pacerBox.SelectedIndex -eq 0)
    $settings.VSync = [string]$vsyncBox.SelectedItem
    $settings.Diagnose = $chkDiagnose.Checked
}

function Save-Settings {
    Read-SettingsFromUi
    Write-ModernJson $settingsPath $settings
}

function Assert-GameStopped {
    if (Get-Process -Name 'lotrbfme','game' -ErrorAction SilentlyContinue) { throw 'Bitte zuerst das laufende Spiel schließen.' }
}

$status = Add-Label $form '' 22 562 716 46
$status.ForeColor = $textMuted

function Refresh-Storage {
    $bytes = 0
    if (Test-Path -LiteralPath $game) {
        $bytes = (Get-PlainTree $game | Where-Object { !$_.PSIsContainer } | Measure-Object Length -Sum).Sum
    }
    $backupBytes = 0
    $backup = Join-Path $root 'Rueckfall'
    if (Test-Path -LiteralPath $backup) {
        $backupBytes = (Get-PlainTree $backup | Where-Object { !$_.PSIsContainer } | Measure-Object Length -Sum).Sum
    }
    $status.Text = "Verwaltet {0:N1} MB · Rückfallsicherung {1:N1} MB · Profil: {2}" -f (($bytes+$backupBytes)/1MB),($backupBytes/1MB),$settings.Profile
}

# Bottom Action Buttons (2 tidy rows)
$null = Add-Button $form 'Spielen' 22 468 168 {
    Assert-GameStopped
    Save-Settings
    if (!(Test-Path -LiteralPath $game)) { Install-ModernCopy $settings.Source $root (Get-ModernPayload $PSScriptRoot) }
    if (!(Test-Path -LiteralPath (Join-Path $root 'Spielstand.json'))) { Update-ModernPayload $PSScriptRoot $root }
    Assert-ManagedGame $game
    Assert-ModernPayload $game (Read-ModernHashes $root)
    $diagnosticIdentity = Get-ModernDiagnosticIdentity $PSScriptRoot $game

    $profile = Join-Path $env:APPDATA 'Meine Die Schlacht um Mittelerde-Dateien'
    $options = Join-Path $profile 'Options.ini'
    Assert-PlainPath $options
    New-Item -ItemType Directory -Path $profile -Force | Out-Null
    $original = $null
    if (Test-Path -LiteralPath $options) { $original = [IO.File]::ReadAllBytes($options) }
    $encoding = [Text.Encoding]::GetEncoding(28591)
    $existingText = if ($null -ne $original) { $encoding.GetString($original) } else { '' }
    $content = Format-ModernOptionsIni $existingText $settings

    $id = [Guid]::NewGuid().ToString('N')
    $log = Join-Path $reports "Lauf-$id.jsonl"
    $launch = Get-ModernLaunchEnvironment $settings
    $envKeys = @('BFME_CADENCE_PATH') + @($launch.Environment.Keys)
    $savedEnv = @{}
    foreach ($k in $envKeys) { $savedEnv[$k] = [Environment]::GetEnvironmentVariable($k, 'Process') }

    $recovery = Join-Path $root 'Options-vor-Spiel.ini'
    Assert-PlainPath $recovery
    if (Test-Path -LiteralPath $recovery) { throw 'Options-Sicherung aus dem letzten Start gefunden. Bitte vor dem Neustart „Optionen retten“ ausführen.' }
    if ($null -ne $original) { [IO.File]::WriteAllBytes($recovery, $original) }

    $form.Hide()
    try {
        [IO.File]::WriteAllBytes($options, $encoding.GetBytes($content))
        [Environment]::SetEnvironmentVariable('BFME_CADENCE_PATH', $(if ($settings.Diagnose) { $log } else { $null }), 'Process')
        foreach ($k in $launch.Environment.Keys) {
            [Environment]::SetEnvironmentVariable($k, $launch.Environment[$k], 'Process')
        }
        $arguments = if ($launch.UseWindowArg) { @{ ArgumentList='-win' } } else { @{} }
        $executable = Join-Path $game 'lotrbfme.exe'
        if ($settings.Diagnose) {
            $process = Start-Process -FilePath $executable -WorkingDirectory $game -PassThru @arguments
            $processStartUtc = $null
            try { $processStartUtc = $process.StartTime.ToUniversalTime().ToString('o') }
            catch [InvalidOperationException] { }
            $process.WaitForExit()
        } else {
            $process = Start-Process -FilePath $executable -WorkingDirectory $game -Wait -PassThru @arguments
        }
        if ($settings.Diagnose) {
            $rawSha256 = $null
            $analysis = $null
            $analysisError = $null
            $analysisStderr = $null
            $analyzer = Join-Path $PSScriptRoot 'cadence_analyze.py'
            $retainedLog = $null
            if (Test-Path -LiteralPath $log) {
                try {
                    $python = Find-ModernPython
                    $result = Invoke-ModernProcess $python.Executable ($python.Prefix + '"' + $analyzer + '" "' + $log + '"')
                    $analysisStderr = $result.Error
                    if ($result.ExitCode -ne 0) { throw 'Die Diagnoseauswertung ist fehlgeschlagen.' }
                    $analysis = $result.Output | ConvertFrom-Json
                } catch {
                    $analysisError = $_.Exception.Message
                }
                $retainedLog = "Diagnose-$id.jsonl"
                $rawSha256 = (Get-FileHash -LiteralPath $log -Algorithm SHA256).Hash
                Move-Item -LiteralPath $log -Destination (Join-Path $reports $retainedLog)
            } else { $analysisError = 'Keine Messdaten aus dem Spiel erhalten.' }
            Write-ModernJson (Join-Path $reports "Diagnose-$id.json") @{
                Exitcode=$process.ExitCode; Auswertung=$analysis; Fehler=$analysisError; StandardError=$analysisStderr;
                Rohdaten=$retainedLog; Version=$ModernVersion; DiagnoseEXE=$diagnosticIdentity;
                ProzessID=$process.Id; ProzessStartUtc=$processStartUtc; RohdatenSha256=$rawSha256;
                StartvideosUebersprungen=$settings.SkipIntro; Profil=$settings.Profile; Anzeigemodus=$settings.DisplayMode;
                PraezisionsPacer=$settings.PrecisionPacer; AnisotropeFilterung=$settings.AnisotropicLevel
            }
            Remove-OldModernReports $reports
        }
        if ($process.ExitCode) { throw "Spiel beendet mit Exitcode $($process.ExitCode)." }
    } finally {
        foreach ($k in $savedEnv.Keys) {
            [Environment]::SetEnvironmentVariable($k, $savedEnv[$k], 'Process')
        }
        $form.Show()
        Assert-PlainPath $options
        if ($null -ne $original) {
            [IO.File]::WriteAllBytes($options, $original)
            if ([IO.File]::Exists($recovery)) { [IO.File]::Delete($recovery) }
        } elseif ([IO.File]::Exists($options)) {
            [IO.File]::Delete($options)
        }
        Assert-PlainPath $log
        if ([IO.File]::Exists($log)) { [IO.File]::Delete($log) }
    }
    Refresh-Storage
} $true

$null = Add-Button $form 'Speichern' 202 468 168 { Save-Settings; $status.Text = 'Einstellungen gespeichert.' }
$null = Add-Button $form 'Originaleinstellungen' 382 468 172 {
    $preset = Get-ModernProfilePreset 'Original (Klassisch)'
    $script:applyingPreset = $true
    $profileBox.SelectedIndex = $profileBox.Items.IndexOf('Original (Klassisch)')
    $script:applyingPreset = $false
    Apply-SettingsToUi $preset
    $chkSkipIntro.Checked = $false
    Save-Settings
    $status.Text = 'Auf Originaleinstellungen (Klassisch) zurückgesetzt.'
}
$null = Add-Button $form 'Update installieren' 566 468 172 {
    Assert-GameStopped
    $dialog = New-Object Windows.Forms.FolderBrowserDialog
    try {
        $dialog.Description = 'Entpacktes und vertrauenswürdiges GitHub-Testpaket auswählen'
        if ($dialog.ShowDialog($form) -eq 'OK') { Update-ModernPayload $dialog.SelectedPath $root; Refresh-Storage }
    } finally { $dialog.Dispose() }
}

$null = Add-Button $form 'Dateien prüfen' 22 514 168 { Assert-ModernPayload $game (Read-ModernHashes $root); $status.Text = 'EXE und Optionsdatei (SHA-256) erfolgreich geprüft.' }
$null = Add-Button $form 'Spielordner' 202 514 168 { Assert-PlainPath $game; Invoke-Item -LiteralPath $game }
$null = Add-Button $form 'Diagnoseberichte' 382 514 172 { Assert-PlainPath $reports; Invoke-Item -LiteralPath $reports }
$null = Add-Button $form 'Optionen retten' 566 514 172 {
    Assert-GameStopped
    $recovery = Join-Path $root 'Options-vor-Spiel.ini'
    $profile = Join-Path $env:APPDATA 'Meine Die Schlacht um Mittelerde-Dateien'
    $options = Join-Path $profile 'Options.ini'
    Assert-PlainPath $recovery
    Assert-PlainPath $options
    if (![IO.File]::Exists($recovery)) { $status.Text = 'Keine ausstehende Options-Sicherung.'; return }
    if ([Windows.Forms.MessageBox]::Show('Gesicherte Options.ini wiederherstellen?', 'Wiederherstellung', 'YesNo') -eq 'Yes') {
        Copy-Item -LiteralPath $recovery -Destination $options -Force
        [IO.File]::Delete($recovery)
        $status.Text = 'Options.ini wiederhergestellt.'
    }
}

Refresh-Storage
$null = $form.ShowDialog()
} catch {
    [Windows.Forms.MessageBox]::Show($_.Exception.Message, "BFME Modern $ModernVersion") | Out-Null
} finally {
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
