# SPDX-License-Identifier: GPL-3.0-or-later
# Install outside the runner application/checkout; configure ACTIONS_RUNNER_HOOK_JOB_STARTED.
$ErrorActionPreference = 'Stop'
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
Write-Output 'GPU runner event guard accepted the main push.'
