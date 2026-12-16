param([Parameter(Mandatory=$true)][string]$Package, [Parameter(Mandatory=$true)][string]$ControlExe)
$ErrorActionPreference='Stop'
$root=Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString('N'))
$oldAppData=$env:APPDATA
New-Item -ItemType Directory -Path $root | Out-Null
try {
    $source=Join-Path $root 'source'
    New-Item -ItemType Directory -Path $source | Out-Null
    Copy-Item -LiteralPath $ControlExe -Destination (Join-Path $source 'lotrbfme.exe')
    $fixturePackage=Join-Path $root 'package'
    Copy-Item -LiteralPath $Package -Destination $fixturePackage -Recurse
    $env:APPDATA=$root
    $profile=Join-Path $root 'Meine Die Schlacht um Mittelerde-Dateien'
    New-Item -ItemType Directory -Path $profile | Out-Null
    $save=Join-Path $profile 'test.sav'
    Set-Content -LiteralPath $save -Value 'test-save'
    $target=Join-Path $root 'prepared'
    & (Join-Path $fixturePackage 'Prepare-Modern010.ps1') -Installation $source -Destination $target
    if ((Get-Content -LiteralPath (Join-Path ($target+'.profile-backup') 'test.sav')) -ne 'test-save') {
        throw 'Missing profile backup'
    }
    if ((Get-Content -LiteralPath $save) -ne 'test-save') { throw 'Original profile changed' }
    $report=Get-Content -LiteralPath (Join-Path $target 'modern-diagnostics.json') -Raw | ConvertFrom-Json
    if ($report.diagnosticHash -ne (Get-FileHash -LiteralPath (Join-Path $target 'lotrbfme.exe')).Hash) {
        throw 'Diagnostic hash mismatch'
    }
    $badTarget=Join-Path $root 'tampered'
    Add-Content -LiteralPath (Join-Path $fixturePackage 'apt/options.big') -Value 'tampered'
    $rejected=$false
    try {
        & (Join-Path $fixturePackage 'Prepare-Modern010.ps1') -Installation $source -Destination $badTarget
    } catch { $rejected=$true }
    if (!$rejected -or (Test-Path -LiteralPath $badTarget)) { throw 'Tampered package was accepted' }
} finally {
    $env:APPDATA=$oldAppData
    Remove-Item -LiteralPath $root -Recurse -Force
}
