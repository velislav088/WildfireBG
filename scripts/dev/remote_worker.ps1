# SPDX-License-Identifier: GPL-3.0-or-later
param(
    [ValidateSet('start', 'stop', 'status', 'install-task', 'remove-task')][string]$Command = 'status',
    [switch]$WhatIf
)
$ErrorActionPreference = 'Stop'
$repository = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$pythonPath = Join-Path $repository 'api/.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath -PathType Leaf)) {
    Write-Error 'Missing api/.venv. Follow the Remote laptop worker section in docs/runbook.md.'
    exit 1
}

$workerArguments = @('-m', 'scripts.dev.remote_worker', $Command)
if ($WhatIf) { $workerArguments += '--what-if' }
Push-Location -LiteralPath $repository
try {
    & $pythonPath @workerArguments
    $result = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $result
