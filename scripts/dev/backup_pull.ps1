# SPDX-License-Identifier: GPL-3.0-or-later
# Pulls the homelab's database dumps to this laptop (only new files, newest -Keep kept).
# `install-task` registers the per-user scheduled task (daily 04:00 and at logon, no admin);
# `remove-task` removes it. Needs the SSH key login to the homelab. The dumps hold run
# metadata: keep the destination folder private.
param(
    [ValidateSet('pull', 'install-task', 'remove-task')][string]$Command = 'pull',
    [string]$Remote = 'velislav@homelab',
    [string]$RemoteDir = '~/WildfireBG/deploy/backups',
    [string]$Destination = (Join-Path $env:USERPROFILE 'WildfireBG-backups'),
    [int]$Keep = 14
)
$ErrorActionPreference = 'Stop'
$TaskName = 'WildfireBG backup pull'

function Install-PullTask {
    $me = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    $arguments = "-NoProfile -ExecutionPolicy RemoteSigned -WindowStyle Hidden -File `"$PSCommandPath`" pull " +
        "-Remote `"$Remote`" -RemoteDir `"$RemoteDir`" -Destination `"$Destination`" -Keep $Keep"
    $action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arguments
    $triggers = @(
        (New-ScheduledTaskTrigger -Daily -At '04:00'),
        (New-ScheduledTaskTrigger -AtLogOn -User $me)
    )
    $principal = New-ScheduledTaskPrincipal -UserId $me -LogonType Interactive -RunLevel Limited
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
        -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $triggers `
        -Principal $principal -Settings $settings -Force | Out-Null
    Write-Output "Task '$TaskName' installed for $me."
}

function Remove-PullTask {
    if (-not (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue)) {
        Write-Output "Task '$TaskName' not installed."
        return
    }
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    Write-Output "Task '$TaskName' removed."
}

function Invoke-Pull {
    New-Item -ItemType Directory -Force -Path $Destination | Out-Null
    $log = Join-Path $Destination 'pull.log'
    function Write-PullLog($m) { Add-Content -Path $log -Value ("{0:u} {1}" -f (Get-Date), $m) }
    try {
        $names = & ssh -o BatchMode=yes -o ConnectTimeout=20 $Remote "ls -1 $RemoteDir/wildfire-*.dump" 2>&1
        if ($LASTEXITCODE -ne 0) { throw "ssh failed: $names" }
        $copied = 0
        foreach ($n in $names) {
            $file = Split-Path -Leaf $n
            $target = Join-Path $Destination $file
            if (-not (Test-Path $target)) {
                & scp -o BatchMode=yes -o ConnectTimeout=20 -q "${Remote}:$RemoteDir/$file" "$target.part"
                if ($LASTEXITCODE -ne 0) {
                    Remove-Item "$target.part" -ErrorAction SilentlyContinue
                    throw "scp failed for $file"
                }
                Move-Item "$target.part" $target
                $copied++
            }
        }
        Get-ChildItem $Destination -Filter 'wildfire-*.dump' | Sort-Object Name -Descending |
            Select-Object -Skip $Keep | Remove-Item
        $kept = @(Get-ChildItem $Destination -Filter 'wildfire-*.dump').Count
        Write-PullLog "ok: $copied new, $kept kept"
        Write-Output "ok: $copied new, $kept kept"
    } catch {
        Write-PullLog "FAILED: $($_.Exception.Message)"
        Write-Output "FAILED: $($_.Exception.Message)"
        exit 1
    }
}

switch ($Command) {
    'install-task' { Install-PullTask }
    'remove-task' { Remove-PullTask }
    default { Invoke-Pull }
}
