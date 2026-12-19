param([switch]$SelfTest)
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
. (Join-Path $PSScriptRoot 'ModernLauncher.Core.ps1')

$root = Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\Launcher-Codex-Integration'
$game = Join-Path $root 'Spiel'
$reports = Join-Path $root 'Diagnosen'
$settingsPath = Join-Path $root 'Einstellungen.json'
$mutex = [Threading.Mutex]::new($false,'Local\Open-BFME-Modern-Launcher-010')
try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
if (!$locked) { [Windows.Forms.MessageBox]::Show('Der Launcher läuft bereits.') | Out-Null; return }

try {
Assert-PlainPath $root
Assert-PlainPath $reports
New-Item -ItemType Directory -Path $reports -Force | Out-Null
$settings = @{
    Source=''; Resolution='1024x768'; Window=$false; Quality='High'; Diagnose=$false; SkipIntro=$true
    Advanced=$false; DisplayMode='Vollbild'; VSync='Standard'; AnisotropicLevel=0
    TextureQuality=100; ParticleCapPct=66; ScrollFactor=50
    Shadows3D=$true; Shadows2D=$true; TerrainLighting=$true; SoftWater=$true; HeatEffects=$true; DynamicLOD=$true
}
Assert-PlainPath $settingsPath
if (Test-Path -LiteralPath $settingsPath) {
    $saved = Get-Content -LiteralPath $settingsPath -Raw | ConvertFrom-Json
    foreach ($key in @($settings.Keys | Where-Object { $_ -ne "SkipIntro" })) {
        if ($saved.PSObject.Properties[$key]) { $settings[$key] = $saved.$key }
    }
    $settings.SkipIntro = Get-ModernSkipIntro $saved
}
if (!$settings.Source) {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\0.9-Graphics-C-ecd49029'),
        (Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\0.9-dev-Test'),
        (Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\0.9-Graphics-A'),
        (Join-Path ${env:ProgramFiles(x86)} 'EA GAMES\Die Schlacht um Mittelerde')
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

$form = New-Object Windows.Forms.Form
$form.Text = 'BFME Modern – Codex-Integration'
$form.ClientSize = [Drawing.Size]::new(700,690)
$form.AutoScaleMode = 'Dpi'
$form.StartPosition = 'CenterScreen'
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.BackColor = [Drawing.ColorTranslator]::FromHtml('#181B20')
$form.ForeColor = [Drawing.ColorTranslator]::FromHtml('#EAE7E0')
$form.Font = [Drawing.Font]::new('Segoe UI',10)
$gold = [Drawing.ColorTranslator]::FromHtml('#C5A675')
$panel = [Drawing.ColorTranslator]::FromHtml('#262A31')

function Add-Control($control, $x, $y, $width, $height) {
    $control.SetBounds($x,$y,$width,$height)
    $form.Controls.Add($control)
    $control
}
function Add-Label($caption,$x,$y,$width) {
    $control = New-Object Windows.Forms.Label
    $control.Text = $caption
    Add-Control $control $x $y $width 28
}
function Add-Choice($values,$selected,$x,$y,$width) {
    $control = New-Object Windows.Forms.ComboBox
    $control.DropDownStyle = 'DropDownList'
    $control.BackColor = $panel
    $control.ForeColor = $form.ForeColor
    $control.Items.AddRange($values)
    $control.SelectedIndex = [Math]::Max(0,$control.Items.IndexOf($selected))
    Add-Control $control $x $y $width 30
}
function Add-Button($caption,$x,$y,$width,$action) {
    $control = New-Object Windows.Forms.Button
    $control.Text = $caption
    $control.FlatStyle = 'Flat'
    $control.BackColor = $panel
    $control.FlatAppearance.BorderColor = $gold
    $control.Tag = $action
    $control.Add_Click({
        param($sender,$eventArgs)
        try { & $sender.Tag } catch {
            [Windows.Forms.MessageBox]::Show($_.Exception.Message,'BFME Modern') | Out-Null
        }
    })
    Add-Control $control $x $y $width 36
}
$title = Add-Label 'BFME Modern' 24 20 430
$title.Font = [Drawing.Font]::new('Segoe UI',20)
$title.Height = 45
$title.ForeColor = $gold
$null = Add-Label 'Basis 0.24' 590 31 99
$null = Add-Label 'Ausgangsinstallation oder vorhandene Testfassung' 24 80 620
$sourceBox = New-Object Windows.Forms.TextBox
$sourceBox.Text = $settings.Source
$sourceBox.BackColor = $panel
$sourceBox.ForeColor = $form.ForeColor
$null = Add-Control $sourceBox 24 110 496 30
$null = Add-Button 'Durchsuchen' 534 106 142 {
    $dialog = New-Object Windows.Forms.FolderBrowserDialog
    try { if ($dialog.ShowDialog($form) -eq 'OK') { $sourceBox.Text = $dialog.SelectedPath } }
    finally { $dialog.Dispose() }
}
$null = Add-Label 'Auflösung' 24 157 150
$resolution = Add-Choice @('1024x768','1280x720','1600x900','1920x1080','2560x1080','2560x1440','3440x1440','3840x1600','3840x2160') $settings.Resolution 24 185 150
$null = Add-Label 'Anzeigemodus' 194 157 150
$mode = Add-Choice @('Vollbild','Fenster','Rahmenlos') $settings.DisplayMode 194 185 145
$null = Add-Label 'Grafikqualität' 359 157 145
$quality = Add-Choice @('Low','Medium','High','UltraHigh','Custom') $settings.Quality 359 185 145
$null = Add-Label 'Bildrate' 524 157 152
$fps = Add-Choice @('Original') 'Original' 524 185 152
$fps.Enabled = $false
$diagnose = New-Object Windows.Forms.CheckBox
$diagnose.Text = 'Diagnose beim Spielstart aufzeichnen'
$diagnose.Checked = $settings.Diagnose
$null = Add-Control $diagnose 24 227 355 30
$skipIntro = New-Object Windows.Forms.CheckBox
$skipIntro.Text = 'Startvideos überspringen'
$skipIntro.Checked = $settings.SkipIntro
$null = Add-Control $skipIntro 388 227 288 30
function Add-Flag($caption,$checked,$x,$y,$width) {
    $flag = New-Object Windows.Forms.CheckBox
    $flag.Text = $caption
    $flag.Checked = $checked
    Add-Control $flag $x $y $width 27
}
$advanced = Add-Flag 'Erweiterungen beim Start verwenden' $settings.Advanced 24 390 360
$null = Add-Label 'AF' 24 427 105
$null = Add-Label 'VSync' 140 427 110
$null = Add-Label 'Textur (Custom)' 256 427 132
$null = Add-Label 'Partikel (Custom)' 394 427 135
$null = Add-Label 'Scrolltempo' 540 427 140
$afChoice = Add-Choice @('0','4','8','16') ([string]$settings.AnisotropicLevel) 24 453 102
$vsyncChoice = Add-Choice @('Standard','An','Aus') $settings.VSync 140 453 102
$textureChoice = Add-Choice @('100','50','0') ([string]$settings.TextureQuality) 256 453 120
$particleChoice = Add-Choice @('31','50','66','100') ([string]$settings.ParticleCapPct) 394 453 122
$scrollChoice = Add-Choice @('25','50','75') ([string]$settings.ScrollFactor) 540 453 136
$flags = @{
    Shadows3D=(Add-Flag '3D-Schatten' $settings.Shadows3D 24 495 195)
    Shadows2D=(Add-Flag '2D-Schatten' $settings.Shadows2D 250 495 195)
    TerrainLighting=(Add-Flag 'Terrain-Beleuchtung' $settings.TerrainLighting 475 495 205)
    SoftWater=(Add-Flag 'Glatte Wasserkanten' $settings.SoftWater 24 528 215)
    HeatEffects=(Add-Flag 'Hitzeeffekte' $settings.HeatEffects 250 528 195)
    DynamicLOD=(Add-Flag 'Dynamisches LOD' $settings.DynamicLOD 475 528 205)
}
$null = Add-Label 'Ohne Erweiterungen startet die qualifizierte 0.24-Basis.' 24 567 655
$status = Add-Label '' 24 627 652
$status.Height = 60

function Save-Settings {
    $settings.Source = $sourceBox.Text.Trim()
    $settings.Resolution = $resolution.SelectedItem
    $settings.DisplayMode = $mode.SelectedItem
    $settings.Window = $settings.DisplayMode -eq 'Fenster'
    $settings.Advanced = $advanced.Checked
    $settings.AnisotropicLevel = [int]$afChoice.SelectedItem
    $settings.VSync = $vsyncChoice.SelectedItem
    $settings.TextureQuality = [int]$textureChoice.SelectedItem
    $settings.ParticleCapPct = [int]$particleChoice.SelectedItem
    $settings.ScrollFactor = [int]$scrollChoice.SelectedItem
    foreach ($key in $flags.Keys) { $settings[$key] = $flags[$key].Checked }
    $settings.Quality = $quality.SelectedItem
    $settings.Diagnose = $diagnose.Checked
    $settings.SkipIntro = $skipIntro.Checked
    Write-ModernJson $settingsPath $settings
}

function Assert-GameStopped {
    if (Get-Process -Name 'lotrbfme','game' -ErrorAction SilentlyContinue) { throw 'Bitte zuerst das laufende Spiel schließen.' }
}

function Refresh-Storage {
    $bytes = 0
    if (Test-Path -LiteralPath $game) {
        foreach ($item in Get-PlainTree $game) { if (!$item.PSIsContainer) { $bytes += $item.Length } }
    }
    $backupBytes = 0
    $backup = Join-Path $root 'Rueckfall'
    if (Test-Path -LiteralPath $backup) {
        foreach ($item in Get-PlainTree $backup) { if (!$item.PSIsContainer) { $backupBytes += $item.Length } }
    }
    $status.Text = 'Verwaltet {0:N1} MB · freigebbar durch Löschen der Rückfallsicherung {1:N1} MB' -f (($bytes+$backupBytes)/1MB),($backupBytes/1MB)
}

$null = Add-Button 'Spielen' 24 278 150 {
    Assert-GameStopped
    Save-Settings
    $variant = Get-IntegrationVariant $settings
    $payload = Join-Path $PSScriptRoot $variant
    $wanted = Get-ModernPayload $payload
    if (!(Test-Path -LiteralPath $game)) { Install-ModernCopy $settings.Source $root $payload }
    $metadata = Join-Path $root 'Spielstand.json'
    if (!(Test-Path -LiteralPath $metadata) -or (Read-ModernHashes $root)['lotrbfme.exe'] -ne $wanted['lotrbfme.exe'] -or
        (Read-ModernHashes $root)['apt/options.big'] -ne $wanted['apt/options.big']) {
        Update-ModernPayload $payload $root
    }
    Assert-ManagedGame $game
    $diagnosticIdentity = Get-ModernDiagnosticIdentity $payload $game
    $profile = Join-Path $env:APPDATA 'Meine Die Schlacht um Mittelerde-Dateien'
    $options = Join-Path $profile 'Options.ini'
    Assert-PlainPath $options
    New-Item -ItemType Directory -Path $profile -Force | Out-Null
    $original = $null
    if (Test-Path -LiteralPath $options) { $original = [IO.File]::ReadAllBytes($options) }
    $encoding = [Text.Encoding]::GetEncoding(28591)
    $content = if ($null -ne $original) { $encoding.GetString($original) } else { '' }
    $launchSettings = $settings.Clone()
    if (!$launchSettings.Advanced -and $launchSettings.Quality -eq 'Custom') { $launchSettings.Quality = 'High' }
    $content = Format-ModernOptionsIni $content $launchSettings
    $nativeEnvironment = Get-IntegrationEnvironment $launchSettings
    $previousNativeEnvironment = @{}
    foreach ($key in $nativeEnvironment.Keys) {
        $previousNativeEnvironment[$key] = [Environment]::GetEnvironmentVariable($key, 'Process')
    }
    $id = [Guid]::NewGuid().ToString('N')
    $log = Join-Path $reports "Lauf-$id.jsonl"
    $previous = $env:BFME_CADENCE_PATH
    $previousSkip = $env:BFME_MODERN_SKIP_INTRO
    $recovery = Join-Path $root 'Options-vor-Spiel.ini'
    Assert-PlainPath $recovery
    if (Test-Path -LiteralPath $recovery) { throw 'Options-Sicherung aus dem letzten Start gefunden. Bitte vor dem Neustart wiederherstellen.' }
    if ($null -ne $original) { [IO.File]::WriteAllBytes($recovery,$original) }
    $processStartUtc = $null
    $form.Hide()
    try {
        [IO.File]::WriteAllBytes($options,$encoding.GetBytes($content))
        $env:BFME_CADENCE_PATH = if ($settings.Diagnose) { $log } else { $null }
        $env:BFME_MODERN_SKIP_INTRO = if ($settings.SkipIntro) { '1' } else { $null }
        foreach ($key in $nativeEnvironment.Keys) {
            [Environment]::SetEnvironmentVariable($key, $nativeEnvironment[$key], 'Process')
        }
        $arguments = if ($settings.Window -or ($settings.Advanced -and $settings.DisplayMode -eq 'Rahmenlos')) { @{ ArgumentList='-win' } } else { @{} }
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
        if ($settings.Diagnose -or $process.ExitCode) {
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
            Write-ModernJson (Join-Path $reports "Diagnose-$id.json") @{ Exitcode=$process.ExitCode; Auswertung=$analysis; Fehler=$analysisError; StandardError=$analysisStderr; Rohdaten=$retainedLog; Version=$ModernVersion; Variante=$variant; Einstellungen=$launchSettings; DiagnoseEXE=$diagnosticIdentity; ProzessID=$process.Id; ProzessStartUtc=$processStartUtc; RohdatenSha256=$rawSha256; StartvideosUebersprungen=$settings.SkipIntro }
            Remove-OldModernReports $reports
        }
        if ($process.ExitCode) { throw "Spiel beendet mit Exitcode $($process.ExitCode)." }
    } finally {
        foreach ($key in $previousNativeEnvironment.Keys) {
            [Environment]::SetEnvironmentVariable($key, $previousNativeEnvironment[$key], 'Process')
        }
        $env:BFME_CADENCE_PATH = $previous
        $env:BFME_MODERN_SKIP_INTRO = $previousSkip
        $form.Show()
        Assert-PlainPath $options
        if ($null -ne $original) {
            [IO.File]::WriteAllBytes($options,$original)
            [IO.File]::Delete($recovery)
        } elseif ([IO.File]::Exists($options)) { [IO.File]::Delete($options) }
        Assert-PlainPath $log
        if ([IO.File]::Exists($log)) { [IO.File]::Delete($log) }
    }
    Refresh-Storage
}
$null = Add-Button 'Speichern' 188 278 150 { Save-Settings; $status.Text='Einstellungen gespeichert.' }
$null = Add-Button 'Update installieren' 352 278 155 {
    Assert-GameStopped
    $dialog = New-Object Windows.Forms.FolderBrowserDialog
    try {
        $dialog.Description = 'Entpacktes und vertrauenswürdiges GitHub-Testpaket auswählen'
        if ($dialog.ShowDialog($form) -eq 'OK') { Save-Settings; Update-ModernPayload (Join-Path $dialog.SelectedPath (Get-IntegrationVariant $settings)) $root; Refresh-Storage }
    } finally { $dialog.Dispose() }
}
$null = Add-Button 'Dateien prüfen' 521 278 155 { Assert-ModernPayload $game (Read-ModernHashes $root); $status.Text='EXE und Optionsdatei geprüft.' }
$null = Add-Button 'Spielordner' 24 330 150 { Assert-PlainPath $game; Invoke-Item -LiteralPath $game }
$null = Add-Button 'Diagnoseberichte' 188 330 150 { Assert-PlainPath $reports; Invoke-Item -LiteralPath $reports }
$null = Add-Button 'Bereinigen' 352 330 155 {
    if ([Windows.Forms.MessageBox]::Show('Rückfallsicherung und ältere Diagnoseberichte entfernen? Die letzten fünf Berichte bleiben erhalten.','Bereinigung','YesNo') -eq 'Yes') {
        Assert-GameStopped
        Assert-ManagedGame $game
        Assert-ModernPayload $game (Read-ModernHashes $root)
        Remove-ModernBackup $root
        Remove-OldModernReports $reports
        Refresh-Storage
    }
}
$null = Add-Button 'Optionen retten' 521 330 155 {
    Assert-GameStopped
    $recovery = Join-Path $root 'Options-vor-Spiel.ini'
    $profile = Join-Path $env:APPDATA 'Meine Die Schlacht um Mittelerde-Dateien'
    $options = Join-Path $profile 'Options.ini'
    Assert-PlainPath $recovery
    Assert-PlainPath $options
    if (![IO.File]::Exists($recovery)) { $status.Text='Keine ausstehende Options-Sicherung.'; return }
    if ([Windows.Forms.MessageBox]::Show('Gesicherte Options.ini wiederherstellen?','Wiederherstellung','YesNo') -eq 'Yes') {
        Copy-Item -LiteralPath $recovery -Destination $options -Force
        [IO.File]::Delete($recovery)
        $status.Text='Optionen wiederhergestellt.'
    }
}
$null = Add-Button 'Spielstände öffnen' 24 590 180 {
    $profile = Join-Path $env:APPDATA 'Meine Die Schlacht um Mittelerde-Dateien'
    Assert-PlainPath $profile
    Invoke-Item -LiteralPath $profile
}
$null = Add-Button 'Rückfall' 220 590 150 {
    Assert-GameStopped
    if ([Windows.Forms.MessageBox]::Show('Gesicherte Dateien wiederherstellen?','Rückfall','YesNo') -eq 'Yes') {
        Restore-ModernRollback $root
        Refresh-Storage
    }
}
Refresh-Storage
if ($SelfTest) {
    $advanced.Checked = $true
    $afChoice.SelectedItem = '8'
    $mode.SelectedItem = 'Rahmenlos'
    Save-Settings
    if ((Get-IntegrationVariant $settings) -ne 'Kombiniert') { throw 'Launcher controls did not select the combined payload' }
    $advanced.Checked = $false
    Save-Settings
    if ((Get-IntegrationVariant $settings) -ne 'Standard') { throw 'Launcher controls did not return to Standard' }
    Write-Output 'Codex integration WinForms passed.'
} else { $null = $form.ShowDialog() }
} catch {
    if ($SelfTest) { throw }
    [Windows.Forms.MessageBox]::Show($_.Exception.Message,'BFME Modern') | Out-Null
} finally {
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
