# SPDX-License-Identifier: GPL-3.0-or-later
# Install outside the runner application/checkout; configure ACTIONS_RUNNER_HOOK_JOB_STARTED.
$ErrorActionPreference = 'Stop'

function Stop-RejectedGpuJob {
    # A failed hook alone permits later if:always() steps. Kill the corresponding
    # Worker before returning. RUNNER_WORKSPACE is trusted runner context; this
    # installation uses the default <runner>/_work/<repository> layout.
    param([string]$Reason)
    if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT -or
        [string]::IsNullOrEmpty($env:RUNNER_WORKSPACE)) {
        throw $Reason # Standalone validation, outside a Windows runner.
    }
    $runnerRoot = Split-Path (Split-Path $env:RUNNER_WORKSPACE -Parent) -Parent
    $expectedWorker = [IO.Path]::GetFullPath((Join-Path $runnerRoot 'bin/Runner.Worker.exe'))
    $worker = $null
    while ($null -eq $worker) {
        $ancestorId = $PID
        try {
            for ($depth = 0; $depth -lt 16 -and $ancestorId -ne 0; $depth++) {
                $ancestor = Get-CimInstance Win32_Process -Filter "ProcessId=$ancestorId"
                if ($null -eq $ancestor) { break }
                if ([string]::Equals($ancestor.ExecutablePath, $expectedWorker,
                        [StringComparison]::OrdinalIgnoreCase)) {
                    $candidate = Get-Process -Id $ancestor.ProcessId
                    if ([string]::Equals($candidate.Path, $expectedWorker,
                            [StringComparison]::OrdinalIgnoreCase)) {
                        $worker = $candidate
                        break
                    }
                    $candidate.Dispose()
                }
                $ancestorId = $ancestor.ParentProcessId
            }
        } catch {
            # Discovery is retried below; never return to an unidentified worker.
        }
        if ($null -eq $worker) {
            try {
                # Fall back to this exact installation, never a machine-wide name kill.
                $worker = Get-Process -Name 'Runner.Worker' -ErrorAction SilentlyContinue |
                    Where-Object { [string]::Equals($_.Path, $expectedWorker,
                        [StringComparison]::OrdinalIgnoreCase) } | Select-Object -First 1
            } catch {
                # Stay in quarantine if inspection is unavailable.
            }
        }
        if ($null -eq $worker) {
            Write-Warning 'Cannot locate the rejected job worker; quarantining until it is found.'
            Start-Sleep -Seconds 1
        }
    }
    if ($null -ne $worker) {
        Write-Output 'GPU runner rejected the event; terminating its worker before workflow steps.'
        # Never return to the worker while it is alive, even if termination fails.
        while (-not $worker.HasExited) {
            try {
                $worker.Kill()
                $null = $worker.WaitForExit(5000)
            } catch {
                Write-Warning 'Worker termination failed; quarantining this job until it exits.'
                Start-Sleep -Seconds 1
            }
        }
        $worker.Dispose()
    }
    throw $Reason
}

try {
    if ($env:GITHUB_REPOSITORY -cne 'velislav088/WildfireBG' -or
        $env:GITHUB_EVENT_NAME -cne 'push' -or
        $env:GITHUB_REF -cne 'refs/heads/main') {
        throw 'GPU runner accepts only WildfireBG main pushes.'
    }
    $eventData = Get-Content -LiteralPath $env:GITHUB_EVENT_PATH -Raw | ConvertFrom-Json
    if ($eventData.repository.full_name -cne 'velislav088/WildfireBG' -or
        $eventData.ref -cne 'refs/heads/main' -or
        $null -ne $eventData.pull_request) {
        throw 'GPU runner rejected an unexpected event payload.'
    }
} catch {
    Stop-RejectedGpuJob -Reason $_.Exception.Message
}
Write-Output 'GPU runner event guard accepted the main push.'
