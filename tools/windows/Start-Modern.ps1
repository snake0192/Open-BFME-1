# Open-BFME Modern: start the tested German DVD hybrid copy.
# Creates only a missing Options.ini; never edits existing settings or game files.
[CmdletBinding()]
param(
    [string]$Testordner = (Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\0.1-dev-Test'),
    [switch]$PrepareOnly
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
function Assert-Regular([string]$Path, [bool]$Directory) {
    $item = Get-Item -LiteralPath $Path -Force
    if (($item.PSIsContainer -ne $Directory) -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Unerwarteter Dateityp: $Path"
    }
}
try {
    $root = (Resolve-Path -LiteralPath $Testordner).ProviderPath
    Assert-Regular $root $true
    Assert-Regular (Join-Path $root 'apt') $true
    $exe = Join-Path $root 'lotrbfme.exe'
    foreach ($pair in @(
        @{Path=$exe; Hash='9af8b6219ec8037363918f712ac66f34d1f60f3de7897d0f23571fd6ac0e1faa'},
        @{Path=(Join-Path $root 'apt\options.big'); Hash='f4188c7361ca63ad9e4c1e284266fbd3a2f81e5422ab6380e2be2326c8a8a1b5'},
        @{Path=(Join-Path $root 'game.dat'); Hash='8bbe244a0026bfd177113e0a55ec9a8d0b5fa80ff2473bf50ecf0052442d262e'},
        @{Path=(Join-Path $root 'ini.big'); Hash='f5220a9357c467d5ed8499dc9140d2d995e487abd8ba08216dba7496782e8156'},
        @{Path=(Join-Path $root '_patch103.big'); Hash='d106176a3dc369328a7e2fb93d5efab288878292567a38e3c6cc73e7e7618863'},
        @{Path=(Join-Path $root '_germanpatch103.big'); Hash='ebcefc8d04610798a8dbf7d8fbfea48327388b75d3deecdeeee04d728127c229'}
    )) {
        Assert-Regular $pair.Path $false
        if ((Get-FileHash -LiteralPath $pair.Path -Algorithm SHA256).Hash -ne $pair.Hash) {
            throw "Datei entspricht nicht der getesteten Fassung: $($pair.Path)"
        }
    }
    if (Get-Process -Name 'lotrbfme','game' -ErrorAction SilentlyContinue) {
        throw 'Bitte das laufende Spiel zuerst beenden.'
    }
    $profile = Join-Path $env:APPDATA 'Meine Die Schlacht um Mittelerde-Dateien'
    $ini = Join-Path $profile 'Options.ini'
    Assert-Regular $env:APPDATA $true
    if (-not (Test-Path -LiteralPath $profile)) {
        [void][IO.Directory]::CreateDirectory($profile)
    }
    Assert-Regular $profile $true
    if (Test-Path -LiteralPath $ini) {
        Assert-Regular $ini $false
        Write-Host "Vorhandene Options.ini bleibt unveraendert: $ini"
    } else {
        $defaults = @'
AudioLOD = Low
Brightness = 50
FixedStaticGameLOD = Low
FlashTutorial = 0
HasSeenLogoMovies = yes
IdealStaticGameLOD = Low
MovieVolume = 70
MusicVolume = 70
Resolution = 1024 768
SFXVolume = 70
ScrollFactor = 50
StaticGameLOD = Low
VoiceVolume = 70
'@
        $bytes = [Text.Encoding]::ASCII.GetBytes(($defaults -replace '\r?\n', "`r`n") + "`r`n")
        $stream = [IO.File]::Open($ini, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
        try { $stream.Write($bytes, 0, $bytes.Length) } finally { $stream.Dispose() }
        Write-Host "Fehlende Options.ini erstellt: $ini"
    }
    if (-not $PrepareOnly) {
        Start-Process -FilePath $exe -WorkingDirectory $root
        Write-Host 'Spielprozess aufgerufen; Spielstart selbst noch nicht geprueft.'
    }
    exit 0
} catch {
    Write-Host "FEHLER: $_" -ForegroundColor Red
    exit 1
}
