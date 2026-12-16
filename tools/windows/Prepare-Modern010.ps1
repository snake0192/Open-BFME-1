[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Installation,
    [Parameter(Mandatory=$true)][string]$Destination,
    [ValidateSet('30','60')][string]$FpsMode='30',
    [switch]$ChooseResolution
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if ($FpsMode -eq '60') { throw '60-FPS-Ausgabe wartet auf verifizierte Renderer-Voraussetzungen.' }
if (Get-Process -Name 'lotrbfme','game' -ErrorAction SilentlyContinue) { throw 'Spiel zuerst beenden.' }
$source=(Resolve-Path -LiteralPath $Installation).ProviderPath
$target=[IO.Path]::GetFullPath($Destination)
if (Test-Path -LiteralPath $target) { throw 'Ziel muss neu sein.' }
if ($target.StartsWith($source.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Ziel ausserhalb der Installation waehlen.' }
$items=@(Get-Item -LiteralPath $source -Force)+@(Get-ChildItem -LiteralPath $source -Force -Recurse)
if ($items | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }) { throw 'Verknuepfung im Quellordner.' }
$exe=Join-Path $source 'lotrbfme.exe'
$hash=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
$allowed=@('d5960dc0166f04d6e296056c5f3e44cdb57cdb479d640fd51ba27b7d626dd8bf','9af8b6219ec8037363918f712ac66f34d1f60f3de7897d0f23571fd6ac0e1faa')
if ($hash -notin $allowed) { throw 'Unbekannte Ausgangsversion.' }
$profile=Join-Path $env:APPDATA 'Meine Die Schlacht um Mittelerde-Dateien'
$backup=$target+'.profile-backup'
if (Test-Path -LiteralPath $backup) { throw 'Profilsicherung existiert bereits.' }
if (Test-Path -LiteralPath $profile) {
    $profileItems=@(Get-Item -LiteralPath $profile -Force)+@(Get-ChildItem -LiteralPath $profile -Recurse -Force)
    if ($profileItems | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }) { throw 'Verknuepfung im Profil.' }
    Copy-Item -LiteralPath $profile -Destination $backup -Recurse
}
Copy-Item -LiteralPath $source -Destination $target -Recurse
if ($ChooseResolution) { & (Join-Path $PSScriptRoot 'Set-ModernResolution.ps1') }
[ordered]@{
    version='0.10-dev-preparation'
    executable=$hash
    fpsRequested=$FpsMode
    profileBackup=$backup
    installationCopy=$target
    timestamp=[DateTime]::UtcNow.ToString('o')
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $target 'modern-diagnostics.json') -Encoding UTF8
Write-Host "Testkopie vorbereitet: $target"
