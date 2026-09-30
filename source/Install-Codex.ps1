param(
    [string]$ProfileRoot = $env:USERPROFILE,
    [string]$Workspace,
    [string]$Python = 'python',
    [switch]$Upgrade,
    [switch]$ApplyMigration
)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$vvArgs = @('-B', '-X', 'utf8', (Join-Path $PSScriptRoot 'install.py'), '--profile-root', $ProfileRoot)
if ($Workspace) { $vvArgs += @('--workspace', $Workspace) }
if ($Upgrade) { $vvArgs += '--upgrade' }
if ($ApplyMigration) { $vvArgs += '--apply-migration' }
try {
    & $Python @vvArgs
    exit $LASTEXITCODE
} catch {
    Write-Error '无法运行 Python 3.10+。请用 -Python 指定解释器完整路径，再重试。'
    exit 4
}
