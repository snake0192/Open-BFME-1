Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
. (Join-Path $PSScriptRoot 'ModernLauncher.Core.ps1')

$root = Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\Launcher-0.30-Codex'
$game = Join-Path $root 'Spiel'
$reports = Join-Path $root 'Diagnosen'
$settingsPath = Join-Path $root 'Einstellungen.json'
$mutex = [Threading.Mutex]::new($false,'Local\Open-BFME-Modern-Launcher-030-Codex')
try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
if (!$locked) { [Windows.Forms.MessageBox]::Show('Der Launcher läuft bereits.') | Out-Null; return }

try {
Assert-PlainPath $root
Assert-PlainPath $reports
New-Item -ItemType Directory -Path $reports -Force | Out-Null
$settings = @{ Source=''; Resolution='1024x768'; Window=$false; Quality='Custom'; Scroll=50; AnisotropicTextureFiltering=$true;
              '3DShadows'=$true; TerrainLighting=$true; SmoothWaterBorder=$true; Diagnose=$false; SkipIntro=$true }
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
$form.Text = 'BFME Modern 0.30-Codex'
$form.ClientSize = [Drawing.Size]::new(700,580)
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
$null = Add-Label '0.30-Codex' 555 31 125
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
$resolution = Add-Choice @('1024x768','1280x720','1600x900','1920x1080','2560x1440','2560x1080','3440x1440','3840x2160') $settings.Resolution 24 185 150
$null = Add-Label 'Anzeigemodus' 194 157 150
$modeValue = if ($settings.Window) { 'Fenster' } else { 'Vollbild' }
$mode = Add-Choice @('Vollbild','Fenster') $modeValue 194 185 145
$null = Add-Label 'Grafikqualität' 359 157 145
$quality = Add-Choice @('Low','Medium','High','UltraHigh','Custom') $settings.Quality 359 185 145
$null = Add-Label 'Scrolltempo' 524 157 152
$scroll = Add-Choice @('Ruhig','Normal','Schnell') (@{25='Ruhig';50='Normal';75='Schnell'}[[int]$settings.Scroll]) 524 185 152
$graphics = [ordered]@{
    AnisotropicTextureFiltering='Texturfilter'
    '3DShadows'='3D-Schatten'
    TerrainLighting='Terrainlicht'
    SmoothWaterBorder='Weiche Ufer'
}
$checks = @{}
$x = 24
foreach ($key in $graphics.Keys) {
    $check = New-Object Windows.Forms.CheckBox
    $check.Text = $graphics[$key]
    $check.Checked = $settings[$key]
    $null = Add-Control $check $x 247 156 28
    $checks[$key] = $check
    $x += 164
}
$null = Add-Label 'Custom aktiviert die vier Grafikoptionen und volle Texturauflösung.' 24 220 650
$quality.Add_SelectedIndexChanged({
    foreach ($check in $checks.Values) { $check.Enabled = $quality.SelectedItem -eq 'Custom' }
})
foreach ($check in $checks.Values) { $check.Enabled = $quality.SelectedItem -eq 'Custom' }
$diagnose = New-Object Windows.Forms.CheckBox
$diagnose.Text = 'Diagnose beim Spielstart aufzeichnen'
$diagnose.Checked = $settings.Diagnose
$null = Add-Control $diagnose 24 282 355 30
$skipIntro = New-Object Windows.Forms.CheckBox
$skipIntro.Text = 'Startvideos überspringen'
$skipIntro.Checked = $settings.SkipIntro
$null = Add-Control $skipIntro 388 282 288 30
$status = Add-Label '' 24 487 652
$status.Height = 60

function Save-Settings {
    $settings.Source = $sourceBox.Text.Trim()
    $settings.Resolution = $resolution.SelectedItem
    $settings.Window = $mode.SelectedItem -eq 'Fenster'
    $settings.Quality = $quality.SelectedItem
    $settings.Scroll = @{ Ruhig=25; Normal=50; Schnell=75 }[$scroll.SelectedItem]
    foreach ($key in $checks.Keys) { $settings[$key]=$checks[$key].Checked }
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
        $bytes = (Get-PlainTree $game | Where-Object { !$_.PSIsContainer } | Measure-Object Length -Sum).Sum
    }
    $backupBytes = 0
    $backup = Join-Path $root 'Rueckfall'
    if (Test-Path -LiteralPath $backup) {
        $backupBytes = (Get-PlainTree $backup | Where-Object { !$_.PSIsContainer } | Measure-Object Length -Sum).Sum
    }
    $status.Text = 'Verwaltet {0:N1} MB · freigebbar durch Löschen der Rückfallsicherung {1:N1} MB' -f (($bytes+$backupBytes)/1MB),($backupBytes/1MB)
}

$null = Add-Button 'Spielen' 24 332 150 {
    Assert-GameStopped
    Save-Settings
    if (!(Test-Path -LiteralPath $game)) { Install-ModernCopy $settings.Source $root $PSScriptRoot }
    if (!(Test-Path -LiteralPath (Join-Path $root 'Spielstand.json'))) { Update-ModernPayload $PSScriptRoot $root }
    Assert-ManagedGame $game
    Assert-ModernPayload $game (Read-ModernHashes $root)
    if ($settings.SkipIntro -and !$settings.Diagnose) { $null = Get-ModernDiagnosticIdentity $PSScriptRoot $game }
    $diagnosticIdentity = if ($settings.Diagnose) { Get-ModernDiagnosticIdentity $PSScriptRoot $game }
    $profile = Join-Path $env:APPDATA 'BFME-Codex'
    if ($profile.Length -gt 220) { throw 'Der AppData-Pfad ist zu lang.' }
    Assert-PlainPath $profile
    New-Item -ItemType Directory -Path $profile -Force | Out-Null
    $options = Join-Path $profile 'Options.ini'
    Set-CodexOptions $options $settings
    $id = [Guid]::NewGuid().ToString('N')
    $log = Join-Path $reports "Lauf-$id.jsonl"
    $previous = $env:BFME_CADENCE_PATH
    $previousSkip = $env:BFME_MODERN_SKIP_INTRO
    $form.Hide()
    try {
        $env:BFME_CADENCE_PATH = if ($settings.Diagnose) { $log } else { $null }
        $env:BFME_MODERN_SKIP_INTRO = if ($settings.SkipIntro) { '1' } else { $null }
        $arguments = if ($settings.Window) { @{ ArgumentList='-win' } } else { @{} }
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
            Write-ModernJson (Join-Path $reports "Diagnose-$id.json") @{ Exitcode=$process.ExitCode; Auswertung=$analysis; Fehler=$analysisError; StandardError=$analysisStderr; Rohdaten=$retainedLog; Version='0.30-Codex'; DiagnoseEXE=$diagnosticIdentity; ProzessID=$process.Id; ProzessStartUtc=$processStartUtc; RohdatenSha256=$rawSha256; StartvideosUebersprungen=$settings.SkipIntro }
            Remove-OldModernReports $reports
        }
        if ($process.ExitCode) { throw "Spiel beendet mit Exitcode $($process.ExitCode)." }
    } finally {
        $env:BFME_CADENCE_PATH = $previous
        $env:BFME_MODERN_SKIP_INTRO = $previousSkip
        $form.Show()
        Assert-PlainPath $log
        if ([IO.File]::Exists($log)) { [IO.File]::Delete($log) }
    }
    Refresh-Storage
}
$null = Add-Button 'Speichern' 188 332 150 { Save-Settings; $status.Text='Einstellungen gespeichert.' }
$null = Add-Button 'Update installieren' 352 332 155 {
    Assert-GameStopped
    $dialog = New-Object Windows.Forms.FolderBrowserDialog
    try {
        $dialog.Description = 'Entpacktes und vertrauenswürdiges GitHub-Testpaket auswählen'
        if ($dialog.ShowDialog($form) -eq 'OK') { Update-ModernPayload $dialog.SelectedPath $root; Refresh-Storage }
    } finally { $dialog.Dispose() }
}
$null = Add-Button 'Dateien prüfen' 521 332 155 { Assert-ModernPayload $game (Read-ModernHashes $root); $status.Text='EXE und Optionsdatei geprüft.' }
$null = Add-Button 'Spielordner' 24 385 150 { Assert-PlainPath $game; Invoke-Item -LiteralPath $game }
$null = Add-Button 'Diagnoseberichte' 188 385 150 { Assert-PlainPath $reports; Invoke-Item -LiteralPath $reports }
$null = Add-Button 'Bereinigen' 352 385 155 {
    if ([Windows.Forms.MessageBox]::Show('Rückfallsicherung und ältere Diagnoseberichte entfernen? Die letzten fünf Berichte bleiben erhalten.','Bereinigung','YesNo') -eq 'Yes') {
        Assert-GameStopped
        Assert-ManagedGame $game
        Assert-ModernPayload $game (Read-ModernHashes $root)
        Remove-ModernBackup $root
        Remove-OldModernReports $reports
        Refresh-Storage
    }
}
$null = Add-Button 'Profil importieren' 521 385 155 {
    Assert-GameStopped
    $dialog = New-Object Windows.Forms.FolderBrowserDialog
    $dialog.Description = 'Vorhandenes BFME-Profil mit Options.ini und Save auswählen'
    try {
        if ($dialog.ShowDialog($form) -ne 'OK') { return }
        Import-CodexProfile $dialog.SelectedPath (Join-Path $env:APPDATA 'BFME-Codex')
        $status.Text='Fehlende Einstellungen und Spielstände wurden kopiert.'
    } finally { $dialog.Dispose() }
}

Refresh-Storage
$null = $form.ShowDialog()
} catch {
    [Windows.Forms.MessageBox]::Show($_.Exception.Message,'BFME Modern') | Out-Null
} finally {
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
