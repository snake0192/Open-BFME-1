@echo off
setlocal
set "BFME_LAUNCHER_DIR=%~dp0."
powershell.exe -NoProfile -Command "$source=(Read-Host 'Pfad zum vorhandenen BFME-Testordner').Trim([char]34); $destination=Join-Path $env:LOCALAPPDATA ('BFME-010-'+[Guid]::NewGuid().ToString('N')); & (Join-Path $env:BFME_LAUNCHER_DIR 'Prepare-Modern010.ps1') -Installation $source -Destination $destination -ChooseResolution -Launch"
pause
