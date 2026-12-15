# Windows display resolution assistant. Does not change Windows display settings.
[CmdletBinding()]
param([switch]$ListOnly, [switch]$SelfTest)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function New-ResolutionBytes([byte[]]$Bytes, [int]$Width, [int]$Height) {
    if ($Width -lt 640 -or $Width -gt 7680 -or $Height -lt 480 -or $Height -gt 4320 -or $Width -lt $Height) {
        throw 'Aufloesung ausserhalb des experimentellen Bereichs.'
    }
    if ($Bytes.Length -eq 0 -or $Bytes.Length -gt 1048576 -or ($Bytes -contains 0)) {
        throw 'Unbekanntes oder ungueltiges Options.ini-Format; keine Aenderung.'
    }
    # Latin1 is a byte-for-byte mapping, not a recoding of the file.
    $enc = [Text.Encoding]::GetEncoding(28591)
    $text = $enc.GetString($Bytes)
    $bom = ''
    if ($Bytes.Length -ge 3 -and $Bytes[0] -eq 239 -and $Bytes[1] -eq 187 -and $Bytes[2] -eq 191) {
        $bom = $text.Substring(0,3)
        $text = $text.Substring(3)
    }
    $keys = [regex]::Matches($text, '(?im)^[ \t]*Resolution[ \t]*=')
    $pattern = [regex]'(?im)^([ \t]*Resolution[ \t]*=[ \t]*)[0-9]+[ \t]+[0-9]+([ \t]*)(?=\r?$)'
    if ($keys.Count -ne 1 -or $pattern.Matches($text).Count -ne 1) {
        throw 'Resolution fehlt, ist mehrdeutig oder ungueltig; keine Aenderung.'
    }
    # Splice just the matched line, avoiding replacement-string expansion.
    $match = $pattern.Match($text)
    $line = $match.Groups[1].Value + "$Width $Height" + $match.Groups[2].Value
    $new = $text.Substring(0, $match.Index) + $line + $text.Substring($match.Index + $match.Length)
    return ,($enc.GetBytes($bom + $new))
}

function Assert-Regular([string]$Path, [bool]$Directory) {
    $item = Get-Item -LiteralPath $Path -Force
    if (($item.PSIsContainer -ne $Directory) -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Unerwarteter Dateityp: $Path"
    }
}

function Save-Resolution([string]$Path, [int]$Width, [int]$Height) {
    Assert-Regular $Path $false
    $old = [IO.File]::ReadAllBytes($Path)
    $new = New-ResolutionBytes $old $Width $Height
    if ([Convert]::ToBase64String($old) -ceq [Convert]::ToBase64String($new)) {
        return 'Bereits eingestellt; keine Aenderung.'
    }
    $id = [Guid]::NewGuid().ToString('N')
    $temp = "$Path.$id.tmp"
    $backup = "$Path.$id.bak"
    try {
        $stream = [IO.File]::Open($temp, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
        try { $stream.Write($new, 0, $new.Length) } finally { $stream.Dispose() }
        Assert-Regular $Path $false
        if ([Convert]::ToBase64String([IO.File]::ReadAllBytes($Path)) -cne [Convert]::ToBase64String($old)) {
            throw 'Options.ini wurde zwischenzeitlich geaendert. Abbruch.'
        }
        [IO.File]::Replace($temp, $Path, $backup)
        return "Aufloesung gespeichert. Sicherung: $backup"
    } finally {
        if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Force }
    }
}

function Initialize-DisplayApi {
    if ('BfmeDisplayMode' -as [type]) { return }
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class BfmeDisplayMode {
    // DEVMODEW, public structure (220 bytes), no driver-private data.
    [StructLayout(LayoutKind.Explicit, Size=220)]
    public struct Mode {
        [FieldOffset(68)] public ushort Size;
        [FieldOffset(70)] public ushort DriverExtra;
        [FieldOffset(72)] public uint Fields;
        [FieldOffset(172)] public uint Width;
        [FieldOffset(176)] public uint Height;
    }
    [DllImport("user32.dll", CharSet=CharSet.Unicode, ExactSpelling=true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool EnumDisplaySettingsW(string device, int mode, ref Mode data);
    public static Mode Current(string device) {
        Mode data = new Mode();
        data.Size = (ushort)Marshal.SizeOf(typeof(Mode));
        if (!EnumDisplaySettingsW(device, -1, ref data))
            throw new InvalidOperationException("EnumDisplaySettingsW failed: " + device);
        if ((data.Fields & 0x00180000u) != 0x00180000u || data.Width == 0 || data.Height == 0)
            throw new InvalidOperationException("Missing display dimensions: " + device);
        return data;
    }
}
'@
}

function Get-DisplayModes {
    Add-Type -AssemblyName System.Windows.Forms
    Initialize-DisplayApi
    foreach ($screen in [System.Windows.Forms.Screen]::AllScreens) {
        try {
            $mode = [BfmeDisplayMode]::Current($screen.DeviceName)
            [pscustomobject]@{ Device=$screen.DeviceName; Primary=$screen.Primary; Width=[int]$mode.Width; Height=[int]$mode.Height }
        } catch { Write-Warning $_ }
    }
}

function Test-Resolution {
    $enc = [Text.Encoding]::GetEncoding(28591)
    $crlf = [string][char]13 + [char]10
    $lf = [string][char]10
    $prefix = 'Brightness = 50' + $crlf + 'Label = ' + [char]228 + $crlf
    $suffix = $crlf + 'ScrollFactor = 50' + $crlf
    $orig = $enc.GetBytes($prefix + 'Resolution = 1024 768' + $suffix)
    $expected = $enc.GetBytes($prefix + 'Resolution = 1920 1080' + $suffix)
    $actual = New-ResolutionBytes $orig 1920 1080
    if ([Convert]::ToBase64String($actual) -cne [Convert]::ToBase64String($expected)) { throw 'CRLF/byte preservation failed' }
    $bom = [byte[]](239,187,191)
    $actual = New-ResolutionBytes ($bom + $enc.GetBytes("Resolution = 1024 768" + $lf + 'Other = 1')) 2560 1440
    $expectedBom = [byte[]]($bom + $enc.GetBytes("Resolution = 2560 1440" + $lf + 'Other = 1'))
    if ([Convert]::ToBase64String($actual) -cne [Convert]::ToBase64String($expectedBom)) { throw 'BOM/LF preservation failed' }
    foreach ($bad in @('Other = 1', 'Resolution = x y', ('Resolution = 1024 768' + $lf + 'Resolution = 800 600'))) {
        $rejected = $false
        try { [void](New-ResolutionBytes ($enc.GetBytes($bad)) 1920 1080) } catch { $rejected = $true }
        if (!$rejected) { throw 'Invalid or duplicate key accepted' }
    }
    $rejected = $false
    try { [void](New-ResolutionBytes $orig 0 0) } catch { $rejected = $true }
    if (!$rejected) { throw 'Invalid dimensions accepted' }
    $rejected = $false
    try { [void](New-ResolutionBytes ([byte[]](255,254,0,65)) 1920 1080) } catch { $rejected = $true }
    if (!$rejected) { throw 'UTF16 accepted' }
    $dir = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($dir)
    try {
        $ini = Join-Path $dir 'Options.ini'
        [IO.File]::WriteAllBytes($ini, $orig)
        [void](Save-Resolution $ini 1920 1080)
        $backups = @(Get-ChildItem -LiteralPath $dir -Filter '*.bak')
        if ($backups.Count -ne 1) { throw 'Backup missing' }
        if ([Convert]::ToBase64String([IO.File]::ReadAllBytes($backups[0].FullName)) -cne [Convert]::ToBase64String($orig)) { throw 'Backup differs' }
        if ([Convert]::ToBase64String([IO.File]::ReadAllBytes($ini)) -cne [Convert]::ToBase64String($expected)) { throw 'Saved file differs' }
        [void](Save-Resolution $ini 1920 1080)
        if (@(Get-ChildItem -LiteralPath $dir -Filter '*.bak').Count -ne 1) { throw 'No-op created backup' }
    } finally { Remove-Item -LiteralPath $dir -Recurse -Force }
    Initialize-DisplayApi
    if ([Runtime.InteropServices.Marshal]::SizeOf([type][BfmeDisplayMode+Mode]) -ne 220) { throw 'DEVMODE size mismatch' }
    Write-Host 'PASS: byte preservation, BOM, invalid inputs, backup, no-op, DEVMODE size.'
}

try {
    if ($SelfTest) { Test-Resolution; exit 0 }
    $modes = @(Get-DisplayModes)
    if ($modes.Count -eq 0) { throw 'Keine Monitoraufloesung ermittelbar; Options.ini bleibt unveraendert.' }
    Write-Host 'Aktuelle Windows-Aufloesungen (einzelne Monitore):'
    for ($i=0; $i -lt $modes.Count; $i++) {
        $m = $modes[$i]
        $primary = if ($m.Primary) { ' [Hauptmonitor]' } else { '' }
        Write-Host ("{0}: {1} {2} x {3}{4}" -f ($i+1),$m.Device,$m.Width,$m.Height,$primary)
    }
    if ($ListOnly) { exit 0 }
    Write-Host 'Es wird nur die Spielaufloesung geaendert, nicht der Zielmonitor.'
    Write-Host 'Die deutsche Options.ini wird auch von der Originalinstallation verwendet.'
    $n = 0
    if (![int]::TryParse((Read-Host 'Monitor-Nummer (Enter = Abbruch)'), [ref]$n) -or $n -lt 1 -or $n -gt $modes.Count) { exit 0 }
    $selected = $modes[$n-1]
    if ($selected.Width -gt 1920 -or $selected.Height -gt 1080) { Write-Warning 'Hoehere Aufloesung als Full HD ist noch nicht praktisch geprueft.' }
    if ((Read-Host "Resolution = $($selected.Width) $($selected.Height) speichern? (j/N)") -ine 'j') { exit 0 }
    if (Get-Process -Name 'lotrbfme','game' -ErrorAction SilentlyContinue) { throw 'Bitte das Spiel zuerst beenden.' }
    Assert-Regular $env:APPDATA $true
    $profile = Join-Path $env:APPDATA 'Meine Die Schlacht um Mittelerde-Dateien'
    Assert-Regular $profile $true
    $ini = Join-Path $profile 'Options.ini'
    Write-Host (Save-Resolution $ini $selected.Width $selected.Height)
    exit 0
} catch {
    Write-Host "FEHLER: $_" -ForegroundColor Red
    exit 1
}
