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

$launcher = Join-Path $PSScriptRoot "launch_protocol.bat"
$command = 'cmd.exe /c ""{0}" "%1""' -f $launcher

Set-Item -Path $commandKey -Value $command

Write-Host "Video Viewer protocol registered successfully!"
