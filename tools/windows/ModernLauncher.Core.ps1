Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ModernFiles = @('lotrbfme.exe', 'apt/options.big')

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

function Get-CodexPayload([string]$Package) {
    $metadata = Join-Path $Package 'Payload.json'
    Assert-PlainPath $metadata
    $manifest = Get-Content -LiteralPath $metadata -Raw | ConvertFrom-Json
    $entries = @{}
    foreach ($file in $ModernFiles) {
        $entry = $manifest.PSObject.Properties[$file].Value
        if ($entry.patch -cne ($file.Replace('/','-')+'.delta') -or
            @($entry.source,$entry.target,$entry.sha256 | Where-Object { $_ -notmatch '^[0-9a-f]{64}$' }).Count) {
            throw "Ungültiges Paketformat. $file"
        }
        $patch = Join-Path $Package $entry.patch
        Assert-PlainPath $patch
        if ((Get-FileHash -LiteralPath $patch).Hash -ne $entry.sha256) { throw "Beschädigter Patch. $file" }
        $entries[$file] = $entry
    }
    $entries
}

function Get-ModernPayload([string]$Package) {
    $entries = Get-CodexPayload $Package
    $hashes = @{}
    foreach ($file in $ModernFiles) { $hashes[$file] = $entries[$file].target }
    $hashes
}

function Expand-CodexPatch([string]$Source,[string]$Patch,[string]$Output,$Entry) {
    foreach ($path in @($Source,$Patch,$Output)) { Assert-PlainPath $path }
    if ((Get-FileHash -LiteralPath $Source).Hash -ne $Entry.source) { throw "Unbekannte 1.03-Basis. $Source" }
    $bytes = [IO.File]::ReadAllBytes($Source)
    $reader = [IO.BinaryReader]::new([IO.File]::OpenRead($Patch))
    try {
        if ([Text.Encoding]::ASCII.GetString($reader.ReadBytes(5)) -cne 'BFMD1') { throw 'Ungültiger Patchkopf.' }
        $size = $reader.ReadUInt32()
        if (!$size -or $size -gt 32MB) { throw 'Ungültige Patchgröße.' }
        $stream = [IO.MemoryStream]::new([int]$size)
        try {
            while ($reader.BaseStream.Position -lt $reader.BaseStream.Length) {
                $op = $reader.ReadByte()
                $offset = if ($op -eq 67) { $reader.ReadUInt32() } else { 0 }
                $count = $reader.ReadUInt32()
                if (!$count -or $count -gt ($size-$stream.Length)) { throw 'Ungültiger Patchbereich.' }
                switch ($op) {
                    67 {
                        if ([long]$offset+$count -gt $bytes.Length) { throw 'Kopierbereich außerhalb der Basis.' }
                        $stream.Write($bytes,[int]$offset,[int]$count)
                    }
                    76 {
                        $literal = $reader.ReadBytes([int]$count)
                        if ($literal.Length -ne $count) { throw 'Unvollständiger Patch.' }
                        $stream.Write($literal,0,$literal.Length)
                    }
                    default { throw 'Unbekannter Patchbefehl.' }
                }
            }
            if ($stream.Length -ne $size) { throw 'Unvollständiges Patchziel.' }
            [IO.File]::WriteAllBytes($Output,$stream.ToArray())
            if ((Get-FileHash -LiteralPath $Output).Hash -ne $Entry.target) { throw 'Zielprüfsumme stimmt nicht.' }
        } finally { $stream.Dispose() }
    } finally { $reader.Dispose() }
}

function Set-CodexOptions([string]$Path,$Settings) {
    Assert-PlainPath $Path
    $encoding = [Text.Encoding]::GetEncoding(28591)
    $content = if ([IO.File]::Exists($Path)) { $encoding.GetString([IO.File]::ReadAllBytes($Path)) } else { '' }
    if ($Settings.Resolution -notmatch '^([1-9][0-9]{2,3})x([1-9][0-9]{2,3})$') { throw 'Ungültige Auflösung.' }
    if ($Settings.Quality -notin @('Low','Medium','High','UltraHigh','Custom')) { throw 'Ungültiges Grafikprofil.' }
    $values = [ordered]@{
        Resolution=($Settings.Resolution -replace 'x',' ')
        StaticGameLOD=$Settings.Quality
        IdealStaticGameLOD=$Settings.Quality
    }
    if ($Settings.Scroll -in @(25,50,75)) { $values.ScrollFactor=[int]$Settings.Scroll }
    if ($Settings.Quality -eq 'Custom') {
        $values.TextureReduction=100
        foreach ($name in @('AnisotropicTextureFiltering','3DShadows','TerrainLighting','SmoothWaterBorder')) {
            $values[$name] = if ($Settings[$name] -eq $true) { 'yes' } else { 'no' }
        }
    }
    foreach ($name in $values.Keys) {
        $content = [regex]::Replace($content,'(?im)^[ \t]*'+[regex]::Escape($name)+'[ \t]*=[^\r\n]*(?:\r?\n|$)','')
        $content = $content.TrimEnd("`r","`n") + "`r`n$name = $($values[$name])`r`n"
    }
    $temp = $Path + '.' + [Guid]::NewGuid().ToString('N')
    try {
        [IO.File]::WriteAllBytes($temp,$encoding.GetBytes($content))
        if ([IO.File]::Exists($Path)) { [IO.File]::Replace($temp,$Path,$temp+".previous") }
        else { [IO.File]::Move($temp,$Path) }
    } finally {
        [IO.File]::Delete($temp)
        [IO.File]::Delete($temp+".previous")
    }
}

function Import-CodexProfile([string]$Source,[string]$Target) {
    Assert-PlainPath $Source
    Assert-PlainPath $Target
    if ([IO.Path]::GetFullPath($Source) -eq [IO.Path]::GetFullPath($Target)) { throw 'Bitte ein anderes Profil auswählen.' }
    New-Item -ItemType Directory -Path $Target -Force | Out-Null
    $options = Join-Path $Source 'Options.ini'
    $dest = Join-Path $Target 'Options.ini'
    Assert-PlainPath $options
    Assert-PlainPath $dest
    if ([IO.File]::Exists($options) -and ![IO.File]::Exists($dest)) { [IO.File]::Copy($options,$dest) }
    $save = Join-Path $Source 'Save'
    $dest = Join-Path $Target 'Save'
    Assert-PlainPath $save
    Assert-PlainPath $dest
    if (![IO.Directory]::Exists($save)) { return }
    $files = @(Get-PlainTree $save | Where-Object { !$_.PSIsContainer })
    foreach ($file in $files) {
        $path = Join-Path $dest $file.FullName.Substring($save.Length+1)
        Assert-PlainPath $path
        if (![IO.File]::Exists($path)) {
            New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($path)) -Force | Out-Null
            [IO.File]::Copy($file.FullName,$path)
        }
    }
}

function Assert-ModernPayload([string]$Root, $Hashes) {
    foreach ($file in $ModernFiles) {
        $path = Join-Path $Root $file
        Assert-PlainPath $path
        if ((Get-FileHash -LiteralPath $path).Hash -ne $Hashes[$file]) { throw "Prüfsumme stimmt nicht. $file" }
    }
}

function Get-ModernSkipIntro($Settings) {
    $value = $Settings.PSObject.Properties['SkipIntro']
    if ($value -and $value.Value -is [bool]) { return $value.Value }
    return $true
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

function Install-ModernCopy([string]$Source, [string]$Root, [string]$Package) {
    $game = Join-Path $Root 'Spiel'
    Assert-PlainPath $game
    if (Test-Path -LiteralPath $game) { throw 'Ein Spielordner ist bereits vorhanden.' }
    $source = (Resolve-Path -LiteralPath $Source).ProviderPath
    if ($Root.StartsWith($source.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase) -or $Root -eq $source) {
        throw 'Testordner muss außerhalb der Quelle liegen.'
    }
    $null = @(Get-PlainTree $source)
    $entries = Get-CodexPayload $Package
    foreach ($file in $ModernFiles) {
        if ((Get-FileHash -LiteralPath (Join-Path $source $file)).Hash -ne $entries[$file].source) {
            throw "Geprüfte unveränderte BFME-1.03-Ausgangsdatei erforderlich. $file"
        }
    }
    $stage = Join-Path $Root ('Import-' + [Guid]::NewGuid().ToString('N'))
    $basis = Join-Path $Root 'Basis'
    Assert-PlainPath $basis
    New-Item -ItemType Directory -Path (Join-Path $basis 'apt') -Force | Out-Null
    foreach ($file in $ModernFiles) {
        Assert-PlainPath (Join-Path $basis $file)
        Copy-Item -LiteralPath (Join-Path $source $file) -Destination (Join-Path $basis $file) -Force
    }
    Copy-Item -LiteralPath $source -Destination $stage -Recurse
    [IO.File]::WriteAllText((Join-Path $stage '.bfme-modern-managed'), '0.30-Codex')
    [IO.Directory]::Move($stage, $game)
}

function Assert-ManagedGame([string]$Game) {
    $marker = Join-Path $Game '.bfme-modern-managed'
    Assert-PlainPath $marker
    if (![IO.File]::Exists($marker) -or [IO.File]::ReadAllText($marker) -ne '0.30-Codex') {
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
    $entries = Get-CodexPayload $Package
    $hashes = @{}
    $game = Join-Path $Root 'Spiel'
    $backup = Join-Path $Root 'Rueckfall'
    $metadata = Join-Path $Root 'Spielstand.json'
    Assert-ManagedGame $game
    $null = @(Get-PlainTree $game)
    if (Test-Path -LiteralPath $metadata) { Assert-ModernPayload $game (Read-ModernHashes $Root) }
    $staging = Join-Path $Root ('Patch-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path (Join-Path $staging 'apt') -Force | Out-Null
    try {
        foreach ($file in $ModernFiles) {
            $entry = $entries[$file]
            Expand-CodexPatch (Join-Path (Join-Path $Root 'Basis') $file) (Join-Path $Package $entry.patch) (Join-Path $staging $file) $entry
            $hashes[$file] = $entry.target
        }
    $pending = Join-Path $Root ('Update-Sicherung-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path (Join-Path $pending 'apt') -Force | Out-Null
    foreach ($file in $ModernFiles) { Copy-Item -LiteralPath (Join-Path $game $file) -Destination (Join-Path $pending $file) }
    try {
        foreach ($file in $ModernFiles) { Copy-Item -LiteralPath (Join-Path $staging $file) -Destination (Join-Path $game $file) -Force }
        Assert-ModernPayload $game $hashes
        Remove-ModernBackup $Root
        Write-ModernJson $metadata $hashes
    } catch {
        Restore-ModernPayload $Root $pending
        throw
    }
    [IO.Directory]::Move($pending, $backup)
    } finally {
        foreach ($file in $ModernFiles) { [IO.File]::Delete((Join-Path $staging $file)) }
        [IO.Directory]::Delete((Join-Path $staging 'apt'))
        [IO.Directory]::Delete($staging)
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
