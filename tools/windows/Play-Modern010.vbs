Option Explicit
Dim shell, fs, directory, quote
Set shell = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
directory = fs.GetParentFolderName(WScript.ScriptFullName)
quote = Chr(34)
shell.Run "powershell.exe -NoProfile -STA -WindowStyle Hidden -File " & quote & directory & "\ModernLauncher.ps1" & quote, 0, False
