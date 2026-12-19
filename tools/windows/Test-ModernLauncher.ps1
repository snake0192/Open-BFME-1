param(
    [Parameter(Mandatory = $true)][string]$Package,
    [Parameter(Mandatory = $true)][string]$Control,
    [string]$MigrationControl
)
. (Join-Path $PSScriptRoot 'ModernLauncher.Core.ps1')

$root = Join-Path ([IO.Path]::GetTempPath()) ('bfme-launcher-031-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $root | Out-Null
try {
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
    catch { $retailRejected = $_.Exception.Message -like '*204800 Bytes*SHA256*0.9-Graphics-C*' }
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


    $settings = @{
        Advanced=$true; DisplayMode='Rahmenlos'; VSync='An'; AnisotropicLevel=16
        Resolution='3440x1440'; Quality='Custom'; ScrollFactor=75
        TextureQuality=100; ParticleCapPct=66; Shadows3D=$true; Shadows2D=$false
        TerrainLighting=$true; SoftWater=$true; HeatEffects=$false; DynamicLOD=$true
    }
    if ((Get-IntegrationVariant $settings) -ne 'Kombiniert') { throw 'Combined variant not selected' }
    $ini = Format-ModernOptionsIni "TerrainLighting = no`r`nVolume = 42" $settings
    foreach ($line in @('Resolution = 3440 1440', 'StaticGameLOD = Custom', 'ScrollFactor = 75',
                         'TextureReduction = 100', 'MaxParticleCount = 66',
                         'TerrainLighting = yes', '2DShadows = no', 'Volume = 42')) {
        if (!$ini.Contains($line)) { throw "Missing native setting $line" }
    }
    if ($ini.Contains('TerrainLighting = no')) { throw 'Duplicate INI key' }
    $settings.DisplayMode = 'Fenster'
    $settings.VSync = 'Standard'
    if ((Get-IntegrationVariant $settings) -ne 'Grafik') { throw 'Graphics isolation failed' }
    $settings.AnisotropicLevel = 0
    $settings.VSync = 'Aus'
    if ((Get-IntegrationVariant $settings) -ne 'Anzeige') { throw 'Display isolation failed' }
    $settings.Advanced = $false
    if ((Get-IntegrationVariant $settings) -ne 'Standard' -or
        $null -ne (Get-IntegrationEnvironment $settings).BFME_MODERN_VSYNC) { throw 'Standard isolation failed' }
    Write-Output 'Codex integration installation, rollback, migration and preferences passed.'
} finally {
    Remove-Item -LiteralPath $root -Recurse -Force
}
