param([string[]]$Installation)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'ModernLauncher.Core.ps1')

if (!$Installation) {
    $oldRoot = Join-Path $env:LOCALAPPDATA 'Open-BFME-Modern'
    $Installation = @(
        (Join-Path ${env:ProgramFiles(x86)} 'EA GAMES\Die Schlacht um Mittelerde(tm)')
        (Join-Path $oldRoot '0.1-dev-Test')
        (Join-Path $oldRoot '0.9-dev-Test')
        (Join-Path $oldRoot '0.9-Graphics-A')
        (Join-Path $oldRoot '0.9-Graphics-C-ecd49029')
        (Join-Path $oldRoot 'Launcher-0.10\Spiel')
        (Join-Path $oldRoot 'Launcher-0.10\Rueckfall')
    )
}
$entries = Get-UnifiedPayload $PSScriptRoot
$report = foreach ($folder in $Installation) {
    $files = foreach ($name in @('lotrbfme.exe', 'game.dat', 'apt/options.big', 'apt-options.big')) {
        $path = Join-Path $folder $name
        try {
            Assert-PlainPath $path
            if (![IO.File]::Exists($path)) { continue }
            $hash = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
            $match = $false
            if ($entries.ContainsKey($name)) {
                $entry = $entries[$name]
                $known = @($entry) + @(Get-ModernSettingValue $entry 'alternatives' | Where-Object { $null -ne $_ })
                $match = $hash -in @($known | ForEach-Object { $_.source })
            }
            [ordered]@{ Datei=$name; Bytes=(Get-Item -LiteralPath $path).Length; SHA256=$hash; DeltaBasis=$match }
        } catch {
            [ordered]@{ Datei=$name; Fehler=$_.Exception.Message }
        }
    }
    [ordered]@{ Ordner=$folder; Dateien=@($files) }
}
$output = Join-Path $env:TEMP ('BFME-031-Installationsdiagnose-' + [Guid]::NewGuid().ToString('N') + '.json')
Write-ModernJson $output @($report)
Write-Output "Bericht mit Dateinamen, Groessen und SHA256 gespeichert: $output"
