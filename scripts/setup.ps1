param([string]$Python = '3.12')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$uvCommand = Get-Command uv -ErrorAction SilentlyContinue
$uvExecutable = if ($uvCommand) { $uvCommand.Source } else { Join-Path $env:USERPROFILE '.local\bin\uv.exe' }
if (-not (Test-Path -LiteralPath $uvExecutable)) { throw 'UV is required. Install UV using its official instructions and reopen PowerShell.' }
$nodeCommand = Get-Command node -ErrorAction SilentlyContinue
if (-not $nodeCommand) { throw 'Node.js 24 LTS is required.' }
$nodeVersion = & node -p 'parseInt(process.versions.node)'
if ($nodeVersion -ne '24') { throw 'Use Node.js 24 LTS for this locked project.' }
$env:UV_CACHE_DIR = Join-Path $projectRoot '.tooling\uv-cache'
$env:npm_config_cache = Join-Path $projectRoot '.tooling\npm-cache'
& $uvExecutable sync --directory (Join-Path $projectRoot 'backend') --locked --python $Python
if ($LASTEXITCODE -ne 0) { throw 'Backend setup failed.' }
Push-Location (Join-Path $projectRoot 'frontend')
try {
    & npm.cmd ci --no-fund --no-audit
    if ($LASTEXITCODE -ne 0) { throw 'Frontend setup failed.' }
} finally { Pop-Location }
Write-Output 'Setup complete. Start with: backend\.venv\Scripts\python.exe scripts\dev.py'
