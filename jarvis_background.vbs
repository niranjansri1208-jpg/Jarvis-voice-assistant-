' Silent Windows background launcher for J.A.R.V.I.S. (no black console window)
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
baseDir = fso.GetParentFolderName(WScript.ScriptFullName)
pythonw = baseDir & "\.venv\Scripts\pythonw.exe"
mainPy = baseDir & "\main.py"

If fso.FileExists(pythonw) Then
    shell.CurrentDirectory = baseDir
    shell.Run """" & pythonw & """ """ & mainPy & """ --tray", 0, False
Else
    shell.Popup "Please run setup_windows11.bat first to install J.A.R.V.I.S.", 6, "J.A.R.V.I.S.", 48
End If
