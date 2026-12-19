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
    Install-ModernCopy $source $managed $Package
    $mismatch = $false
    try { Get-ModernDiagnosticIdentity $Package (Join-Path $managed 'Spiel') }
    catch { $mismatch = $_.Exception.Message -like '*Update installieren*' }
    if (!$mismatch) { throw 'Diagnostic launch accepted an older managed EXE' }
    Update-ModernPayload $Package $managed
    $identity = Get-ModernDiagnosticIdentity $Package (Join-Path $managed 'Spiel')
    if ($identity.ExeSha256 -ne $identity.ErwarteteExeSha256) { throw 'Diagnostic EXE identification failed' }
    Assert-ModernPayload (Join-Path $managed 'Spiel') (Read-ModernHashes $managed)
    if ((Get-FileHash -LiteralPath (Join-Path $managed 'Rueckfall/lotrbfme.exe')).Hash -ne $original) { throw 'Backup mismatch' }
    Update-ModernPayload $Package $managed
    if (@(Get-ChildItem -LiteralPath $managed -Directory -Filter 'Rueckfall*').Count -ne 1) { throw 'Backup count mismatch' }
    Remove-ModernBackup $managed
    if (Test-Path -LiteralPath (Join-Path $managed 'Rueckfall')) { throw 'Backup deletion failed' }
    if ((Get-FileHash -LiteralPath (Join-Path $source 'lotrbfme.exe')).Hash -ne $original) { throw 'Source changed' }
    if (!(Get-ModernSkipIntro ([pscustomobject]@{ Diagnose=$false }))) { throw 'Legacy intro default failed' }
    foreach ($choice in @($true,$false)) {
        $settingsFile = Join-Path $managed 'IntroSettings.json'
        Write-ModernJson $settingsFile @{ SkipIntro=$choice }
        $saved = Get-Content -LiteralPath $settingsFile -Raw | ConvertFrom-Json
        if ((Get-ModernSkipIntro $saved) -ne $choice) { throw 'Intro setting persistence failed' }
    }
    $config = Join-Path $managed 'settings.json'
    Write-ModernJson $config @{ Resolution='1920x1080' }
    Write-ModernJson $config @{ Resolution='1280x720' }
    if ((Get-Content -LiteralPath $config -Raw | ConvertFrom-Json).Resolution -ne '1280x720') { throw 'Settings replacement failed' }
    $badPackage = Join-Path $root 'bad'
    Copy-Item -LiteralPath $Package -Destination $badPackage -Recurse
    Add-Content -LiteralPath (Join-Path $badPackage 'apt-options.big.delta') -Value 'bad'
    $rejected = $false
    try { Update-ModernPayload $badPackage $managed } catch { $rejected = $true }
    if (!$rejected) { throw 'Tampered update accepted' }
    Assert-ModernPayload (Join-Path $managed 'Spiel') (Read-ModernHashes $managed)
    $oldProfile = Join-Path $root 'old-profile'
    $codexProfile = Join-Path $root 'BFME-Codex'
    New-Item -ItemType Directory -Path (Join-Path $oldProfile 'Save') -Force | Out-Null
    [IO.File]::WriteAllText((Join-Path $oldProfile 'Options.ini'),"ScrollFactor = 100`r`nVolume = 42`r`n")
    [IO.File]::WriteAllText((Join-Path $oldProfile 'Save/fixture.sav'),'original')
    Import-CodexProfile $oldProfile $codexProfile
    $options = Join-Path $codexProfile 'Options.ini'
    $prefs = @{ Resolution='3440x1440'; Quality='Custom'; Scroll=25;
                AnisotropicTextureFiltering=$true; '3DShadows'=$true; TerrainLighting=$false; SmoothWaterBorder=$true }
    Set-CodexOptions $options $prefs
    Set-CodexOptions $options $prefs
    foreach ($line in @('Resolution = 3440 1440','StaticGameLOD = Custom','TextureReduction = 100',
                        'ScrollFactor = 25','AnisotropicTextureFiltering = yes','3DShadows = yes',
                        'TerrainLighting = no','SmoothWaterBorder = yes','Volume = 42')) {
        if (@(Get-Content $options | Where-Object { $_ -ceq $line }).Count -ne 1) { throw "Options failure. $line" }
    }
    [IO.File]::WriteAllText((Join-Path $codexProfile 'Save/fixture.sav'),'codex')
    Import-CodexProfile $oldProfile $codexProfile
    if ([IO.File]::ReadAllText((Join-Path $oldProfile 'Save/fixture.sav')) -ne 'original' -or
        [IO.File]::ReadAllText((Join-Path $codexProfile 'Save/fixture.sav')) -ne 'codex') { throw 'Profile isolation failed' }
    for ($i=0; $i -lt 7; $i++) {
        $name = 'Diagnose-'+[Guid]::NewGuid().ToString('N')
        Write-ModernJson (Join-Path $managed ($name+'.json')) @{ Number=$i }
        Set-Content -LiteralPath (Join-Path $managed ($name+'.jsonl')) -Value '{"ev":"open","schema":1,"qfreq":3000000}'
    }
    Remove-OldModernReports $managed
    if (@(Get-ModernReports $managed).Count -ne 5) { throw 'Report retention failed' }
    if (@(Get-ChildItem -LiteralPath $managed -File -Filter 'Diagnose-*.jsonl').Count -ne 5) { throw 'Raw log retention failed' }
    foreach ($report in Get-ModernReports $managed) {
        if (!(Test-Path -LiteralPath ([IO.Path]::ChangeExtension($report.FullName,'.jsonl')))) { throw 'Report lost its raw log' }
    }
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

# Test discovery independently of Python installations on the runner.
& {
    $script:mockPython = @{ 'py.exe'='fake-py'; 'python.exe'='fake-python' }
    $script:mockMajor = @{ 'fake-py'='3'; 'fake-python'='3' }
    function Get-Command($Name, $CommandType, $ErrorAction) {
        if ($script:mockPython.ContainsKey($Name)) { [pscustomobject]@{ Source=$script:mockPython[$Name] } }
    }
    function Invoke-ModernProcess($Executable,$Arguments) {
        [pscustomobject]@{ ExitCode=0; Output=$script:mockMajor[$Executable]; Error='' }
    }
    $selected=Find-ModernPython
    if ($selected.Executable -ne 'fake-py' -or $selected.Prefix -ne '-3 ') { throw 'Incorrect py.exe selection' }
    $script:mockMajor['fake-py']='2'
    $selected=Find-ModernPython
    if ($selected.Executable -ne 'fake-python' -or $selected.Prefix -ne '') { throw 'Incorrect fallback' }
    $script:mockPython.Remove('py.exe')
    if ((Find-ModernPython).Executable -ne 'fake-python') { throw 'Missing launcher fallback' }
}
$hostExe = (Get-Process -Id $PID).Path
$captured = Invoke-ModernProcess $hostExe '-NoProfile -Command "[Console]::WriteLine(42); [Console]::Error.WriteLine(99); exit 7"'
if ($captured.ExitCode -ne 7 -or $captured.Output.Trim() -ne '42' -or $captured.Error.Trim() -ne '99') {
    throw 'Child process output, error or status was lost'
}
