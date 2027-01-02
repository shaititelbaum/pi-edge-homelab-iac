# Registers all 4 silent (pythonw.exe) WindowsMonitor Scheduled Tasks:
# Startup (logon), Shutdown (Event 1074), Sleep (Kernel-Power 42), Wake (Power-Troubleshooter 1)
# Prerequisites: copy WindowsMonitor.py + real config.json to %LOCALAPPDATA%\Programs\WindowsMonitor\

$ErrorActionPreference = 'Stop'
$pyw = "$env:LOCALAPPDATA\Programs\Python\Python313\pythonw.exe"
$script = "$env:LOCALAPPDATA\Programs\WindowsMonitor\WindowsMonitor.py"
$sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value

function Register-EventTask($Name, $SubXml, $ArgsStr) {
    $xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
    <EventTrigger>
      <Enabled>true</Enabled>
      <Subscription>$SubXml</Subscription>
    </EventTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author"><UserId>$sid</UserId><LogonType>S4U</LogonType><RunLevel>HighestAvailable</RunLevel></Principal>
  </Principals>
  <Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><Enabled>true</Enabled></Settings>
  <Actions Context="Author"><Exec><Command>$pyw</Command><Arguments>$ArgsStr</Arguments></Exec></Actions>
</Task>
"@
    Register-ScheduledTask -TaskName $Name -Xml $xml -Force | Out-Null
}

# 1. Startup (On Logon)
$actStart = New-ScheduledTaskAction -Execute $pyw -Argument "`"$script`""
$trigStart = New-ScheduledTaskTrigger -AtLogOn
$princ = New-ScheduledTaskPrincipal -UserId $sid -LogonType S4U -RunLevel Highest
Register-ScheduledTask -TaskName 'WindowsMonitor_Startup' -Action $actStart -Trigger $trigStart -Principal $princ -Force | Out-Null

# 2. Shutdown (User32 Event ID 1074)
Register-EventTask 'WindowsMonitor_Shutdown' '&lt;QueryList&gt;&lt;Query Id="0" Path="System"&gt;&lt;Select Path="System"&gt;*[System[Provider[@Name=''User32''] and EventID=1074]]&lt;/Select&gt;&lt;/Query&gt;&lt;/QueryList&gt;' "`"$script`" --event shutdown"

# 3. Sleep (Kernel-Power Event ID 42)
Register-EventTask 'WindowsMonitor_Sleep' '&lt;QueryList&gt;&lt;Query Id="0" Path="System"&gt;&lt;Select Path="System"&gt;*[System[Provider[@Name=''Microsoft-Windows-Kernel-Power''] and EventID=42]]&lt;/Select&gt;&lt;/Query&gt;&lt;/QueryList&gt;' "`"$script`" --event sleep"

# 4. Wake (Power-Troubleshooter Event ID 1)
Register-EventTask 'WindowsMonitor_Wake' '&lt;QueryList&gt;&lt;Query Id="0" Path="System"&gt;&lt;Select Path="System"&gt;*[System[Provider[@Name=''Microsoft-Windows-Power-Troubleshooter''] and EventID=1]]&lt;/Select&gt;&lt;/Query&gt;&lt;/QueryList&gt;' "`"$script`" --event wake"

Get-ScheduledTask -TaskName 'WindowsMonitor*' | Select-Object TaskName, State | Format-Table -AutoSize
