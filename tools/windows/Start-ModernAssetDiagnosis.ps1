param([string]$Installation)
. (Join-Path $PSScriptRoot 'ModernLauncher.Core.ps1')
$python = Find-ModernPython
$script = Join-Path $PSScriptRoot 'asset_diagnose.py'
if (!$Installation) { $Installation = Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\Launcher-Codex-Integration\Spiel' }
$path = (Resolve-Path -LiteralPath $Installation).ProviderPath
$result = Invoke-ModernProcess $python.Executable ($python.Prefix + '"' + $script + '" "' + $path.TrimEnd('\') + '"')
if ($result.ExitCode -ne 0) { throw $result.Error }
$folder = Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\Launcher-Codex-Integration\Diagnosen'
Assert-PlainPath $folder
New-Item -ItemType Directory -Force -Path $folder | Out-Null
$out = Join-Path $folder ('Assets-' + [Guid]::NewGuid().ToString('N') + '.json')
Set-Content -LiteralPath $out -Value $result.Output -Encoding UTF8
Write-Output "Asset-Diagnose gespeichert: $out"
