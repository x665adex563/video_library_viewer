$protocolKey = "HKCU:\Software\Classes\videoviewer"

New-Item -Path $protocolKey -Force | Out-Null
Set-Item -Path $protocolKey -Value "URL:Video Viewer Protocol"

New-ItemProperty `
    -Path $protocolKey `
    -Name "URL Protocol" `
    -Value "" `
    -PropertyType String `
    -Force | Out-Null

$commandKey = "$protocolKey\shell\open\command"

New-Item -Path $commandKey -Force | Out-Null

$pythonw = (Get-Command pyw.exe -ErrorAction Stop).Source
$script = Join-Path $PSScriptRoot "app\protocol_handler.py"
$command = '"{0}" "{1}" "%1"' -f $pythonw, $script

Set-Item -Path $commandKey -Value $command

Write-Host "Video Viewer protocol registered successfully!"
