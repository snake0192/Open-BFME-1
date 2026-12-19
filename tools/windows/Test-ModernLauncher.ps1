param([Parameter(Mandatory=$true)][string]$Package,[Parameter(Mandatory=$true)][string]$Control)
. (Join-Path $PSScriptRoot 'ModernLauncher.Core.ps1')
$root = Join-Path ([IO.Path]::GetTempPath()) ('bfme-launcher-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $root | Out-Null
try {
    $source = Join-Path $root 'source'
    Copy-Item -LiteralPath $Control -Destination $source -Recurse
    $managed = Join-Path $root 'managed'
    New-Item -ItemType Directory -Path $managed | Out-Null
    $original = (Get-FileHash -LiteralPath (Join-Path $source 'lotrbfme.exe')).Hash
    Install-ModernCopy $source $managed
    $markerText = [IO.File]::ReadAllText((Join-Path $managed 'Spiel/.bfme-modern-managed'))
    if ($markerText -ne '0.30-Gemini') { throw "Unexpected managed marker: $markerText" }
    $mismatch = $false
    try { Get-ModernDiagnosticIdentity $Package (Join-Path $managed 'Spiel') }
    catch { $mismatch = $_.Exception.Message -like '*Update installieren*' }
    if (!$mismatch) { throw 'Diagnostic launch accepted an older managed EXE' }
    Update-ModernPayload $Package $managed
    $identity = Get-ModernDiagnosticIdentity $Package (Join-Path $managed 'Spiel')
    if ($identity.ExeSha256 -ne $identity.ErwarteteExeSha256) { throw 'Diagnostic EXE identification failed' }
    Assert-ModernPayload (Join-Path $managed 'Spiel') (Read-ModernHashes $managed)
    if ((Get-FileHash -LiteralPath (Join-Path $managed 'Rueckfall/lotrbfme.exe')).Hash -ne $original) { throw 'Backup mismatch' }
    Update-ModernPayload $Package $managed
    if (@(Get-ChildItem -LiteralPath $managed -Directory -Filter 'Rueckfall*').Count -ne 1) { throw 'Backup count mismatch' }
    Remove-ModernBackup $managed
    if (Test-Path -LiteralPath (Join-Path $managed 'Rueckfall')) { throw 'Backup deletion failed' }
    if ((Get-FileHash -LiteralPath (Join-Path $source 'lotrbfme.exe')).Hash -ne $original) { throw 'Source changed' }
    if (!(Get-ModernSkipIntro ([pscustomobject]@{ Diagnose=$false }))) { throw 'Legacy intro default failed' }
    foreach ($choice in @($true,$false)) {
        $settingsFile = Join-Path $managed 'IntroSettings.json'
        Write-ModernJson $settingsFile @{ SkipIntro=$choice }
        $saved = Get-Content -LiteralPath $settingsFile -Raw | ConvertFrom-Json
        if ((Get-ModernSkipIntro $saved) -ne $choice) { throw 'Intro setting persistence failed' }
    }

    # Test 0.30-Gemini profiles, settings merge, launch environment, and Options.ini formatting.
    $defaults = Get-ModernDefaultSettings
    if ($defaults.Profile -ne 'Modern Hoch' -or $defaults.AnisotropicLevel -ne 16 -or $defaults.DisplayMode -ne 'Rahmenlos') {
        throw 'Default 0.30-Gemini settings mismatch'
    }
    $legacyMerged = Merge-ModernSettings ([pscustomobject]@{ Resolution='1600x900'; Window=$true; SkipIntro=$false })
    if ($legacyMerged.Resolution -ne '1600x900' -or $legacyMerged.DisplayMode -ne 'Fenster' -or $legacyMerged.SkipIntro -ne $false) {
        throw 'Legacy settings migration failed'
    }
    foreach ($pname in @('Original (Klassisch)', 'Modern Ausgewogen', 'Modern Hoch', 'Modern Ultra', 'Große Schlachten')) {
        $p = Get-ModernProfilePreset $pname
        if ($p.Profile -ne $pname) { throw "Preset mismatch for $pname" }
    }
    $highLaunch = Get-ModernLaunchEnvironment $defaults
    if (!$highLaunch.UseWindowArg -or $highLaunch.Environment['BFME_MODERN_BORDERLESS'] -ne '1' -or
        $highLaunch.Environment['BFME_MODERN_AF'] -ne '16' -or
        $highLaunch.Environment['BFME_MODERN_BLOOM_RES'] -ne '512' -or
        $highLaunch.Environment['BFME_MODERN_SHADOW_BUF'] -ne '1' -or
        $highLaunch.Environment['BFME_MODERN_ZOOM_SCALE'] -ne '150' -or
        $highLaunch.Environment['BFME_MODERN_CLIP_MULT'] -ne '150' -or
        $highLaunch.Environment['BFME_MODERN_FREECAM'] -ne '1' -or
        $highLaunch.Environment['BFME_MODERN_PACER'] -ne '1' -or
        $highLaunch.Environment['BFME_MODERN_VSYNC'] -ne 'on') {
        throw 'Modern Hoch launch environment verification failed'
    }
    $origPreset = Get-ModernProfilePreset 'Original (Klassisch)'
    $origSettings = Get-ModernDefaultSettings
    foreach ($k in $origPreset.Keys) { $origSettings[$k] = $origPreset[$k] }
    $origSettings.SkipIntro = $false
    $origLaunch = Get-ModernLaunchEnvironment $origSettings
    if ($origLaunch.UseWindowArg -or $null -ne $origLaunch.Environment['BFME_MODERN_AF'] -or
        $null -ne $origLaunch.Environment['BFME_MODERN_PACER'] -or
        $null -ne $origLaunch.Environment['BFME_MODERN_BORDERLESS'] -or
        $origLaunch.Environment['BFME_MODERN_FOV_PCT'] -ne '0') {
        throw 'Original (Klassisch) launch environment verification failed'
    }
    $existingIni = "AudioLOD = High`r`nCampaignDifficulty = 1`r`nResolution = 1024 768`r`nStaticGameLOD = Medium`r`n"
    $formattedIni = Format-ModernOptionsIni $existingIni $defaults
    if ($formattedIni -notmatch 'AudioLOD = High' -or $formattedIni -notmatch 'CampaignDifficulty = 1' -or
        $formattedIni -notmatch 'Resolution = 1920 1080' -or $formattedIni -notmatch 'StaticGameLOD = Custom' -or
        $formattedIni -notmatch '3DShadows = yes' -or $formattedIni -notmatch 'SmoothWaterBorder = yes' -or
        $formattedIni -notmatch 'TextureReduction = 0' -or $formattedIni -notmatch 'MaxParticleCount = 2000') {
        throw "Options.ini formatting failed: $formattedIni"
    }

    $config = Join-Path $managed 'settings.json'
    Write-ModernJson $config @{ Resolution='1920x1080' }
    Write-ModernJson $config @{ Resolution='1280x720' }
    if ((Get-Content -LiteralPath $config -Raw | ConvertFrom-Json).Resolution -ne '1280x720') { throw 'Settings replacement failed' }
    $badPackage = Join-Path $root 'bad'
    Copy-Item -LiteralPath $Package -Destination $badPackage -Recurse
    Add-Content -LiteralPath (Join-Path $badPackage 'apt/options.big') -Value 'bad'
    $rejected = $false
    try { Update-ModernPayload $badPackage $managed } catch { $rejected = $true }
    if (!$rejected) { throw 'Tampered update accepted' }
    Assert-ModernPayload (Join-Path $managed 'Spiel') (Read-ModernHashes $managed)
    for ($i=0; $i -lt 7; $i++) {
        $name = 'Diagnose-'+[Guid]::NewGuid().ToString('N')
        Write-ModernJson (Join-Path $managed ($name+'.json')) @{ Number=$i }
        Set-Content -LiteralPath (Join-Path $managed ($name+'.jsonl')) -Value '{"ev":"open","schema":1,"qfreq":3000000}'
    }
    Remove-OldModernReports $managed
    if (@(Get-ModernReports $managed).Count -ne 5) { throw 'Report retention failed' }
    if (@(Get-ChildItem -LiteralPath $managed -File -Filter 'Diagnose-*.jsonl').Count -ne 5) { throw 'Raw log retention failed' }
    foreach ($report in Get-ModernReports $managed) {
        if (!(Test-Path -LiteralPath ([IO.Path]::ChangeExtension($report.FullName,'.jsonl')))) { throw 'Report lost its raw log' }
    }
    & {
        $junction = Join-Path $managed 'Rueckfall'
        $linkType = if ($env:OS -eq 'Windows_NT') { 'Junction' } else { 'SymbolicLink' }
        New-Item -ItemType $linkType -Path $junction -Target $source | Out-Null
        $rejected = $false
        try { Remove-ModernBackup $managed } catch { $rejected = $true }
        if (!$rejected -or !(Test-Path -LiteralPath (Join-Path $source 'lotrbfme.exe'))) { throw 'Junction was followed' }
        [IO.Directory]::Delete($junction)
    }
    Write-Output 'Launcher 0.30-Gemini fixture passed'
} finally {
    Remove-Item -LiteralPath $root -Recurse -Force
}

# Test discovery independently of Python installations on the runner.
& {
    $script:mockPython = @{ 'py.exe'='fake-py'; 'python.exe'='fake-python' }
    $script:mockMajor = @{ 'fake-py'='3'; 'fake-python'='3' }
    function Get-Command($Name, $CommandType, $ErrorAction) {
        if ($script:mockPython.ContainsKey($Name)) { [pscustomobject]@{ Source=$script:mockPython[$Name] } }
    }
    function Invoke-ModernProcess($Executable,$Arguments) {
        [pscustomobject]@{ ExitCode=0; Output=$script:mockMajor[$Executable]; Error='' }
    }
    $selected=Find-ModernPython
    if ($selected.Executable -ne 'fake-py' -or $selected.Prefix -ne '-3 ') { throw 'Incorrect py.exe selection' }
    $script:mockMajor['fake-py']='2'
    $selected=Find-ModernPython
    if ($selected.Executable -ne 'fake-python' -or $selected.Prefix -ne '') { throw 'Incorrect fallback' }
    $script:mockPython.Remove('py.exe')
    if ((Find-ModernPython).Executable -ne 'fake-python') { throw 'Missing launcher fallback' }
}
$hostExe = (Get-Process -Id $PID).Path
$captured = Invoke-ModernProcess $hostExe '-NoProfile -Command "[Console]::WriteLine(42); [Console]::Error.WriteLine(99); exit 7"'
if ($captured.ExitCode -ne 7 -or $captured.Output.Trim() -ne '42' -or $captured.Error.Trim() -ne '99') {
    throw 'Child process output, error or status was lost'
}
