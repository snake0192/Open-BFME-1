[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Installation,
    [Parameter(Mandatory=$true)][string]$Destination,
    [ValidateSet('30','60')][string]$FpsMode='30',
    [switch]$ChooseResolution,
    [switch]$Launch
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if ($FpsMode -eq '60') { throw '60-FPS-Ausgabe wartet auf verifizierte Renderer-Voraussetzungen.' }
if (Get-Process -Name 'lotrbfme','game' -ErrorAction SilentlyContinue) { throw 'Spiel zuerst beenden.' }
$source=(Resolve-Path -LiteralPath $Installation).ProviderPath
$target=[IO.Path]::GetFullPath($Destination)
if (Test-Path -LiteralPath $target) { throw 'Ziel muss neu sein.' }
if ($target.StartsWith($source.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Ziel ausserhalb der Installation waehlen.' }
foreach ($path in @($source, [IO.Path]::GetDirectoryName($target))) {
    for ($dir=Get-Item -LiteralPath $path -Force; $null -ne $dir; $dir=$dir.Parent) {
        if (!$dir.PSIsContainer -or ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Verknuepfung im Installations- oder Zielpfad.'
        }
    }
}
$items=@(Get-Item -LiteralPath $source -Force)+@(Get-ChildItem -LiteralPath $source -Force -Recurse)
if ($items | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }) { throw 'Verknuepfung im Quellordner.' }
$exe=Join-Path $source 'lotrbfme.exe'
$hash=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
$allowed=@('d5960dc0166f04d6e296056c5f3e44cdb57cdb479d640fd51ba27b7d626dd8bf','9af8b6219ec8037363918f712ac66f34d1f60f3de7897d0f23571fd6ac0e1faa')
if ($hash -notin $allowed) { throw 'Unbekannte Ausgangsversion.' }
$manifest=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'SHA256SUMS.txt')
function Assert-Payload([string]$RelativePath, [string]$Root) {
    $pattern='^([a-fA-F0-9]{64})  '+[regex]::Escape($RelativePath)+'$'
    $entries=@($manifest | Where-Object { $_ -match $pattern })
    if ($entries.Count -ne 1) { throw "Ungueltige Pruefsumme fuer $RelativePath" }
    $expected=[regex]::Match($entries[0],$pattern).Groups[1].Value
    $actual=(Get-FileHash -LiteralPath (Join-Path $Root $RelativePath) -Algorithm SHA256).Hash
    if ($actual -ne $expected) { throw "Payload-Pruefsumme falsch: $RelativePath" }
}
Assert-Payload 'lotrbfme.exe' $PSScriptRoot
Assert-Payload 'apt/options.big' $PSScriptRoot

$profile=Join-Path $env:APPDATA 'Meine Die Schlacht um Mittelerde-Dateien'
if ($target.StartsWith($profile.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Ziel ausserhalb des Spielprofils waehlen.' }
$backup=$target+'.profile-backup'
if (Test-Path -LiteralPath $backup) { throw 'Profilsicherung existiert bereits.' }
if (Test-Path -LiteralPath $profile) {
    $profileItems=@(Get-Item -LiteralPath $profile -Force)+@(Get-ChildItem -LiteralPath $profile -Recurse -Force)
    if ($profileItems | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }) { throw 'Verknuepfung im Profil.' }
    Copy-Item -LiteralPath $profile -Destination $backup -Recurse
}
Copy-Item -LiteralPath $source -Destination $target -Recurse
New-Item -ItemType Directory -Path (Join-Path $target 'apt') -Force | Out-Null
foreach ($relative in @('lotrbfme.exe','apt/options.big')) {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $relative) -Destination (Join-Path $target $relative) -Force
    Assert-Payload $relative $target
}
$log=Join-Path $target ('cadence-'+[Guid]::NewGuid().ToString('N')+'.jsonl')
$report=[ordered]@{
    sourceHash=$hash
    diagnosticHash=(Get-FileHash -LiteralPath (Join-Path $target 'lotrbfme.exe')).Hash
    profileBackup=$backup
    cadenceLog=$log
    exitCode=$null
    updateSamples=0
    maximumUpdateMs=$null
}
$oldCadence=$env:BFME_CADENCE_PATH
$ini=Join-Path $profile 'Options.ini'
$originalOptions=$null
if ($ChooseResolution -and (Test-Path -LiteralPath $ini -PathType Leaf)) {
    $originalOptions=[IO.File]::ReadAllBytes($ini)
}
try {
    if ($null -ne $originalOptions) {
        & (Join-Path $PSHOME 'powershell.exe') -NoProfile -File (Join-Path $PSScriptRoot 'Set-ModernResolution.ps1')
        if ($LASTEXITCODE -ne 0) { throw 'Aufloesungsauswahl fehlgeschlagen.' }
    }
    if ($Launch) {
        $env:BFME_CADENCE_PATH=$log
        $process=Start-Process -FilePath (Join-Path $target 'lotrbfme.exe') -WorkingDirectory $target -Wait -PassThru
        $report.exitCode=$process.ExitCode
        if (Test-Path -LiteralPath $log) {
            $frequency=0
            foreach ($line in [IO.File]::ReadLines($log)) {
                try { $event=ConvertFrom-Json -InputObject $line -ErrorAction Stop } catch { continue }
                if ($event.ev -eq 'open') { $frequency=[double]$event.qfreq }
                if ($event.ev -eq 'update_span' -and $frequency -gt 0) {
                    $duration=1000*([decimal]$event.end-[decimal]$event.begin)/$frequency
                    $report.updateSamples++
                    $report.maximumUpdateMs=[Math]::Max([double]$report.maximumUpdateMs,[double]$duration)
                }
            }
        }
        if ($process.ExitCode -ne 0) { throw "Spiel beendet mit Exitcode $($process.ExitCode)." }
    }
} finally {
    $env:BFME_CADENCE_PATH=$oldCadence
    if ($null -ne $originalOptions) { [IO.File]::WriteAllBytes($ini,$originalOptions) }
    $report | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $target 'modern-diagnostics.json') -Encoding UTF8
}
Write-Host "Testkopie vorbereitet: $target"
