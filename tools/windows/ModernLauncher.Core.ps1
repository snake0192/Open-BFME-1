Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ModernVersion = 'Original-Plus-1.0'
$ModernManagedMarker = 'Original-Plus-1.0'
$ModernProfileLeaf = 'BFME-Original-1'
$ModernFiles = @('lotrbfme.exe', 'apt/options.big')
$ModernResolutions = @(
    '1280x720', '1600x900', '1920x1080',
    '2560x1080', '2560x1440', '3440x1440',
    '3840x1600', '3840x2160'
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

function Get-ModernTreeSizeBytes([string]$Path) {
    if (![IO.Directory]::Exists($Path)) { return 0L }
    [long]$total = 0L
    foreach ($item in @(Get-PlainTree $Path)) {
        if (!$item.PSIsContainer) { $total += [long]$item.Length }
    }
    $total
}

function Write-ModernJson([string]$Path, $Value) {
    Assert-PlainPath $Path
    $temp = $Path + '.' + [Guid]::NewGuid().ToString('N')
    try {
        $Value | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $temp -Encoding UTF8
        if ([IO.File]::Exists($Path)) { [IO.File]::Replace($temp, $Path, $temp + '.previous') }
        else { [IO.File]::Move($temp, $Path) }
    } finally {
        if ([IO.File]::Exists($temp)) { [IO.File]::Delete($temp) }
        if ([IO.File]::Exists($temp + '.previous')) { [IO.File]::Delete($temp + '.previous') }
    }
}

function Get-UnifiedPayload([string]$Package) {
    $metadata = Join-Path $Package 'Payload.json'
    Assert-PlainPath $metadata
    if (![IO.File]::Exists($metadata)) { throw 'Payload.json fehlt im Paketordner.' }
    $manifest = Get-Content -LiteralPath $metadata -Raw | ConvertFrom-Json
    $entries = @{}
    foreach ($file in $ModernFiles) {
        $prop = $manifest.PSObject.Properties[$file]
        if (!$prop -or $null -eq $prop.Value) { throw "Paketmetadaten unvollständig. $file" }
        $entry = $prop.Value
        $stem = $file.Replace('/', '-')
        $alternatives = @(Get-ModernSettingValue $entry 'alternatives' | Where-Object { $null -ne $_ })
        if ($alternatives.Count -gt 12) { throw "Zu viele Delta-Basen. $file" }
        $seen = @{}
        foreach ($candidate in @($entry) + $alternatives) {
            if (@($candidate.source, $candidate.target, $candidate.sha256 | Where-Object { $_ -notmatch '^[0-9a-f]{64}$' }).Count -or
                $candidate.target -ne $entry.target -or $seen.ContainsKey($candidate.source)) {
                throw "Ungültiges Paketformat. $file"
            }
            $expectedName = if ([object]::ReferenceEquals($candidate, $entry)) { "$stem.delta" }
                else { "$stem.$($candidate.source).delta" }
            if ($candidate.patch -cne $expectedName) { throw "Ungültiger Patchname. $file" }
            $seen[$candidate.source] = $true
            $patch = Join-Path $Package $candidate.patch
            Assert-PlainPath $patch
            if (![IO.File]::Exists($patch)) { throw "Patchdatei fehlt. $($candidate.patch)" }
            if ((Get-FileHash -LiteralPath $patch -Algorithm SHA256).Hash -ne $candidate.sha256) {
                throw "Beschädigter Patch. $($candidate.patch)"
            }
        }
        $entries[$file] = $entry
    }
    $entries
}

function Select-UnifiedBase([string]$Path, $Entry, [string]$Label) {
    Assert-PlainPath $Path
    $alternatives = @(Get-ModernSettingValue $Entry 'alternatives' | Where-Object { $null -ne $_ })
    $candidates = @($Entry) + $alternatives
    $detected = 'Datei fehlt'
    if ([IO.File]::Exists($Path)) {
        $size = (Get-Item -LiteralPath $Path).Length
        $hash = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
        foreach ($candidate in $candidates) {
            if ($candidate.source -eq $hash) { return $candidate }
        }
        $detected = "$size Bytes, SHA256 $hash"
        if ($hash -eq 'ae1bdd0ea74255c05f42402d2c9a415b65831cab9bfbc2277a28a77bc0088ab5') {
            $detected += ' (deutsche Original-Startdatei)'
        }
    }
    $expected = ($candidates | ForEach-Object { $_.source }) -join "`r`n"
    throw ("Inkompatible Basis für $Label. $detected`r`nPfad: $Path`r`n" +
           "Erwartet: Workshop-1.03 oder eine unterstützte Modern-Datei. SHA256:`r`n$expected`r`n" +
           'Bitte die deutsche DVD mit EA 1.03 und eigener Workshop-EXE oder die vollständige Workshop-Installation wählen. ' +
           'Das Archiv liegt unter apt\options.big. Falls die Prüfung weiterhin fehlschlägt, Installationsdiagnose.ps1 starten.')
}

function Get-ModernPayload([string]$Package) {
    $entries = Get-UnifiedPayload $Package
    $hashes = @{}
    foreach ($file in $ModernFiles) { $hashes[$file] = $entries[$file].target }
    $hashes
}

function Expand-UnifiedPatch([string]$Source, [string]$Patch, [string]$Output, $Entry) {
    foreach ($path in @($Source, $Patch, $Output)) { Assert-PlainPath $path }
    if (![IO.File]::Exists($Source)) { throw "Basisdatei fehlt. $Source" }
    if ((Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash -ne $Entry.source) {
        throw "Unbekannte 1.03-Basis. $Source"
    }
    $bytes = [IO.File]::ReadAllBytes($Source)
    $reader = [IO.BinaryReader]::new([IO.File]::OpenRead($Patch))
    try {
        $header = $reader.ReadBytes(5)
        if ($header.Length -ne 5 -or [Text.Encoding]::ASCII.GetString($header) -cne 'BFMD1') {
            throw 'Ungültiger Patchkopf.'
        }
        $size = $reader.ReadUInt32()
        if (!$size -or $size -gt 32MB) { throw 'Ungültige Patchgröße.' }
        $stream = [IO.MemoryStream]::new([int]$size)
        try {
            while ($reader.BaseStream.Position -lt $reader.BaseStream.Length) {
                $op = $reader.ReadByte()
                $offset = if ($op -eq 67) { $reader.ReadUInt32() } else { 0 }
                $count = $reader.ReadUInt32()
                if (!$count -or $count -gt ($size - $stream.Length)) { throw 'Ungültiger Patchbereich.' }
                switch ($op) {
                    67 {
                        if ([long]$offset + $count -gt $bytes.Length) { throw 'Kopierbereich außerhalb der Basis.' }
                        $stream.Write($bytes, [int]$offset, [int]$count)
                    }
                    76 {
                        $literal = $reader.ReadBytes([int]$count)
                        if ($literal.Length -ne $count) { throw 'Unvollständiger Patch.' }
                        $stream.Write($literal, 0, $literal.Length)
                    }
                    default { throw 'Unbekannter Patchbefehl.' }
                }
            }
            if ($stream.Length -ne $size) { throw 'Unvollständiges Patchziel.' }
            [IO.File]::WriteAllBytes($Output, $stream.ToArray())
            if ((Get-FileHash -LiteralPath $Output -Algorithm SHA256).Hash -ne $Entry.target) {
                throw 'Zielprüfsumme stimmt nicht.'
            }
        } finally { $stream.Dispose() }
    } finally { $reader.Dispose() }
}

function Assert-ModernPayload([string]$Root, $Hashes) {
    foreach ($file in $ModernFiles) {
        $path = Join-Path $Root $file
        Assert-PlainPath $path
        if (![IO.File]::Exists($path)) { throw "Spieldatei fehlt. $file" }
        if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $Hashes[$file]) {
            throw "Prüfsumme stimmt nicht. $file"
        }
    }
}

function Get-ModernDefaultSettings {
    @{
        Source = ''
        Profile = 'Modern Hoch'
        Resolution = '1920x1080'
        DisplayMode = 'Rahmenlos'
        VSync = 'An'
        SkipIntro = $true
        Quality = 'Custom'
        TextureQuality = 100
        AnisotropicLevel = 16
        BloomResolution = 512
        ShadowBufferExpanded = $true
        Shadows3D = $true
        Shadows2D = $true
        TerrainLighting = $true
        SoftWater = $true
        HeatEffects = $true
        DynamicLOD = $false
        ParticleCapPct = 66
        ZoomScalePct = 150
        ClipDistancePct = 150
        ScrollFactor = 50
        ScrollFinePct = 100
        FovPct = 100
        FreeCamera = $false
        PacerMode = 'Original'
        Diagnose = $false
    }
}

function Get-ModernProfilePreset([string]$Name) {
    switch ($Name) {
        'Original (Klassisch)' {
            @{
                Profile = 'Original (Klassisch)'
                DisplayMode = 'Vollbild'
                VSync = 'Standard'
                Quality = 'High'
                TextureQuality = 100
                AnisotropicLevel = 0
                BloomResolution = 256
                ShadowBufferExpanded = $false
                Shadows3D = $true
                Shadows2D = $true
                TerrainLighting = $true
                SoftWater = $true
                HeatEffects = $true
                DynamicLOD = $true
                ParticleCapPct = 31
                ZoomScalePct = 100
                ClipDistancePct = 100
                ScrollFactor = 50
                ScrollFinePct = 100
                FovPct = 0
                FreeCamera = $false
                PacerMode = 'Original'
            }
        }
        'Modern Ausgewogen' {
            @{
                Profile = 'Modern Ausgewogen'
                DisplayMode = 'Rahmenlos'
                VSync = 'An'
                Quality = 'Custom'
                TextureQuality = 100
                AnisotropicLevel = 8
                BloomResolution = 512
                ShadowBufferExpanded = $true
                Shadows3D = $true
                Shadows2D = $true
                TerrainLighting = $true
                SoftWater = $true
                HeatEffects = $true
                DynamicLOD = $false
                ParticleCapPct = 50
                ZoomScalePct = 125
                ClipDistancePct = 125
                ScrollFactor = 50
                ScrollFinePct = 115
                FovPct = 100
                FreeCamera = $true
                PacerMode = 'Original'
            }
        }
        'Modern Ultra' {
            @{
                Profile = 'Modern Ultra'
                DisplayMode = 'Rahmenlos'
                VSync = 'An'
                Quality = 'Custom'
                TextureQuality = 100
                AnisotropicLevel = 16
                BloomResolution = 1024
                ShadowBufferExpanded = $true
                Shadows3D = $true
                Shadows2D = $true
                TerrainLighting = $true
                SoftWater = $true
                HeatEffects = $true
                DynamicLOD = $false
                ParticleCapPct = 100
                ZoomScalePct = 175
                ClipDistancePct = 200
                ScrollFactor = 75
                ScrollFinePct = 100
                FovPct = 105
                FreeCamera = $true
                PacerMode = 'Original'
            }
        }
        'Große Schlachten' {
            @{
                Profile = 'Große Schlachten'
                DisplayMode = 'Rahmenlos'
                VSync = 'Aus'
                Quality = 'Custom'
                TextureQuality = 100
                AnisotropicLevel = 8
                BloomResolution = 512
                ShadowBufferExpanded = $true
                Shadows3D = $true
                Shadows2D = $true
                TerrainLighting = $true
                SoftWater = $true
                HeatEffects = $false
                DynamicLOD = $true
                ParticleCapPct = 31
                ZoomScalePct = 175
                ClipDistancePct = 175
                ScrollFactor = 75
                ScrollFinePct = 100
                FovPct = 105
                FreeCamera = $true
                PacerMode = 'Original'
            }
        }
        default {
            @{
                Profile = 'Modern Hoch'
                DisplayMode = 'Rahmenlos'
                VSync = 'An'
                Quality = 'Custom'
                TextureQuality = 100
                AnisotropicLevel = 16
                BloomResolution = 512
                ShadowBufferExpanded = $true
                Shadows3D = $true
                Shadows2D = $true
                TerrainLighting = $true
                SoftWater = $true
                HeatEffects = $true
                DynamicLOD = $false
                ParticleCapPct = 66
                ZoomScalePct = 150
                ClipDistancePct = 150
                ScrollFactor = 50
                ScrollFinePct = 100
                FovPct = 100
                FreeCamera = $true
                PacerMode = 'Original'
            }
        }
    }
}

function Get-ModernSettingValue($Container, [string]$Key) {
    if ($null -eq $Container) { return $null }
    if ($Container -is [System.Collections.IDictionary]) {
        if ($Container.Contains($Key)) { return $Container[$Key] }
        return $null
    }
    $prop = $Container.PSObject.Properties[$Key]
    if ($prop) { return $prop.Value }
    return $null
}

function Get-ModernSkipIntro($Settings) {
    $value = Get-ModernSettingValue $Settings 'SkipIntro'
    if ($value -is [bool]) { return $value }
    return $true
}

function Merge-ModernSettings($Saved) {
    $merged = Get-ModernDefaultSettings
    if ($null -eq $Saved) { return $merged }
    foreach ($key in @($merged.Keys)) {
        if ($key -eq 'SkipIntro') { continue }
        $val = Get-ModernSettingValue $Saved $key
        if ($null -ne $val) { $merged[$key] = $val }
    }
    $merged.SkipIntro = Get-ModernSkipIntro $Saved
    # Migrate legacy keys from 0.10 / 0.30-Codex / 0.30-Gemini settings if present.
    if ($null -eq (Get-ModernSettingValue $Saved 'DisplayMode')) {
        $win = Get-ModernSettingValue $Saved 'Window'
        if ($win -is [bool]) { $merged.DisplayMode = if ($win) { 'Fenster' } else { 'Vollbild' } }
    }
    if ($null -eq (Get-ModernSettingValue $Saved 'ScrollFactor')) {
        $codexScroll = Get-ModernSettingValue $Saved 'Scroll'
        if ($codexScroll -in @(25, 50, 75)) { $merged.ScrollFactor = [int]$codexScroll }
    }
    if ($null -eq (Get-ModernSettingValue $Saved 'PacerMode')) {
        $oldPacer = Get-ModernSettingValue $Saved 'PrecisionPacer'
        if ($oldPacer -eq $true) { $merged.PacerMode = 'CpuSchonend' }
    }
    if ($merged.PacerMode -notin @('Original', 'CpuSchonend', 'ExperimentellQpc30')) {
        $merged.PacerMode = 'Original'
    }
    $merged
}

function Get-ModernLaunchEnvironment($Settings) {
    $af = [int]$Settings.AnisotropicLevel
    $envMap = @{}
    $envMap['BFME_MODERN_SKIP_INTRO'] = if ($Settings.SkipIntro) { '1' } else { $null }
    $envMap['BFME_MODERN_AF'] = if ($af -ge 4) { [string]$af } else { $null }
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
    $envMap['BFME_MODERN_SCROLL_MULT'] = if ([int]$Settings.ScrollFinePct -ne 100) { [string][int]$Settings.ScrollFinePct } else { $null }
    $envMap['BFME_MODERN_FREECAM'] = if ($Settings.FreeCamera) { '1' } else { $null }
    $envMap['BFME_MODERN_PACER'] = switch ($Settings.PacerMode) {
        'CpuSchonend'        { '1' }
        'ExperimentellQpc30' { '2' }
        default              { $null }
    }
    $useWindowFlag = ($Settings.DisplayMode -eq 'Fenster' -or $Settings.DisplayMode -eq 'Rahmenlos')
    @{ Environment = $envMap; UseWindowArg = $useWindowFlag }
}

function Format-ModernOptionsIni([string]$ExistingContent, $Settings) {
    if ($Settings.Resolution -notmatch '^([1-9][0-9]{2,3})x([1-9][0-9]{2,3})$') { throw 'Ungültige Auflösung.' }
    if ($Settings.Quality -notin @('Low', 'Medium', 'High', 'UltraHigh', 'Custom')) { throw 'Ungültiges Grafikprofil.' }
    $content = if ($null -ne $ExistingContent) { $ExistingContent } else { '' }
    $idealLod = if ($Settings.Quality -eq 'Custom') { 'Custom' } else { $Settings.Quality }
    $values = [ordered]@{
        Resolution         = ($Settings.Resolution -replace 'x', ' ')
        StaticGameLOD      = $Settings.Quality
        IdealStaticGameLOD = $idealLod
    }
    if ([int]$Settings.ScrollFactor -in @(25, 50, 75)) {
        $values['ScrollFactor'] = [string][int]$Settings.ScrollFactor
    }
    if ($Settings.Quality -eq 'Custom') {
        $yn = { param($b) if ($b) { 'yes' } else { 'no' } }
        $texPct = [int]$Settings.TextureQuality
        if ($texPct -lt 0) { $texPct = 0 }
        if ($texPct -gt 100) { $texPct = 100 }
        $partPct = [int]$Settings.ParticleCapPct
        if ($partPct -lt 0) { $partPct = 0 }
        if ($partPct -gt 100) { $partPct = 100 }
        # Verified in BfmeConv1148.cpp: TextureReduction=100 -> reduction level 0 (full native textures);
        # MaxParticleCount=0..100 slider -> val*29 + 100 particles (31->999, 50->1550, 66->2014, 100->3000).
        $values['TextureReduction']            = [string]$texPct
        $values['MaxParticleCount']            = [string]$partPct
        $values['AnisotropicTextureFiltering'] = (& $yn ([int]$Settings.AnisotropicLevel -ge 2))
        $values['3DShadows']                   = (& $yn $Settings.Shadows3D)
        $values['2DShadows']                   = (& $yn $Settings.Shadows2D)
        $values['TerrainLighting']             = (& $yn $Settings.TerrainLighting)
        $values['SmoothWaterBorder']           = (& $yn $Settings.SoftWater)
        $values['HeatEffects']                 = (& $yn $Settings.HeatEffects)
        $values['DynamicLOD']                  = (& $yn $Settings.DynamicLOD)
        $values['ExtraAnimations']             = 'yes'
        $values['ShowProps']                   = 'yes'
        $values['UsePixelShader']              = 'yes'
    }
    foreach ($name in $values.Keys) {
        $content = [regex]::Replace($content, '(?im)^[ \t]*' + [regex]::Escape($name) + '[ \t]*=[^\r\n]*(?:\r?\n|$)', '')
        $content = $content.TrimEnd("`r", "`n")
        if ($content.Length -gt 0) { $content += "`r`n" }
        $content += "$name = $($values[$name])`r`n"
    }
    $content
}

function Set-ModernOptionsFile([string]$Path, $Settings) {
    Assert-PlainPath $Path
    $encoding = [Text.Encoding]::GetEncoding(28591)
    $existing = if ([IO.File]::Exists($Path)) { $encoding.GetString([IO.File]::ReadAllBytes($Path)) } else { '' }
    $content = Format-ModernOptionsIni $existing $Settings
    $temp = $Path + '.' + [Guid]::NewGuid().ToString('N')
    try {
        [IO.File]::WriteAllBytes($temp, $encoding.GetBytes($content))
        if ([IO.File]::Exists($Path)) { [IO.File]::Replace($temp, $Path, $temp + '.previous') }
        else { [IO.File]::Move($temp, $Path) }
    } finally {
        if ([IO.File]::Exists($temp)) { [IO.File]::Delete($temp) }
        if ([IO.File]::Exists($temp + '.previous')) { [IO.File]::Delete($temp + '.previous') }
    }
}

function Import-ModernProfile([string]$Source, [string]$Target) {
    Assert-PlainPath $Source
    Assert-PlainPath $Target
    if ([IO.Path]::GetFullPath($Source) -eq [IO.Path]::GetFullPath($Target)) {
        throw 'Bitte ein anderes Profil als Ziel auswählen.'
    }
    New-Item -ItemType Directory -Path $Target -Force | Out-Null
    $copiedOptions = $false
    $copiedSaves = 0
    $skippedSaves = 0
    $options = Join-Path $Source 'Options.ini'
    $destOptions = Join-Path $Target 'Options.ini'
    Assert-PlainPath $options
    Assert-PlainPath $destOptions
    if ([IO.File]::Exists($options) -and ![IO.File]::Exists($destOptions)) {
        [IO.File]::Copy($options, $destOptions)
        $copiedOptions = $true
    }
    $save = Join-Path $Source 'Save'
    $destSave = Join-Path $Target 'Save'
    Assert-PlainPath $save
    Assert-PlainPath $destSave
    if ([IO.Directory]::Exists($save)) {
        $files = @(Get-PlainTree $save | Where-Object { !$_.PSIsContainer })
        foreach ($file in $files) {
            $rel = $file.FullName.Substring($save.Length + 1)
            $destPath = Join-Path $destSave $rel
            Assert-PlainPath $destPath
            if (![IO.File]::Exists($destPath)) {
                New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($destPath)) -Force | Out-Null
                [IO.File]::Copy($file.FullName, $destPath)
                $copiedSaves++
            } else {
                $skippedSaves++
            }
        }
    }
    @{ CopiedOptions=$copiedOptions; CopiedSaves=$copiedSaves; SkippedSaves=$skippedSaves }
}

function Get-ModernDiagnosticIdentity([string]$Package, [string]$Game) {
    $expected = (Get-ModernPayload $Package)['lotrbfme.exe']
    $path = Join-Path $Game 'lotrbfme.exe'
    Assert-PlainPath $path
    $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
    if ($actual -ne $expected) {
        throw 'Zum Schutz des Spielprofils wird die EXE dieses Pakets benötigt. Bitte diesen Paketordner über Update installieren auswählen oder den Launcher des installierten Pakets öffnen.'
    }
    Assert-ModernPayload $Game (Get-ModernPayload $Package)
    @{ ExeSha256=$actual; ErwarteteExeSha256=$expected }
}

function Get-OriginalPlusSource([string]$Source) {
    $exe = Join-Path $Source 'lotrbfme.exe'
    Assert-PlainPath $exe
    if (![IO.File]::Exists($exe)) { throw 'lotrbfme.exe fehlt. Bitte den vollständigen Spielordner auswählen.' }
    $hash = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
    if ([IO.File]::Exists((Join-Path $Source 'game.dat')) -and
        ![IO.File]::Exists((Join-Path $Source '_patch103.big')) -and
        [IO.File]::Exists((Join-Path $Source 'ini.big'))) {
        $level = '1.00 oder unbekannt'
        foreach ($v in @('101','102')) {
            if ([IO.File]::Exists((Join-Path $Source "_patch$v.big"))) { $level = "Hinweis auf 1.0$($v.Substring(2))" }
        }
        throw "Patch 1.03 fehlt ($level). Bei deutscher Anthologie offiziellen deutschen EA-Patch 1.03 installieren, dann erneut auswählen."
    }
    if ($hash -eq 'AE1BDD0EA74255C05F42402D2C9A415B65831CAB9BFBC2277A28A77BC0088AB5') {
        $dat = Join-Path $Source 'game.dat'
        Assert-PlainPath $dat
        if (![IO.File]::Exists($dat) -or (Get-FileHash -LiteralPath $dat -Algorithm SHA256).Hash -ne '8BBE244A0026BFD177113E0A55EC9A8D0B5FA80FF2473BF50ECF0052442D262E') {
            throw 'Deutsche Startdatei erkannt. game.dat fehlt oder ist unbekannt. Originalinstallation und offiziellen deutschen Patchstand 1.03 prüfen.'
        }
        $apt = Join-Path $Source 'apt/options.big'
        Assert-PlainPath $apt
        if (![IO.File]::Exists($apt) -or (Get-FileHash -LiteralPath $apt -Algorithm SHA256).Hash -ne '3FCE60754B4C15A9E28255D8E7606D1C053AB73CBAE8981C8D491413665B3485') {
            throw 'Deutsche Installation unvollständig oder verändert. apt\options.big aus der Originalinstallation erforderlich.'
        }
        $required = @{
            'ini.big' = 'f5220a9357c467d5ed8499dc9140d2d995e487abd8ba08216dba7496782e8156'
            '_patch103.big' = 'd106176a3dc369328a7e2fb93d5efab288878292567a38e3c6cc73e7e7618863'
            '_germanpatch103.big' = 'ebcefc8d04610798a8dbf7d8fbfea48327388b75d3deecdeeee04d728127c229'
        }
        foreach ($name in $required.Keys) {
            $path = Join-Path $Source $name
            Assert-PlainPath $path
            if (![IO.File]::Exists($path) -or (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $required[$name]) {
                throw "Deutsche DVD erkannt. $name fehlt oder weicht ab. Bitte den offiziellen deutschen EA-Patch 1.03 im Original installieren und erneut auswählen."
            }
        }
        return 'Retail-DE'
    }
    if ($hash -eq 'C1A907C44B84DF129C1F18DC7365EA25BA438F9B8F39A374B86ED852936FF0A9') { return 'Workshop 1.03' }
    return 'Andere'
}

function Install-ModernCopy([string]$Source, [string]$Root, [string]$Package, [string]$AptSource, [string]$EngineSource) {
    $game = Join-Path $Root 'Spiel'
    Assert-PlainPath $game
    if (Test-Path -LiteralPath $game) { throw 'Ein Spielordner ist bereits vorhanden.' }
    $source = (Resolve-Path -LiteralPath $Source).ProviderPath
    $Root = [IO.Path]::GetFullPath($Root)
    $separator = [IO.Path]::DirectorySeparatorChar
    $sourcePrefix = $source.TrimEnd($separator) + $separator
    if ($Root.Equals($source.TrimEnd($separator), [StringComparison]::OrdinalIgnoreCase) -or
        $Root.StartsWith($sourcePrefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Installationsordner muss außerhalb der Quelle liegen.'
    }
    $null = @(Get-PlainTree $source)
    $entries = Get-UnifiedPayload $Package
    $sourceExe = Join-Path $source 'lotrbfme.exe'
    $sourceApt = Join-Path $source 'apt/options.big'
    $retail = (Get-OriginalPlusSource $source) -eq 'Retail-DE'
    if ($retail) {
        if (!$EngineSource) { throw 'Deutsche Retail-Daten erkannt. Separate eigene Workshop 1.03 lotrbfme.exe als Delta-Basis erforderlich.' }
        $sourceExe = $EngineSource
    } elseif ($EngineSource) { throw 'Eine separate Engine ist nur für die geprüfte Retail-Installation erlaubt.' }
    $selectedExe = Select-UnifiedBase $sourceExe $entries['lotrbfme.exe'] 'lotrbfme.exe'
    if ($retail -and $selectedExe.source -ne 'c1a907c44b84df129c1f18dc7365ea25ba438f9b8f39a374b86ed852936ff0a9') {
        throw 'Als separate Basis ist ausschließlich die Workshop-1.03-EXE zulässig.'
    }
    if ($AptSource -and ![IO.File]::Exists($sourceApt)) { $sourceApt = $AptSource }
    $selectedApt = Select-UnifiedBase $sourceApt $entries['apt/options.big'] 'apt/options.big'
    if ($selectedExe.source -ne $entries['lotrbfme.exe'].source -and
        ![IO.File]::Exists((Join-Path $source 'game.dat'))) {
        throw 'Bitte den vollständigen Modern-Spielordner mit game.dat wählen. Ein Rückfall- oder Paketordner genügt nicht.'
    }
    $basis = Join-Path $Root 'Basis'
    $basisStage = Join-Path $Root ('Basis-Stage-' + [Guid]::NewGuid().ToString('N'))
    $stage = Join-Path $Root ('Import-' + [Guid]::NewGuid().ToString('N'))
    try {
        Assert-PlainPath $basis
        New-Item -ItemType Directory -Path (Join-Path $basisStage 'apt') -Force | Out-Null
        Copy-Item -LiteralPath $sourceExe -Destination (Join-Path $basisStage 'lotrbfme.exe')
        Copy-Item -LiteralPath $sourceApt -Destination (Join-Path $basisStage 'apt/options.big')
        $sourceHashes = @{ 'lotrbfme.exe' = $selectedExe.source; 'apt/options.big' = $selectedApt.source }
        Assert-ModernPayload $basisStage $sourceHashes
        Copy-Item -LiteralPath $source -Destination $stage -Recurse
        if (![IO.File]::Exists((Join-Path $stage 'apt/options.big'))) {
            New-Item -ItemType Directory -Path (Join-Path $stage 'apt') -Force | Out-Null
            Copy-Item -LiteralPath (Join-Path $basisStage 'apt/options.big') -Destination (Join-Path $stage 'apt/options.big')
        }
        if ($retail) {
            if ((Get-OriginalPlusSource $stage) -ne 'Retail-DE') { throw 'Kopie der Retail-Daten verändert.' }
            [IO.File]::Copy((Join-Path $basisStage 'lotrbfme.exe'), (Join-Path $stage 'lotrbfme.exe'), $true)
        }
        Assert-ModernPayload $stage $sourceHashes
        [IO.File]::WriteAllText((Join-Path $stage '.bfme-modern-managed'), $ModernManagedMarker)
        if ([IO.Directory]::Exists($basis)) {
            foreach ($file in $ModernFiles) {
                $basisFile = Join-Path $basis $file
                Assert-PlainPath $basisFile
                $null = Select-UnifiedBase $basisFile $entries[$file] $file
            }
            Remove-Item -LiteralPath $basisStage -Recurse -Force
        } else {
            [IO.Directory]::Move($basisStage, $basis)
        }
        [IO.Directory]::Move($stage, $game)
    } catch {
        if ([IO.Directory]::Exists($stage)) { Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue }
        if ([IO.Directory]::Exists($basisStage)) { Remove-Item -LiteralPath $basisStage -Recurse -Force -ErrorAction SilentlyContinue }
        throw
    }
}

function Assert-ManagedGame([string]$Game) {
    $marker = Join-Path $Game '.bfme-modern-managed'
    Assert-PlainPath $marker
    if (![IO.File]::Exists($marker) -or ([IO.File]::ReadAllText($marker) -cne $ModernManagedMarker)) {
        throw 'Der Ordner wurde nicht von Original Plus 1.0 eingerichtet.'
    }
}

function Assert-ModernBackup([string]$backup) {
    Assert-PlainPath $backup
    if (![IO.Directory]::Exists($backup)) { return }
    $entries = @(Get-PlainTree $backup)
    if (@($entries | Where-Object { $_.FullName.Substring($backup.Length + 1).Replace('\', '/') -notin @('apt', 'apt/options.big', 'lotrbfme.exe') }).Count) {
        throw 'Der Rückfallordner enthält fremde Dateien.'
    }
}

function Remove-ModernBackupDirectory([string]$backup) {
    Assert-ModernBackup $backup
    if (![IO.Directory]::Exists($backup)) { return }
    foreach ($file in $ModernFiles) { $path = Join-Path $backup $file; if ([IO.File]::Exists($path)) { [IO.File]::Delete($path) } }
    if ([IO.Directory]::Exists((Join-Path $backup 'apt'))) { [IO.Directory]::Delete((Join-Path $backup 'apt')) }
    [IO.Directory]::Delete($backup)
}

function Remove-ModernBackup([string]$Root) {
    Remove-ModernBackupDirectory (Join-Path $Root 'Rueckfall')
}

function Restore-ModernPayload([string]$Root, [string]$Backup) {
    $game = Join-Path $Root 'Spiel'
    foreach ($file in $ModernFiles) {
        Assert-PlainPath (Join-Path $Backup $file)
        Assert-PlainPath (Join-Path $game $file)
        Copy-Item -LiteralPath (Join-Path $Backup $file) -Destination (Join-Path $game $file) -Force
    }
}

function Save-ModernPayload([string]$Game, [string]$Destination) {
    New-Item -ItemType Directory -Path (Join-Path $Destination 'apt') -Force | Out-Null
    foreach ($file in $ModernFiles) {
        $path = Join-Path $Game $file
        Assert-PlainPath $path
        Copy-Item -LiteralPath $path -Destination (Join-Path $Destination $file)
    }
}

function Restore-ModernRollback([string]$Root) {
    $game = Join-Path $Root 'Spiel'
    $backup = Join-Path $Root 'Rueckfall'
    $metadata = Join-Path $Root 'Spielstand.json'
    Assert-ManagedGame $game
    Assert-ModernBackup $backup
    if (![IO.Directory]::Exists($backup)) { throw 'Keine Rückfallsicherung vorhanden.' }
    $restoredHashes = @{}
    foreach ($file in $ModernFiles) {
        $path = Join-Path $backup $file
        if (![IO.File]::Exists($path)) { throw "Rückfallsicherung unvollständig. $file" }
        $restoredHashes[$file] = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    $pending = Join-Path $Root ('Wiederherstellungs-Sicherung-' + [Guid]::NewGuid().ToString('N'))
    $payloadStarted = $false
    try {
        Save-ModernPayload $game $pending
        $payloadStarted = $true
        Restore-ModernPayload $Root $backup
        Assert-ModernPayload $game $restoredHashes
        Write-ModernJson $metadata $restoredHashes
    } catch {
        if ($payloadStarted) { Restore-ModernPayload $Root $pending }
        Remove-ModernBackupDirectory $pending
        throw
    }
    try {
        Remove-ModernBackupDirectory $pending
        Remove-ModernBackup $Root
    } catch {
        Write-Warning 'Wiederherstellung abgeschlossen. Eine Sicherung konnte nicht entfernt werden.'
    }
}

function Update-ModernPayload([string]$Package, [string]$Root, [switch]$Repair) {
    $entries = Get-UnifiedPayload $Package
    $hashes = @{}
    $game = Join-Path $Root 'Spiel'
    $basis = Join-Path $Root 'Basis'
    $backup = Join-Path $Root 'Rueckfall'
    $metadata = Join-Path $Root 'Spielstand.json'
    Assert-ManagedGame $game
    $null = @(Get-PlainTree $game)
    if (!$Repair -and (Test-Path -LiteralPath $metadata)) { Assert-ModernPayload $game (Read-ModernHashes $Root) }
    $staging = Join-Path $Root ('Patch-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path (Join-Path $staging 'apt') -Force | Out-Null
    try {
        foreach ($file in $ModernFiles) {
            $entry = Select-UnifiedBase (Join-Path $basis $file) $entries[$file] $file
            Expand-UnifiedPatch (Join-Path $basis $file) (Join-Path $Package $entry.patch) (Join-Path $staging $file) $entry
            $hashes[$file] = $entry.target
        }
        if ($Repair) {
            # Never promote a damaged pair to a trusted rollback.
            $snapshot = Join-Path $Root ('Reparatur-' + [Guid]::NewGuid().ToString('N'))
            New-Item -ItemType Directory -Path (Join-Path $snapshot 'apt') -Force | Out-Null
            $changed = @()
            try {
                foreach ($file in $ModernFiles) {
                    $dest = Join-Path $game $file
                    Assert-PlainPath $dest
                    if ([IO.File]::Exists($dest)) { [IO.File]::Copy($dest,(Join-Path $snapshot $file)) }
                    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dest)) | Out-Null
                    $changed += $file
                    [IO.File]::Copy((Join-Path $staging $file),$dest,$true)
                }
                Assert-ModernPayload $game $hashes
                Write-ModernJson $metadata $hashes
            } catch {
                foreach ($file in $changed) {
                    $old = Join-Path $snapshot $file
                    $dest = Join-Path $game $file
                    if ([IO.File]::Exists($old)) { [IO.File]::Copy($old,$dest,$true) }
                    else { [IO.File]::Delete($dest) }
                }
                throw
            }
            Remove-ModernBackupDirectory $snapshot
            return
        }
        Assert-ModernBackup $backup
        $pending = Join-Path $Root ('Update-Sicherung-' + [Guid]::NewGuid().ToString('N'))
        $previous = Join-Path $Root ('Voriger-Rueckfall-' + [Guid]::NewGuid().ToString('N'))
        $payloadStarted = $false
        $backupPromoted = $false
        try {
            Save-ModernPayload $game $pending
            if ([IO.Directory]::Exists($backup)) { [IO.Directory]::Move($backup, $previous) }
            $payloadStarted = $true
            Restore-ModernPayload $Root $staging
            Assert-ModernPayload $game $hashes
            [IO.Directory]::Move($pending, $backup)
            $backupPromoted = $true
            Write-ModernJson $metadata $hashes
        } catch {
            if ($payloadStarted) {
                $recovery = if ($backupPromoted) { $backup } else { $pending }
                Restore-ModernPayload $Root $recovery
                Remove-ModernBackupDirectory $recovery
            } else {
                Remove-ModernBackupDirectory $pending
            }
            if ([IO.Directory]::Exists($previous)) { [IO.Directory]::Move($previous, $backup) }
            throw
        }
        try { Remove-ModernBackupDirectory $previous }
        catch { Write-Warning "Alte Rückfallsicherung konnte nicht entfernt werden. $previous" }
    } finally {
        foreach ($file in $ModernFiles) {
            $p = Join-Path $staging $file
            if ([IO.File]::Exists($p)) { [IO.File]::Delete($p) }
        }
        if ([IO.Directory]::Exists((Join-Path $staging 'apt'))) { [IO.Directory]::Delete((Join-Path $staging 'apt')) }
        if ([IO.Directory]::Exists($staging)) { [IO.Directory]::Delete($staging) }
    }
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
        Where-Object { $_.Name -match '^(Diagnose|Assets)-[0-9a-f]{32}\.json$' -and !($_.Attributes -band [IO.FileAttributes]::ReparsePoint) } |
        Sort-Object LastWriteTimeUtc, Name -Descending
}

function Remove-OldModernReports([string]$Folder) {
    foreach ($item in @(Get-ModernReports $Folder | Select-Object -Skip 5)) {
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

function Find-OriginalPlusGame {
    foreach ($key in @('HKLM:\SOFTWARE\WOW6432Node\Electronic Arts\EA Games\The Battle for Middle-earth','HKLM:\SOFTWARE\Electronic Arts\EA Games\The Battle for Middle-earth')) {
        $path = Get-ItemPropertyValue -LiteralPath $key -Name 'InstallPath' -ErrorAction SilentlyContinue
        if ($path -and [IO.File]::Exists((Join-Path $path 'lotrbfme.exe'))) { return $path }
    }
    foreach ($base in @(${env:ProgramFiles(x86)}, $env:ProgramFiles)) {
        if (!$base) { continue }
        foreach ($leaf in @('Die Schlacht um Mittelerde(tm)','The Battle for Middle-earth (tm)')) {
            $folder = Join-Path $base "EA GAMES\$leaf"
            if ([IO.File]::Exists((Join-Path $folder 'lotrbfme.exe'))) { return $folder }
        }
    }
    return ''
}

function Disable-OriginalPlus([string]$Root) {
    $game = Join-Path $Root 'Spiel'
    Assert-ManagedGame $game
    $archive = Join-Path $Root ('Deinstalliert-' + [Guid]::NewGuid().ToString('N'))
    [IO.Directory]::CreateDirectory($archive) | Out-Null
    $moved = @()
    try {
        foreach ($leaf in @('Spiel','Basis','Rueckfall','Spielstand.json')) {
            $path = Join-Path $Root $leaf
            Assert-PlainPath $path
            if (Test-Path -LiteralPath $path) {
                Move-Item -LiteralPath $path -Destination (Join-Path $archive $leaf)
                $moved += $leaf
            }
        }
    } catch {
        foreach ($leaf in $moved) { Move-Item -LiteralPath (Join-Path $archive $leaf) -Destination (Join-Path $Root $leaf) }
        throw
    }
    return $archive
}

function Get-PlusInventory {
    $parent = Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern'
    function Row($path,$version,$kind,$note,$hash='') {
        $size = try {
            if ([IO.Directory]::Exists($path)) { Get-ModernTreeSizeBytes $path }
            else { (Get-Item -LiteralPath $path).Length }
        } catch { -1 }
        [pscustomobject]@{Version=$version; Kategorie=$kind; Bytes=$size; Pfad=$path; Empfehlung=$note; Hash=$hash}
    }
    foreach ($base in @($parent,$env:APPDATA,(Join-Path $env:USERPROFILE 'Downloads'))) {
        if (![IO.Directory]::Exists($base)) { continue }
        Assert-PlainPath $base
        foreach ($item in Get-ChildItem -LiteralPath $base -Force) {
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
            $v = $item.Name
            if ($v -match 'Android|Original-Plus|BFME-Original-1') { continue }
            if ($base -eq $parent -and $item.PSIsContainer -and $v -match '^(Launcher-|0\.[0-9]|BFME-Modern)') {
                Row $item.FullName $v 'Spiel/Launcher' 'Behalten (Vergleich oder Delta-Basis)'
                try { Assert-PlainPath $item.FullName } catch { continue }
                foreach ($child in Get-ChildItem -LiteralPath $item.FullName -Directory) {
                    if ($child.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
                    if ($child.Name -match '^(Rueckfall|Basis|Patch-|Import-|Build-|Update-Sicherung-)') {
                        Row $child.FullName $v 'Sicherung/Build' 'Behalten (Reparatur oder Rückfall)'
                    }
                    if ($child.Name -eq 'Diagnosen') {
                        Row $child.FullName $v 'Diagnoseordner' 'Behalten (Rohdaten)'
                        foreach ($file in Get-ModernReports $child.FullName) {
                            if ($file.Name -notmatch '^Diagnose-' -or $file.Length -gt 4MB) { continue }
                            try {
                                $report = Get-Content -LiteralPath $file.FullName -Raw | ConvertFrom-Json
                                if ($null -eq $report.Exitcode -or !$report.Version -or !$report.DiagnoseEXE) { continue }
                                Row $file.FullName $v 'Startbericht' 'Nach Sicherung entfernbar (keine Spielabhängigkeit)' (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
                            } catch { continue }
                        }
                    }
                }
            } elseif ($base -eq $env:APPDATA -and $v -match '^BFME-(Modern|Codex|Gemini)') {
                Row $item.FullName $v 'Profil' 'Behalten (Spielstände und Optionen)'
            } elseif (!$item.PSIsContainer -and $v -match '^bfme[-_].*\.zip$') {
                Row $item.FullName $v 'Paket' 'Archivieren (Neuinstallation)'
            }
        }
    }
}

function Backup-PlusReport($Row) {
    $path = $Row.Pfad
    $folder = Split-Path -Parent $path
    $launcher = Split-Path -Parent $folder
    $parent = Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern'
    if (!$Row.Hash -or (Split-Path -Parent $launcher) -ne $parent -or
        (Split-Path -Leaf $launcher) -notmatch '^Launcher-(0\.[0-9]|Codex|Gemini)' -or
        (Split-Path -Leaf $folder) -ne 'Diagnosen' -or
        (Split-Path -Leaf $path) -notmatch '^Diagnose-[0-9a-f]{32}\.json$') { throw 'Geschützter Fund.' }
    Assert-PlainPath $path
    $dest = Join-Path $parent ('Bericht-Archiv-' + [Guid]::NewGuid().ToString('N'))
    [IO.Directory]::CreateDirectory($dest) | Out-Null
    $backup = Join-Path $dest (Split-Path -Leaf $path)
    [IO.File]::Copy($path,$backup)
    if ((Get-FileHash -LiteralPath $backup -Algorithm SHA256).Hash -ne $Row.Hash -or
        (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $Row.Hash) { throw 'Bericht geändert. Bitte erneut scannen.' }
    Assert-PlainPath $path
    [IO.File]::Delete($path)
    return $dest
}

# Retail uses the registered AppData leaf, never the native profile hook.
function Get-DvdProfile {
    $key = 'HKLM:\SOFTWARE\WOW6432Node\Electronic Arts\EA Games\The Battle for Middle-earth'
    if (![Environment]::Is64BitProcess) { $key = $key.Replace('WOW6432Node\','') }
    $leaf = $null
    if (Test-Path -LiteralPath $key) { $leaf = Get-ItemProperty -LiteralPath $key | Select-Object -ExpandProperty UserDataLeafName -ErrorAction SilentlyContinue }
    if (!$leaf) { $leaf = 'Meine Die Schlacht um Mittelerde-Dateien' }
    if ($leaf -notin @('Meine Die Schlacht um Mittelerde-Dateien','My Battle for Middle-earth Files')) {
        throw 'Unbekannter DVD-Profilname. Keine Einstellungen geändert.'
    }
    $folder = Join-Path $env:APPDATA $leaf
    Assert-PlainPath $folder
    return $folder
}

function Get-DvdLaunch([string]$Source) {
    $folder = (Resolve-Path -LiteralPath $Source).ProviderPath
    if ((Get-OriginalPlusSource $folder) -ne 'Retail-DE') { throw 'Deutsche DVD 1.03 erforderlich.' }
    return @{ FilePath=(Join-Path $folder 'lotrbfme.exe'); WorkingDirectory=$folder; PassThru=$true }
}

function Set-DvdOptions([string]$Root,[string]$Profile,$Settings) {
    $file = Join-Path $Profile 'Options.ini'
    $backup = Join-Path $Root 'DVD-Original'
    Assert-PlainPath $file
    Assert-PlainPath $backup
    $existed = [IO.File]::Exists($file)
    if ($existed) {
        $raw = [IO.File]::ReadAllBytes($file)
        if ($raw -contains 0 -or ($raw.Length -ge 3 -and $raw[0] -eq 239 -and $raw[1] -eq 187 -and $raw[2] -eq 191)) {
            throw 'Unbekanntes Options.ini-Format. Datei bleibt unverändert.'
        }
    }
    if (![IO.Directory]::Exists($backup)) {
        $stage = Join-Path $Root ('DVD-' + [Guid]::NewGuid().ToString('N'))
        [IO.Directory]::CreateDirectory($stage) | Out-Null
        $hash = 'missing'
        if ($existed) {
            $copy = Join-Path $stage 'Options.ini'
            [IO.File]::Copy($file,$copy)
            $hash = (Get-FileHash -LiteralPath $copy -Algorithm SHA256).Hash
        }
        Write-ModernJson (Join-Path $stage 'Original.json') @{Profile=$Profile; Hash=$hash}
        [IO.Directory]::Move($stage,$backup)
    }
    $null = Get-DvdBackup $Root $Profile
    [IO.Directory]::CreateDirectory($Profile) | Out-Null
    Set-ModernOptionsFile $file $Settings
}

function Get-DvdBackup([string]$Root,[string]$Profile) {
    $backup = Join-Path $Root 'DVD-Original'
    $state = Join-Path $backup 'Original.json'
    Assert-PlainPath $state
    $info = Get-Content -LiteralPath $state -Raw | ConvertFrom-Json
    if ($info.Profile -ne $Profile) { throw 'Die Sicherung gehört zu einem anderen Profil.' }
    if ($info.Hash -ne 'missing') {
        $copy = Join-Path $backup 'Options.ini'
        Assert-PlainPath $copy
        if ((Get-FileHash -LiteralPath $copy -Algorithm SHA256).Hash -ne $info.Hash) { throw 'DVD-Sicherung beschädigt.' }
        return $copy
    }
}

function Restore-DvdOptions([string]$Root,[string]$Profile) {
    $copy = Get-DvdBackup $Root $Profile
    $file = Join-Path $Profile 'Options.ini'
    Assert-PlainPath $file
    $suffix = [Guid]::NewGuid().ToString('N')
    $previous = "$file.$suffix.bak"
    if ($copy) {
        $temp = "$file.$suffix.tmp"
        [IO.File]::Copy($copy,$temp)
        if ([IO.File]::Exists($file)) { [IO.File]::Replace($temp,$file,$previous) }
        else { [IO.File]::Move($temp,$file) }
    } elseif ([IO.File]::Exists($file)) { [IO.File]::Move($file,$previous) }
    [IO.Directory]::Move((Join-Path $Root 'DVD-Original'),(Join-Path $Root "DVD-Archiv-$suffix"))
}
