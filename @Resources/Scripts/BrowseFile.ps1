# BrowseFile.ps1 (X2UI 4): a Windows file picker for X2ui Settings > QUICK LAUNCH APPS. Prints the chosen path (nothing if cancelled).
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Windows.Forms
$owner = New-Object System.Windows.Forms.Form -Property @{ TopMost = $true; ShowInTaskbar = $false; WindowState = 'Minimized' }
$d = New-Object System.Windows.Forms.OpenFileDialog
$d.Title = 'Quick Launch: pick a program or file'
$d.Filter = 'Programs and shortcuts|*.exe;*.lnk;*.url;*.bat;*.cmd|All files|*.*'
$d.InitialDirectory = [Environment]::GetFolderPath('ProgramFiles')
if ($d.ShowDialog($owner) -eq [System.Windows.Forms.DialogResult]::OK) { $d.FileName }
$owner.Dispose()
