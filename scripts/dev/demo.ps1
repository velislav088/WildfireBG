# SPDX-License-Identifier: GPL-3.0-or-later
param(
    [ValidateSet('start', 'stop', 'reset', 'status')][string]$Command = 'start',
    [switch]$KeepData
)
$ErrorActionPreference = 'Stop'
$repository = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$pythonPath = Join-Path $repository 'api/.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    Write-Error 'Missing api/.venv. Follow docs/runbook.md prerequisites first.'
    exit 1
}
$demoArguments = @((Join-Path $PSScriptRoot 'local_stack.py'), $Command)
if ($KeepData) { $demoArguments += '--keep-data' }
& $pythonPath @demoArguments
exit $LASTEXITCODE
