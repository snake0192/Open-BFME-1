Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ModernVersion = '0.30-Gemini'
$ModernManagedMarker = '0.30-Gemini'
$ModernFiles = @('lotrbfme.exe', 'apt/options.big')
$ModernSourceHashes = @(
    'c1a907c44b84df129c1f18dc7365ea25ba438f9b8f39a374b86ed852936ff0a9',
    'd5960dc0166f04d6e296056c5f3e44cdb57cdb479d640fd51ba27b7d626dd8bf',
    '9af8b6219ec8037363918f712ac66f34d1f60f3de7897d0f23571fd6ac0e1faa',
    '63802916ef40530ce79fa6450491a0063d933c2d30afac9385d62e68dc81c803'
)

function Assert-PlainPath([string]$Path) {
    for ($cursor = [IO.Path]::GetFullPath($Path); $cursor; $cursor = [IO.Path]::GetDirectoryName($cursor)) {
        $item = Get-Item -LiteralPath $cursor -Force -ErrorAction SilentlyContinue
        if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Verknüpfung gefunden. $cursor"
        }
    }
}

function Get-PlainTree([string]$Path) {
    Assert-PlainPath $Path
    foreach ($item in Get-ChildItem -LiteralPath $Path -Force) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Verknüpfung gefunden. $($item.FullName)" }
        $item
        if ($item.PSIsContainer) { Get-PlainTree $item.FullName }
    }
}

function Write-ModernJson([string]$Path, $Value) {
    Assert-PlainPath $Path
    $temp = $Path + '.' + [Guid]::NewGuid().ToString('N')
    try {
        $Value | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $temp -Encoding UTF8
        if ([IO.File]::Exists($Path)) { [IO.File]::Replace($temp, $Path, $temp + ".previous") }
        else { [IO.File]::Move($temp, $Path) }
    } finally {
        if ([IO.File]::Exists($temp)) { [IO.File]::Delete($temp) }
        if ([IO.File]::Exists($temp + ".previous")) { [IO.File]::Delete($temp + ".previous") }
    }
}

function Get-ModernPayload([string]$Package) {
    Assert-PlainPath (Join-Path $Package 'SHA256SUMS.txt')
    $lines = Get-Content -LiteralPath (Join-Path $Package 'SHA256SUMS.txt')
    $hashes = @{}
    foreach ($file in $ModernFiles) {
        $pattern = '^([a-fA-F0-9]{64})  ' + [regex]::Escape($file) + '$'
        $entries = @($lines | Where-Object { $_ -match $pattern })
        if ($entries.Count -ne 1) { throw "Prüfsumme fehlt oder ist mehrfach vorhanden. $file" }
        $hashes[$file] = [regex]::Match($entries[0], $pattern).Groups[1].Value
    }
    Assert-ModernPayload $Package $hashes
    $hashes
}

function Assert-ModernPayload([string]$Root, $Hashes) {
    foreach ($file in $ModernFiles) {
        $path = Join-Path $Root $file
        Assert-PlainPath $path
        if ((Get-FileHash -LiteralPath $path).Hash -ne $Hashes[$file]) { throw "Prüfsumme stimmt nicht. $file" }
    }
}

function Get-ModernDefaultSettings {
    @{
        Source = ''
        Profile = 'Modern Hoch'
        Resolution = '1920x1080'
        DisplayMode = 'Rahmenlos'
        Quality = 'Custom'
        AnisotropicLevel = 16
        BloomResolution = 512
        ShadowBufferExpanded = $true
        ClipDistancePct = 150
        Shadows3D = $true
        Shadows2D = $true
        SoftWater = $true
        HeatEffects = $true
        FullTextures = $true
        DynamicLOD = $false
        ParticleCap = 2000
        FovPct = 100
        ZoomScalePct = 150
        ScrollSpeedPct = 125
        FreeCamera = $true
        PrecisionPacer = $true
        VSync = 'An'
        Diagnose = $false
        SkipIntro = $true
    }
}

function Get-ModernProfilePreset([string]$Name) {
    switch ($Name) {
        'Original (Klassisch)' {
            @{
                Profile = 'Original (Klassisch)'
                DisplayMode = 'Vollbild'
                Quality = 'High'
                AnisotropicLevel = 0
                BloomResolution = 256
                ShadowBufferExpanded = $false
                ClipDistancePct = 100
                Shadows3D = $true
                Shadows2D = $true
                SoftWater = $true
                HeatEffects = $true
                FullTextures = $false
                DynamicLOD = $true
                ParticleCap = 1000
                FovPct = 0
                ZoomScalePct = 100
                ScrollSpeedPct = 100
                FreeCamera = $false
                PrecisionPacer = $false
                VSync = 'Standard'
            }
        }
        'Modern Ausgewogen' {
            @{
                Profile = 'Modern Ausgewogen'
                DisplayMode = 'Rahmenlos'
                Quality = 'Custom'
                AnisotropicLevel = 8
                BloomResolution = 512
                ShadowBufferExpanded = $true
                ClipDistancePct = 125
                Shadows3D = $true
                Shadows2D = $true
                SoftWater = $true
                HeatEffects = $true
                FullTextures = $true
                DynamicLOD = $false
                ParticleCap = 1500
                FovPct = 100
                ZoomScalePct = 125
                ScrollSpeedPct = 115
                FreeCamera = $true
                PrecisionPacer = $true
                VSync = 'An'
            }
        }
        'Modern Ultra' {
            @{
                Profile = 'Modern Ultra'
                DisplayMode = 'Rahmenlos'
                Quality = 'Custom'
                AnisotropicLevel = 16
                BloomResolution = 1024
                ShadowBufferExpanded = $true
                ClipDistancePct = 200
                Shadows3D = $true
                Shadows2D = $true
                SoftWater = $true
                HeatEffects = $true
                FullTextures = $true
                DynamicLOD = $false
                ParticleCap = 3000
                FovPct = 105
                ZoomScalePct = 175
                ScrollSpeedPct = 135
                FreeCamera = $true
                PrecisionPacer = $true
                VSync = 'An'
            }
        }
        'Große Schlachten' {
            @{
                Profile = 'Große Schlachten'
                DisplayMode = 'Rahmenlos'
                Quality = 'Custom'
                AnisotropicLevel = 8
                BloomResolution = 512
                ShadowBufferExpanded = $true
                ClipDistancePct = 175
                Shadows3D = $true
                Shadows2D = $true
                SoftWater = $true
                HeatEffects = $false
                FullTextures = $true
                DynamicLOD = $true
                ParticleCap = 1000
                FovPct = 105
                ZoomScalePct = 175
                ScrollSpeedPct = 135
                FreeCamera = $true
                PrecisionPacer = $true
                VSync = 'Aus'
            }
        }
        default {
            @{
                Profile = 'Modern Hoch'
                DisplayMode = 'Rahmenlos'
                Quality = 'Custom'
                AnisotropicLevel = 16
                BloomResolution = 512
                ShadowBufferExpanded = $true
                ClipDistancePct = 150
                Shadows3D = $true
                Shadows2D = $true
                SoftWater = $true
                HeatEffects = $true
                FullTextures = $true
                DynamicLOD = $false
                ParticleCap = 2000
                FovPct = 100
                ZoomScalePct = 150
                ScrollSpeedPct = 125
                FreeCamera = $true
                PrecisionPacer = $true
                VSync = 'An'
            }
        }
    }
}

function Get-ModernSkipIntro($Settings) {
    $value = $Settings.PSObject.Properties['SkipIntro']
    if ($value -and $value.Value -is [bool]) { return $value.Value }
    return $true
}

function Merge-ModernSettings($Saved) {
    $merged = Get-ModernDefaultSettings
    if ($null -eq $Saved) { return $merged }
    foreach ($key in @($merged.Keys)) {
        if ($key -eq 'SkipIntro') { continue }
        $prop = $Saved.PSObject.Properties[$key]
        if ($prop -and $null -ne $prop.Value) {
            $merged[$key] = $prop.Value
        }
    }
    $merged.SkipIntro = Get-ModernSkipIntro $Saved
    # Migrate legacy Window boolean if DisplayMode was not saved.
    if (!$Saved.PSObject.Properties['DisplayMode'] -and $Saved.PSObject.Properties['Window']) {
        $merged.DisplayMode = if ($Saved.Window) { 'Fenster' } else { 'Vollbild' }
    }
    $merged
}

function Get-ModernLaunchEnvironment($Settings) {
    $envMap = @{}
    $envMap['BFME_MODERN_SKIP_INTRO'] = if ($Settings.SkipIntro) { '1' } else { $null }
    $envMap['BFME_MODERN_AF'] = if ([int]$Settings.AnisotropicLevel -ge 4) { [string][int]$Settings.AnisotropicLevel } else { $null }
    $envMap['BFME_MODERN_BLOOM_RES'] = if ([int]$Settings.BloomResolution -in @(512, 1024)) { [string][int]$Settings.BloomResolution } else { $null }
    $envMap['BFME_MODERN_SHADOW_BUF'] = if ($Settings.ShadowBufferExpanded) { '1' } else { $null }
    $envMap['BFME_MODERN_BORDERLESS'] = if ($Settings.DisplayMode -eq 'Rahmenlos') { '1' } else { $null }
    $envMap['BFME_MODERN_VSYNC'] = switch ($Settings.VSync) {
        'An'  { 'on' }
        'Aus' { 'off' }
        default { $null }
    }
    $envMap['BFME_MODERN_FOV_PCT'] = if ([int]$Settings.FovPct -ne 100) { [string][int]$Settings.FovPct } else { $null }
    $envMap['BFME_MODERN_ZOOM_SCALE'] = if ([int]$Settings.ZoomScalePct -gt 100) { [string][int]$Settings.ZoomScalePct } else { $null }
    $envMap['BFME_MODERN_CLIP_MULT'] = if ([int]$Settings.ClipDistancePct -gt 100) { [string][int]$Settings.ClipDistancePct } else { $null }
    $envMap['BFME_MODERN_SCROLL_MULT'] = if ([int]$Settings.ScrollSpeedPct -ne 100) { [string][int]$Settings.ScrollSpeedPct } else { $null }
    $envMap['BFME_MODERN_FREECAM'] = if ($Settings.FreeCamera) { '1' } else { $null }
    $envMap['BFME_MODERN_PACER'] = if ($Settings.PrecisionPacer) { '1' } else { $null }
    $useWindowFlag = ($Settings.DisplayMode -eq 'Fenster' -or $Settings.DisplayMode -eq 'Rahmenlos')
    @{ Environment = $envMap; UseWindowArg = $useWindowFlag }
}

function Format-ModernOptionsIni([string]$ExistingContent, $Settings) {
    $content = if ($null -ne $ExistingContent) { $ExistingContent } else { '' }
    $idealLod = if ($Settings.Quality -eq 'Custom') { 'UltraHigh' } else { $Settings.Quality }
    $pairs = [System.Collections.ArrayList]::new()
    [void]$pairs.Add(@('Resolution', ($Settings.Resolution -replace 'x', ' ')))
    [void]$pairs.Add(@('StaticGameLOD', $Settings.Quality))
    [void]$pairs.Add(@('IdealStaticGameLOD', $idealLod))
    if ($Settings.Quality -eq 'Custom') {
        $yn = { param($b) if ($b) { 'yes' } else { 'no' } }
        [void]$pairs.Add(@('3DShadows', (& $yn $Settings.Shadows3D)))
        [void]$pairs.Add(@('2DShadows', (& $yn $Settings.Shadows2D)))
        [void]$pairs.Add(@('SmoothWaterBorder', (& $yn $Settings.SoftWater)))
        [void]$pairs.Add(@('HeatEffects', (& $yn $Settings.HeatEffects)))
        [void]$pairs.Add(@('AnisotropicTextureFiltering', (& $yn ([int]$Settings.AnisotropicLevel -ge 2))))
        [void]$pairs.Add(@('TerrainLighting', 'yes'))
        [void]$pairs.Add(@('ShowProps', 'yes'))
        [void]$pairs.Add(@('ExtraAnimations', 'yes'))
        [void]$pairs.Add(@('DynamicLOD', (& $yn $Settings.DynamicLOD)))
        [void]$pairs.Add(@('TextureReduction', $(if ($Settings.FullTextures) { '0' } else { '1' })))
        [void]$pairs.Add(@('MaxParticleCount', [string][int]$Settings.ParticleCap))
    }
    foreach ($pair in $pairs) {
        $content = [regex]::Replace($content, '(?im)^\s*' + [regex]::Escape($pair[0]) + '\s*=.*(?:\r?\n|$)', '')
        if ($content.Length -gt 0 -and !$content.EndsWith("`n")) { $content += "`r`n" }
        $content += "$($pair[0]) = $($pair[1])`r`n"
    }
    $content
}

function Get-ModernDiagnosticIdentity([string]$Package, [string]$Game) {
    $expected = (Get-ModernPayload $Package)['lotrbfme.exe']
    $path = Join-Path $Game 'lotrbfme.exe'
    Assert-PlainPath $path
    $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
    if ($actual -ne $expected) {
        throw 'Die Diagnose benötigt die EXE dieses Pakets. Bitte diesen Paketordner über „Update installieren“ auswählen.'
    }
    @{ ExeSha256=$actual; ErwarteteExeSha256=$expected }
}

function Install-ModernCopy([string]$Source, [string]$Root, $PackageHashes = @{}) {
    $game = Join-Path $Root 'Spiel'
    Assert-PlainPath $game
    if (Test-Path -LiteralPath $game) { throw 'Ein Spielordner ist bereits vorhanden.' }
    $source = (Resolve-Path -LiteralPath $Source).ProviderPath
    if ($Root.StartsWith($source.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase) -or $Root -eq $source) {
        throw 'Testordner muss außerhalb der Quelle liegen.'
    }
    $null = @(Get-PlainTree $source)
    $known = $ModernSourceHashes + @($PackageHashes['lotrbfme.exe'])
    if ((Get-FileHash -LiteralPath (Join-Path $source 'lotrbfme.exe')).Hash -notin $known) {
        throw 'Die EXE der Ausgangsinstallation ist unbekannt. Bitte eine geprüfte Original-1.03- oder Testfassung auswählen.'
    }
    $stage = Join-Path $Root ('Import-' + [Guid]::NewGuid().ToString('N'))
    Copy-Item -LiteralPath $source -Destination $stage -Recurse
    [IO.File]::WriteAllText((Join-Path $stage '.bfme-modern-managed'), $ModernManagedMarker)
    [IO.Directory]::Move($stage, $game)
}

function Assert-ManagedGame([string]$Game) {
    $marker = Join-Path $Game '.bfme-modern-managed'
    Assert-PlainPath $marker
    $validMarkers = @('0.10', $ModernManagedMarker)
    if (![IO.File]::Exists($marker) -or ([IO.File]::ReadAllText($marker) -notin $validMarkers)) {
        throw 'Der Ordner wurde nicht vom Launcher eingerichtet.'
    }
}

function Remove-ModernBackup([string]$Root) {
    $backup = Join-Path $Root 'Rueckfall'
    Assert-PlainPath $backup
    if (![IO.Directory]::Exists($backup)) { return }
    $entries = @(Get-PlainTree $backup)
    if (@($entries | Where-Object { $_.FullName.Substring($backup.Length+1).Replace('\','/') -notin @('apt','apt/options.big','lotrbfme.exe') }).Count) {
        throw 'Der Rückfallordner enthält fremde Dateien.'
    }
    foreach ($file in $ModernFiles) { $path = Join-Path $backup $file; if ([IO.File]::Exists($path)) { [IO.File]::Delete($path) } }
    if ([IO.Directory]::Exists((Join-Path $backup 'apt'))) { [IO.Directory]::Delete((Join-Path $backup 'apt')) }
    [IO.Directory]::Delete($backup)
}

function Restore-ModernPayload([string]$Root, [string]$Backup) {
    $game = Join-Path $Root 'Spiel'
    foreach ($file in $ModernFiles) {
        Assert-PlainPath (Join-Path $backup $file)
        Assert-PlainPath (Join-Path $game $file)
        Copy-Item -LiteralPath (Join-Path $backup $file) -Destination (Join-Path $game $file) -Force
    }
}

function Update-ModernPayload([string]$Package, [string]$Root) {
    $hashes = Get-ModernPayload $Package
    $game = Join-Path $Root 'Spiel'
    $backup = Join-Path $Root 'Rueckfall'
    $metadata = Join-Path $Root 'Spielstand.json'
    Assert-ManagedGame $game
    $null = @(Get-PlainTree $game)
    if (Test-Path -LiteralPath $metadata) { Assert-ModernPayload $game (Read-ModernHashes $Root) }
    $pending = Join-Path $Root ('Update-Sicherung-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path (Join-Path $pending 'apt') -Force | Out-Null
    foreach ($file in $ModernFiles) { Copy-Item -LiteralPath (Join-Path $game $file) -Destination (Join-Path $pending $file) }
    try {
        foreach ($file in $ModernFiles) { Copy-Item -LiteralPath (Join-Path $Package $file) -Destination (Join-Path $game $file) -Force }
        Assert-ModernPayload $game $hashes
        Remove-ModernBackup $Root
        Write-ModernJson $metadata $hashes
    } catch {
        Restore-ModernPayload $Root $pending
        throw
    }
    [IO.Directory]::Move($pending, $backup)
}

function Read-ModernHashes([string]$Root) {
    $path = Join-Path $Root 'Spielstand.json'
    Assert-PlainPath $path
    $saved = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
    $result = @{}
    foreach ($file in $ModernFiles) { $result[$file] = $saved.PSObject.Properties[$file].Value }
    $result
}

function Get-ModernReports([string]$Folder) {
    Assert-PlainPath $Folder
    Get-ChildItem -LiteralPath $Folder -File -Force |
        Where-Object { $_.Name -match '^Diagnose-[0-9a-f]{32}\.json$' -and !($_.Attributes -band [IO.FileAttributes]::ReparsePoint) } |
        Sort-Object LastWriteTimeUtc, Name -Descending
}

function Remove-OldModernReports([string]$Folder) {
    foreach ($item in Get-ModernReports $Folder | Select-Object -Skip 5) {
        Assert-PlainPath $item.FullName
        $raw = [IO.Path]::ChangeExtension($item.FullName, '.jsonl')
        Assert-PlainPath $raw
        if ([IO.File]::Exists($raw)) { [IO.File]::Delete($raw) }
        [IO.File]::Delete($item.FullName)
    }
}

function Invoke-ModernProcess([string]$Executable, [string]$Arguments) {
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName = $Executable
    $info.Arguments = $Arguments
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $process = [Diagnostics.Process]::Start($info)
    try {
        $output = $process.StandardOutput.ReadToEndAsync()
        $errors = $process.StandardError.ReadToEndAsync()
        $process.WaitForExit()
        [pscustomobject]@{ ExitCode=$process.ExitCode; Output=$output.Result; Error=$errors.Result }
    } finally { $process.Dispose() }
}

function Find-ModernPython {
    foreach ($candidate in @(@{Name='py.exe'; Prefix='-3 '}, @{Name='python.exe'; Prefix=''})) {
        $command = Get-Command $candidate.Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if (!$command) { continue }
        try {
            $result = Invoke-ModernProcess $command.Source ($candidate.Prefix + '-c "import sys; print(sys.version_info[0])"')
            if ($result.ExitCode -eq 0 -and $result.Output.Trim() -eq '3') {
                return @{ Executable=$command.Source; Prefix=$candidate.Prefix }
            }
        } catch { continue }
    }
    throw 'Keine funktionsfähige Python-3-Installation gefunden.'
}
