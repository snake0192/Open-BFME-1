param(
    [Parameter(Mandatory=$true)][string]$PresentMon,
    [Parameter(Mandatory=$true)][ValidateSet('An','Aus')][string]$Diagnose,
    [ValidateRange(1,3600)][int]$Seconds=120,
    [int]$GamePid=0
)
. (Join-Path $PSScriptRoot 'ModernLauncher.Core.ps1')
$games = @(Get-Process -Name lotrbfme -ErrorAction SilentlyContinue)
if ($GamePid) { $games = @($games | Where-Object Id -eq $GamePid) }
if ($games.Count -ne 1) { throw 'Genau eine laufende lotrbfme.exe auswählen, ggf. mit -GamePid.' }
$game = $games[0]
if (![IO.File]::Exists($PresentMon)) { throw 'Pfad zu einer vorhandenen PresentMon-EXE angeben.' }
$exe = (Resolve-Path -LiteralPath $PresentMon).ProviderPath
Assert-PlainPath $exe
$folder = Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern\Launcher-Original-Plus-1.0\Diagnosen'
Assert-PlainPath $folder
New-Item -ItemType Directory -Force -Path $folder | Out-Null
$id = [Guid]::NewGuid().ToString('N')
$csv = Join-Path $folder "PresentMon-$id.csv"
$metadata = @{
    Csv = [IO.Path]::GetFileName($csv)
    GamePid = $game.Id
    GameStartUtc = $game.StartTime.ToUniversalTime().ToString('o')
    GameExeSha256 = (Get-FileHash -LiteralPath $game.Path -Algorithm SHA256).Hash
    PresentMonSha256 = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
    Diagnose = $Diagnose
    QpcFrequency = [Diagnostics.Stopwatch]::Frequency
    QpcBeforeCapture = [Diagnostics.Stopwatch]::GetTimestamp()
}
& $exe --process_id $game.Id --qpc_time --timed $Seconds --terminate_after_timed --output_file $csv
$metadata.Exitcode = $LASTEXITCODE
$metadata.QpcAfterCapture = [Diagnostics.Stopwatch]::GetTimestamp()
if ([IO.File]::Exists($csv)) { $metadata.CsvSha256 = (Get-FileHash -LiteralPath $csv -Algorithm SHA256).Hash }
$json = [IO.Path]::ChangeExtension($csv,'.json')
Write-ModernJson $json $metadata
if ($metadata.Exitcode -ne 0 -or ![IO.File]::Exists($csv)) { throw "PresentMon-Aufzeichnung fehlgeschlagen. Metadaten: $json" }
$python = Find-ModernPython
$result = Invoke-ModernProcess $python.Executable ($python.Prefix + '"' + (Join-Path $PSScriptRoot 'presentmon_summary.py') + '" "' + $csv + '" ' + $game.Id)
if ($result.ExitCode -ne 0) { throw $result.Error }
$metadata.Auswertung = $result.Output | ConvertFrom-Json
Write-ModernJson $json $metadata
Write-Output $json
