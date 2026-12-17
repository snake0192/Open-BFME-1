param([Parameter(Mandatory=$true)][string]$Package,[Parameter(Mandatory=$true)][string]$Control)
. (Join-Path $PSScriptRoot 'ModernLauncher.Core.ps1')
$root = Join-Path ([IO.Path]::GetTempPath()) ('bfme-launcher-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $root | Out-Null
try {
    $source = Join-Path $root 'source'
    Copy-Item -LiteralPath $Control -Destination $source -Recurse
    $managed = Join-Path $root 'managed'
    New-Item -ItemType Directory -Path $managed | Out-Null
    $original = (Get-FileHash -LiteralPath (Join-Path $source 'lotrbfme.exe')).Hash
    Install-ModernCopy $source $managed
    Update-ModernPayload $Package $managed
    Assert-ModernPayload (Join-Path $managed 'Spiel') (Read-ModernHashes $managed)
    if ((Get-FileHash -LiteralPath (Join-Path $managed 'Rueckfall/lotrbfme.exe')).Hash -ne $original) { throw 'Backup mismatch' }
    Update-ModernPayload $Package $managed
    if (@(Get-ChildItem -LiteralPath $managed -Directory -Filter 'Rueckfall*').Count -ne 1) { throw 'Backup count mismatch' }
    Remove-ModernBackup $managed
    if (Test-Path -LiteralPath (Join-Path $managed 'Rueckfall')) { throw 'Backup deletion failed' }
    if ((Get-FileHash -LiteralPath (Join-Path $source 'lotrbfme.exe')).Hash -ne $original) { throw 'Source changed' }
    $config = Join-Path $managed 'settings.json'
    Write-ModernJson $config @{ Resolution='1920x1080' }
    Write-ModernJson $config @{ Resolution='1280x720' }
    if ((Get-Content -LiteralPath $config -Raw | ConvertFrom-Json).Resolution -ne '1280x720') { throw 'Settings replacement failed' }
    $badPackage = Join-Path $root 'bad'
    Copy-Item -LiteralPath $Package -Destination $badPackage -Recurse
    Add-Content -LiteralPath (Join-Path $badPackage 'apt/options.big') -Value 'bad'
    $rejected = $false
    try { Update-ModernPayload $badPackage $managed } catch { $rejected = $true }
    if (!$rejected) { throw 'Tampered update accepted' }
    Assert-ModernPayload (Join-Path $managed 'Spiel') (Read-ModernHashes $managed)
    for ($i=0; $i -lt 7; $i++) {
        Write-ModernJson (Join-Path $managed ('Diagnose-'+[Guid]::NewGuid().ToString('N')+'.json')) @{ Number=$i }
    }
    Remove-OldModernReports $managed
    if (@(Get-ModernReports $managed).Count -ne 5) { throw 'Report retention failed' }
    & {
        $junction = Join-Path $managed 'Rueckfall'
        $linkType = if ($env:OS -eq 'Windows_NT') { 'Junction' } else { 'SymbolicLink' }
        New-Item -ItemType $linkType -Path $junction -Target $source | Out-Null
        $rejected = $false
        try { Remove-ModernBackup $managed } catch { $rejected = $true }
        if (!$rejected -or !(Test-Path -LiteralPath (Join-Path $source 'lotrbfme.exe'))) { throw 'Junction was followed' }
        [IO.Directory]::Delete($junction)
    }
    Write-Output 'Launcher fixture passed'
} finally {
    Remove-Item -LiteralPath $root -Recurse -Force
}
