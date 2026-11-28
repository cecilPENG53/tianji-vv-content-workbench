param(
    [string]$ProfileRoot,
    [string]$Workspace,
    [string]$Python,
    [switch]$Upgrade,
    [switch]$ApplyMigration,
    [switch]$NoMigration,
    [switch]$Json,
    [switch]$Pause,
    [switch]$SwitchEdition
)
# Same installer as Install-Codex.ps1 with Claude Code as the target
# (skill -> ~/.claude/skills/vv-content-workbench, old versions -> ~/.claude/vv-content-workbench-backups).
# Keep this file ASCII only: Windows PowerShell 5.1 misreads non-ASCII scripts that have no UTF-8 BOM.
& (Join-Path $PSScriptRoot 'Install-Codex.ps1') @PSBoundParameters -Target claude
exit $LASTEXITCODE
