param(
    [Parameter(Mandatory = $true)][string]$Package,
    [Parameter(Mandatory = $true)][string]$Control,
    [string]$MigrationControl
)
. (Join-Path $PSScriptRoot 'ModernLauncher.Core.ps1')

$root = Join-Path ([IO.Path]::GetTempPath()) ('bfme-launcher-031-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $root | Out-Null
try {
    # 0. Verify empty/missing directory size check never throws under PS 5.1 StrictMode
    $emptyDir = Join-Path $root 'empty-first-run'
    New-Item -ItemType Directory -Path (Join-Path $emptyDir 'Diagnosen') -Force | Out-Null
    if ((Get-ModernTreeSizeBytes $emptyDir) -ne 0L) { throw 'Empty tree size != 0' }
    if ((Get-ModernTreeSizeBytes (Join-Path $emptyDir 'missing')) -ne 0L) { throw 'Missing tree size != 0' }

    # 1. Verify delta package structure (no raw retail EXE/APT shipped)
    if (Test-Path -LiteralPath (Join-Path $Package 'lotrbfme.exe')) {
        throw 'Delta package must not ship raw lotrbfme.exe'
    }
    if (Test-Path -LiteralPath (Join-Path $Package 'apt/options.big')) {
        throw 'Delta package must not ship raw apt/options.big'
    }
    $entries = Get-UnifiedPayload $Package
    if ($entries.Count -ne 2) { throw 'Expected 2 delta payload entries' }

    # 2. Prepare clean 1.03 retail source fixture
    $source = Join-Path $root 'source'
    Copy-Item -LiteralPath $Control -Destination $source -Recurse
    $managed = Join-Path $root 'managed'
    New-Item -ItemType Directory -Path $managed | Out-Null
    $originalExeHash = (Get-FileHash -LiteralPath (Join-Path $source 'lotrbfme.exe') -Algorithm SHA256).Hash
    $originalAptHash = (Get-FileHash -LiteralPath (Join-Path $source 'apt/options.big') -Algorithm SHA256).Hash

    if ($MigrationControl) {
        $legacy = Join-Path $root '0.9-Graphics-C-ecd49029'
        $migratedRoot = Join-Path $root 'managed-migration'
        Copy-Item -LiteralPath $MigrationControl -Destination $legacy -Recurse
        [IO.File]::WriteAllText((Join-Path $legacy 'game.dat'), 'data sentinel')
        $legacyHashes = @{}
        foreach ($file in $ModernFiles) {
            $legacyHashes[$file] = (Get-FileHash -LiteralPath (Join-Path $legacy $file)).Hash
        }
        Install-ModernCopy $legacy $migratedRoot $Package
        Update-ModernPayload $Package $migratedRoot
        Assert-ModernPayload (Join-Path $migratedRoot 'Spiel') (Get-ModernPayload $Package)
        Assert-ModernPayload $legacy $legacyHashes
        Assert-ModernPayload (Join-Path $migratedRoot 'Basis') $legacyHashes
        if ([IO.File]::ReadAllText((Join-Path $migratedRoot 'Spiel/game.dat')) -ne 'data sentinel') {
            throw 'Legacy game.dat was not preserved'
        }
        Restore-ModernRollback $migratedRoot
        Assert-ModernPayload (Join-Path $migratedRoot 'Spiel') $legacyHashes

        Remove-Item -LiteralPath (Join-Path $legacy 'apt/options.big')
        $missingAptRejected = $false
        try { Install-ModernCopy $legacy (Join-Path $root 'missing-apt') $Package }
        catch { $missingAptRejected = $_.Exception.Message -like '*apt/options.big*Datei fehlt*SHA256*' }
        if (!$missingAptRejected) { throw 'Missing migration APT did not receive actionable diagnostics' }
        $donor = Join-Path $MigrationControl 'apt/options.big'
        $splitRoot = Join-Path $root 'split-migration'
        Install-ModernCopy $legacy $splitRoot $Package $donor
        Update-ModernPayload $Package $splitRoot
        Assert-ModernPayload (Join-Path $splitRoot 'Spiel') (Get-ModernPayload $Package)
        if (Test-Path -LiteralPath (Join-Path $legacy 'apt/options.big')) {
            throw 'The verified APT donor was copied into the source installation'
        }

    }

    $retailLayout = Join-Path $root 'retail-de'
    New-Item -ItemType Directory -Path $retailLayout | Out-Null
    [IO.File]::WriteAllBytes((Join-Path $retailLayout 'lotrbfme.exe'), [byte[]]::new(204800))
    [IO.File]::WriteAllBytes((Join-Path $retailLayout 'game.dat'), [byte[]]::new(17945597))
    $retailRejected = $false
    try { Install-ModernCopy $retailLayout (Join-Path $root 'retail-target') $Package }
    catch { $retailRejected = $_.Exception.Message -like '*204800 Bytes*SHA256*Workshop*' }
    if (!$retailRejected -or (Test-Path -LiteralPath (Join-Path $root 'retail-target'))) {
        throw 'Unknown retail bootstrap must be rejected before copying'
    }

    # 3. Reject unknown / corrupted 1.03 source before installing
    $badSource = Join-Path $root 'bad-source'
    Copy-Item -LiteralPath $Control -Destination $badSource -Recurse
    Add-Content -LiteralPath (Join-Path $badSource 'lotrbfme.exe') -Value 'tamper'
    $badSourceRejected = $false
    try { Install-ModernCopy $badSource (Join-Path $root 'bad-managed') $Package }
    catch { $badSourceRejected = $true }
    if (!$badSourceRejected) { throw 'Corrupted 1.03 source was accepted' }
    if (Test-Path -LiteralPath (Join-Path $root 'bad-managed/Spiel')) { throw 'Failed install left Spiel directory' }

    # 4. Install from verified 1.03 source -> Basis/ + Spiel/
    Install-ModernCopy $source $managed $Package
    $mismatch = $false
    try { $null = Get-ModernDiagnosticIdentity $Package (Join-Path $managed 'Spiel') }
    catch { $mismatch = $_.Exception.Message -like '*Update installieren*' }
    if (!$mismatch) { throw 'Diagnostic identity accepted unpatched control EXE' }

    # 5. Delta reconstruction via Update-ModernPayload + target hash verification
    Update-ModernPayload $Package $managed
    Assert-ModernPayload (Join-Path $managed 'Spiel') (Read-ModernHashes $managed)
    $identity = Get-ModernDiagnosticIdentity $Package (Join-Path $managed 'Spiel')
    if ($identity.ExeSha256 -ne $identity.ErwarteteExeSha256) { throw 'Diagnostic identity mismatch' }

    # 6. Original source remained 100% untouched
    if ((Get-FileHash -LiteralPath (Join-Path $source 'lotrbfme.exe') -Algorithm SHA256).Hash -ne $originalExeHash) {
        throw 'Source lotrbfme.exe modified'
    }
    if ((Get-FileHash -LiteralPath (Join-Path $source 'apt/options.big') -Algorithm SHA256).Hash -ne $originalAptHash) {
        throw 'Source apt/options.big modified'
    }

    # 7. Reject tampered delta patch without corrupting managed installation
    $badPackage = Join-Path $root 'bad-package'
    Copy-Item -LiteralPath $Package -Destination $badPackage -Recurse
    Add-Content -LiteralPath (Join-Path $badPackage 'apt-options.big.delta') -Value 'bad'
    $rejected = $false
    try { Update-ModernPayload $badPackage $managed } catch { $rejected = $true }
    if (!$rejected) { throw 'Tampered delta update accepted' }
    Assert-ModernPayload (Join-Path $managed 'Spiel') (Read-ModernHashes $managed)

    # Failed metadata publication must preserve both the current game and the earlier backup.
    $previousBackup = (Get-FileHash -LiteralPath (Join-Path $managed 'Rueckfall/lotrbfme.exe')).Hash
    $writeJson = ${function:Write-ModernJson}
    $rejected = $false
    try {
        function Write-ModernJson([string]$Path, $Value) { throw 'Injected metadata failure' }
        try { Update-ModernPayload $Package $managed }
        catch { $rejected = $_.Exception.Message -eq 'Injected metadata failure' }
    } finally {
        ${function:Write-ModernJson} = $writeJson
    }
    if (!$rejected) { throw 'Metadata failure was not propagated' }
    Assert-ModernPayload (Join-Path $managed 'Spiel') (Read-ModernHashes $managed)
    if ((Get-FileHash -LiteralPath (Join-Path $managed 'Rueckfall/lotrbfme.exe')).Hash -ne $previousBackup) {
        throw 'Metadata failure replaced the earlier rollback backup'
    }

    # A failed rollback metadata write leaves the current installation and
    # the original fallback available for retry.
    $rejected = $false
    try {
        function Write-ModernJson([string]$Path, $Value) { throw 'Injected rollback metadata failure' }
        try { Restore-ModernRollback $managed }
        catch { $rejected = $_.Exception.Message -eq 'Injected rollback metadata failure' }
    } finally {
        ${function:Write-ModernJson} = $writeJson
    }
    if (!$rejected) { throw 'Rollback metadata failure was not propagated' }
    Assert-ModernPayload (Join-Path $managed 'Spiel') (Read-ModernHashes $managed)
    if ((Get-FileHash -LiteralPath (Join-Path $managed 'Rueckfall/lotrbfme.exe')).Hash -ne $previousBackup) {
        throw 'Failed rollback did not preserve the earlier backup'
    }

    # 8. Rollback restore & re-update cycle
    Restore-ModernRollback $managed
    if ((Get-FileHash -LiteralPath (Join-Path $managed 'Spiel/lotrbfme.exe') -Algorithm SHA256).Hash -ne $originalExeHash) {
        throw 'Rollback did not restore original 1.03 EXE'
    }
    $rejected = $false
    try { $null = Get-ModernDiagnosticIdentity $Package (Join-Path $managed 'Spiel') }
    catch { $rejected = $_.Exception.Message -like '*Schutz des Spielprofils*' }
    if (!$rejected) { throw 'Launch identity accepted the vanilla EXE after rollback' }
    Update-ModernPayload $Package $managed
    Assert-ModernPayload (Join-Path $managed 'Spiel') (Read-ModernHashes $managed)

    # 9. Verify Backup deletion & re-update
    Remove-ModernBackup $managed
    if (Test-Path -LiteralPath (Join-Path $managed 'Rueckfall')) { throw 'Backup not removed' }
    Update-ModernPayload $Package $managed
    if (!(Test-Path -LiteralPath (Join-Path $managed 'Rueckfall/lotrbfme.exe'))) { throw 'Backup not recreated on update' }

    # 10. Settings persistence & legacy migration (0.10 / 0.30-Codex / 0.30-Gemini)
    $config = Join-Path $managed 'Einstellungen.json'
    Write-ModernJson $config @{ Resolution = '1920x1080'; Window = $true; Scroll = 75; PrecisionPacer = $true }
    $migrated = Merge-ModernSettings (Get-Content -LiteralPath $config -Raw | ConvertFrom-Json)
    if ($migrated.DisplayMode -ne 'Fenster') { throw 'Legacy Window migration failed' }
    if ($migrated.ScrollFactor -ne 75) { throw 'Legacy Codex Scroll migration failed' }
    if ($migrated.PacerMode -ne 'CpuSchonend') { throw 'Legacy PrecisionPacer migration failed' }
    if (!$migrated.SkipIntro) { throw 'Default SkipIntro failed' }

    # 11. Isolated profile import (non-overwriting!) & verified Options.ini formatting
    $oldProfile = Join-Path $root 'old-profile'
    $unifiedProfile = Join-Path $root $ModernProfileLeaf
    New-Item -ItemType Directory -Path (Join-Path $oldProfile 'Save') -Force | Out-Null
    [IO.File]::WriteAllText((Join-Path $oldProfile 'Options.ini'), "ScrollFactor = 100`r`nVolume = 42`r`n")
    [IO.File]::WriteAllText((Join-Path $oldProfile 'Save/campaign.sav'), 'original-save')

    $imp1 = Import-ModernProfile $oldProfile $unifiedProfile
    if (!$imp1.CopiedOptions -or $imp1.CopiedSaves -ne 1 -or $imp1.SkippedSaves -ne 0) {
        throw 'First profile import counts mismatch'
    }
    $optionsPath = Join-Path $unifiedProfile 'Options.ini'
    $ultra = Get-ModernProfilePreset 'Modern Ultra'
    $ultra.Resolution = '3440x1440'
    $ultra.TerrainLighting = $false
    Set-ModernOptionsFile $optionsPath $ultra
    Set-ModernOptionsFile $optionsPath $ultra
    foreach ($line in @(
        'Resolution = 3440 1440',
        'StaticGameLOD = Custom',
        'IdealStaticGameLOD = Custom',
        'ScrollFactor = 75',
        'TextureReduction = 100',
        'MaxParticleCount = 100',
        'AnisotropicTextureFiltering = yes',
        '3DShadows = yes',
        '2DShadows = yes',
        'TerrainLighting = no',
        'SmoothWaterBorder = yes',
        'HeatEffects = yes',
        'DynamicLOD = no',
        'Volume = 42'
    )) {
        if (@(Get-Content -LiteralPath $optionsPath | Where-Object { $_ -ceq $line }).Count -ne 1) {
            throw "Options.ini verification failed for line: $line"
        }
    }

    # Verify non-overwriting save import on second run
    [IO.File]::WriteAllText((Join-Path $unifiedProfile 'Save/campaign.sav'), 'unified-progress')
    [IO.File]::WriteAllText((Join-Path $oldProfile 'Save/extra.sav'), 'extra-save')
    $imp2 = Import-ModernProfile $oldProfile $unifiedProfile
    if ($imp2.CopiedSaves -ne 1 -or $imp2.SkippedSaves -ne 1) { throw 'Second profile import counts mismatch' }
    if ([IO.File]::ReadAllText((Join-Path $oldProfile 'Save/campaign.sav')) -ne 'original-save' -or
        [IO.File]::ReadAllText((Join-Path $unifiedProfile 'Save/campaign.sav')) -ne 'unified-progress' -or
        [IO.File]::ReadAllText((Join-Path $unifiedProfile 'Save/extra.sav')) -ne 'extra-save') {
        throw 'Profile isolation or non-overwriting save import failed'
    }

    # 12. Verify launch environment mappings for Original, Modern Hoch, Modern Ultra, Experimental QPC
    $classic = Merge-ModernSettings (Get-ModernProfilePreset 'Original (Klassisch)')
    $classicEnv = Get-ModernLaunchEnvironment $classic
    if ($classicEnv.UseWindowArg) { throw 'Classic profile should not use -win' }
    if ($classicEnv.Environment['BFME_MODERN_AF'] -or
        $classicEnv.Environment['BFME_MODERN_BORDERLESS'] -or
        $classicEnv.Environment['BFME_MODERN_PACER'] -or
        $classicEnv.Environment['BFME_MODERN_FREECAM'] -or
        $classicEnv.Environment['BFME_MODERN_SHADOW_BUF']) {
        throw 'Classic profile leaked modern env vars'
    }
    if ($classicEnv.Environment['BFME_MODERN_FOV_PCT'] -ne '0') { throw 'Classic profile must restore 4:3 FOV' }

    $ultraFull = Merge-ModernSettings $ultra
    $ultraEnv = Get-ModernLaunchEnvironment $ultraFull
    if (!$ultraEnv.UseWindowArg) { throw 'Modern Ultra should use -win for borderless' }
    if ($ultraEnv.Environment['BFME_MODERN_AF'] -ne '16') { throw 'Modern Ultra AF != 16' }
    if ($ultraEnv.Environment['BFME_MODERN_BLOOM_RES'] -ne '1024') { throw 'Modern Ultra bloom != 1024' }
    if ($ultraEnv.Environment['BFME_MODERN_SHADOW_BUF'] -ne '1') { throw 'Modern Ultra shadow buf != 1' }
    if ($ultraEnv.Environment['BFME_MODERN_BORDERLESS'] -ne '1') { throw 'Modern Ultra borderless != 1' }
    if ($ultraEnv.Environment['BFME_MODERN_VSYNC'] -ne 'on') { throw 'Modern Ultra VSync != on' }
    if ($ultraEnv.Environment['BFME_MODERN_ZOOM_SCALE'] -ne '175') { throw 'Modern Ultra zoom != 175' }
    if ($ultraEnv.Environment['BFME_MODERN_CLIP_MULT'] -ne '200') { throw 'Modern Ultra clip != 200' }
    if ($null -ne $ultraEnv.Environment['BFME_MODERN_PACER']) { throw 'Graphics presets must keep native timing' }

    $cpuSave = Merge-ModernSettings $ultra
    $cpuSave.PacerMode = 'CpuSchonend'
    if ((Get-ModernLaunchEnvironment $cpuSave).Environment['BFME_MODERN_PACER'] -ne '1') {
        throw 'Explicit CPU-saving pacer selection did not reach the payload'
    }

    $exp = Merge-ModernSettings $ultra
    $exp.PacerMode = 'ExperimentellQpc30'
    $expEnv = Get-ModernLaunchEnvironment $exp
    if ($expEnv.Environment['BFME_MODERN_PACER'] -ne '2') { throw 'Experimental QPC pacer != 2' }

    # 13. Report pruning keeps last 5
    for ($i = 0; $i -lt 7; $i++) {
        $name = 'Diagnose-' + [Guid]::NewGuid().ToString('N')
        Write-ModernJson (Join-Path $managed ($name + '.json')) @{ Number = $i }
        Set-Content -LiteralPath (Join-Path $managed ($name + '.jsonl')) -Value '{}'
        Start-Sleep -Milliseconds 15
    }
    Remove-OldModernReports $managed
    if (@(Get-ModernReports $managed).Count -ne 5) { throw 'Report pruning failed' }

    # Offline recovery without any Modern installation. Exercise the split
    # source with a simulated retail identification, never a fake production hash.
    if ((Get-OriginalPlusSource $source) -ne 'Workshop 1.03') { throw 'Workshop recognition failed' }
    Copy-Item -LiteralPath (Join-Path $source 'apt') -Destination (Join-Path $retailLayout 'apt') -Recurse
    $fresh = Join-Path $root 'fresh-plus'
    try {
        # Only simulate absent DVD files. APT, Workshop, deltas and their
        # verification still use the real Get-FileHash implementation.
        $dvd = @{
            204800 = 'AE1BDD0EA74255C05F42402D2C9A415B65831CAB9BFBC2277A28A77BC0088AB5'
            17945597 = '8BBE244A0026BFD177113E0A55EC9A8D0B5FA80FF2473BF50ECF0052442D262E'
            111 = 'f5220a9357c467d5ed8499dc9140d2d995e487abd8ba08216dba7496782e8156'
            112 = 'd106176a3dc369328a7e2fb93d5efab288878292567a38e3c6cc73e7e7618863'
            113 = 'ebcefc8d04610798a8dbf7d8fbfea48327388b75d3deecdeeee04d728127c229'
        }
        function Get-FileHash([string]$LiteralPath,[string]$Algorithm) {
            $length = [int](Get-Item -LiteralPath $LiteralPath).Length
            if ($dvd.ContainsKey($length) -and (Split-Path -Leaf $LiteralPath) -in @('lotrbfme.exe','game.dat','ini.big','_patch103.big','_germanpatch103.big')) {
                return @{ Hash=$dvd[$length] }
            }
            Microsoft.PowerShell.Utility\Get-FileHash -LiteralPath $LiteralPath -Algorithm $Algorithm
        }
        [IO.File]::WriteAllBytes((Join-Path $retailLayout 'ini.big'),[byte[]]::new(111))
        $failed = $false
        try { Get-OriginalPlusSource $retailLayout } catch { $failed = $_.Exception.Message -like '*Patch 1.03 fehlt*' }
        if (!$failed) { throw 'Unpatched DVD accepted' }
        [IO.File]::WriteAllBytes((Join-Path $retailLayout '_patch103.big'),[byte[]]::new(112))
        [IO.File]::WriteAllBytes((Join-Path $retailLayout '_germanpatch103.big'),[byte[]]::new(113))
        if ((Get-OriginalPlusSource $retailLayout) -ne 'Retail-DE') { throw 'Patched German layout missed' }
        $start = Get-DvdLaunch $retailLayout
        if ($start.FilePath -ne (Join-Path $retailLayout 'lotrbfme.exe') -or $start.WorkingDirectory -ne $retailLayout) { throw 'Wrong retail startup' }
        $dvdRoot = Join-Path $root 'dvd-launcher'
        $dvdProfile = Join-Path $root 'dvd-profile'
        $dvdFile = Join-Path $dvdProfile 'Options.ini'
        $dvdSettings = Get-ModernDefaultSettings
        Set-DvdOptions $dvdRoot $dvdProfile $dvdSettings
        if ((Get-Content -LiteralPath $dvdFile -Raw) -notmatch 'Resolution = 1920 1080') { throw 'No DVD resolution' }
        Restore-DvdOptions $dvdRoot $dvdProfile
        if (Test-Path -LiteralPath $dvdFile) { throw 'First run rollback failed' }
        [IO.File]::WriteAllText($dvdFile,'AudioVolume = 42')
        Set-DvdOptions $dvdRoot $dvdProfile $dvdSettings
        $dvdSettings.ScrollFactor = 75
        Set-DvdOptions $dvdRoot $dvdProfile $dvdSettings
        $ini = Get-Content -LiteralPath $dvdFile -Raw
        if ($ini -notmatch 'ScrollFactor = 75' -or $ini -notmatch 'AudioVolume = 42') { throw 'DVD preferences lost' }
        Restore-DvdOptions $dvdRoot $dvdProfile
        if ([IO.File]::ReadAllText($dvdFile) -cne 'AudioVolume = 42') { throw 'Original DVD options lost' }
        if (Test-Path -LiteralPath (Join-Path $dvdRoot 'Spiel')) { throw 'Unexpected game copy' }
        $failed = $false
        try { Install-ModernCopy $retailLayout $fresh $Package '' (Join-Path $retailLayout 'lotrbfme.exe') }
        catch { $failed = $true }
        if (!$failed -or (Test-Path -LiteralPath $fresh)) { throw 'Invalid donor accepted' }
        Install-ModernCopy $retailLayout $fresh $Package '' (Join-Path $source 'lotrbfme.exe')
    } finally { Remove-Item Function:Get-FileHash }
    if ((Get-Item -LiteralPath (Join-Path $retailLayout 'lotrbfme.exe')).Length -ne 204800) { throw 'Source overwritten' }
    Update-ModernPayload $Package $fresh
    $originalBackup = (Get-FileHash -LiteralPath (Join-Path $fresh 'Rueckfall/lotrbfme.exe')).Hash
    [IO.File]::Delete((Join-Path $fresh 'Spiel/lotrbfme.exe'))
    [IO.File]::WriteAllText((Join-Path $fresh 'Spiel/apt/options.big'),'damaged')
    Update-ModernPayload $Package $fresh -Repair
    Assert-ModernPayload (Join-Path $fresh 'Spiel') (Get-ModernPayload $Package)
    if ((Get-FileHash -LiteralPath (Join-Path $fresh 'Rueckfall/lotrbfme.exe')).Hash -ne $originalBackup) { throw 'Backup changed' }
    $archive = Disable-OriginalPlus $fresh
    Assert-ModernPayload (Join-Path $archive 'Spiel') (Get-ModernPayload $Package)
    Install-ModernCopy $source $fresh $Package
    Update-ModernPayload $Package $fresh
    Assert-ModernPayload (Join-Path $fresh 'Spiel') (Get-ModernPayload $Package)
    if ($ModernProfileLeaf -ne 'BFME-Original-1' -or (Get-ModernDefaultSettings).PacerMode -ne 'Original') { throw 'Unsafe defaults' }

    $before = @($env:LOCALAPPDATA,$env:APPDATA,$env:USERPROFILE)
    try {
        $env:LOCALAPPDATA = $root
        $env:APPDATA = $root
        $env:USERPROFILE = $root
        $old = Join-Path $root 'Open-BFME-Modern/Launcher-0.31-Unified/Diagnosen'
        New-Item -ItemType Directory -Path $old -Force | Out-Null
        $reportFile = Join-Path $old ('Diagnose-' + [Guid]::NewGuid().ToString('N') + '.json')
        Write-ModernJson $reportFile @{Version='0.31'; Exitcode=0; DiagnoseEXE='test'}
        $keep = Join-Path $old 'Save.sav'
        [IO.File]::WriteAllText($keep,'test')
        $rows = @(Get-PlusInventory | Where-Object { $_.Hash })
        if ($rows.Count -ne 1 -or ![IO.File]::Exists($reportFile)) { throw 'Preview changed files or missed report' }
        $secured = Backup-PlusReport $rows[0]
        if (![IO.File]::Exists((Join-Path $secured (Split-Path -Leaf $reportFile))) -or [IO.File]::Exists($reportFile) -or ![IO.File]::Exists($keep)) { throw 'Archive or save protection failed' }
    } finally {
        $env:LOCALAPPDATA = $before[0]
        $env:APPDATA = $before[1]
        $env:USERPROFILE = $before[2]
    }

    # 14. Junction / reparse-point rejection
    $outside = Join-Path $root 'outside'
    New-Item -ItemType Directory -Path $outside | Out-Null
    $junction = Join-Path $source 'linked'
    if ($env:OS -eq 'Windows_NT') {
        New-Item -ItemType Junction -Path $junction -Target $outside | Out-Null
    } else {
        New-Item -ItemType SymbolicLink -Path $junction -Target $outside | Out-Null
    }
    $junctionRejected = $false
    try { Install-ModernCopy $source (Join-Path $root 'junction-test') $Package }
    catch { $junctionRejected = $true }
    if (!$junctionRejected) { throw 'Reparse point was accepted' }

    Write-Output 'BFME Modern Original Plus 1.0 Launcher, delta reconstruction, rollback, profile isolation, and safety checks passed.'
} finally {
    if (Test-Path -LiteralPath $root) { Remove-Item -LiteralPath $root -Recurse -Force }
}
