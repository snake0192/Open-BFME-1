Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
script = fso.BuildPath(fso.GetParentFolderName(WScript.ScriptFullName), "ModernLauncher.ps1")
shell.Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File """ & script & """", 0, False
