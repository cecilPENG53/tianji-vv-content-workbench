[CmdletBinding()]
param(
    [string]$ProfileRoot = [Environment]::GetFolderPath('UserProfile'),
    [string]$Workspace = ''
)
$ErrorActionPreference = 'Stop'
$skillName = 'vv-content-workbench'
if ([string]::IsNullOrWhiteSpace($ProfileRoot)) { throw 'Cannot locate the user profile. Supply -ProfileRoot explicitly.' }
$profilePath = [IO.Path]::GetFullPath($ProfileRoot)
$sourceSkill = Join-Path $PSScriptRoot 'codex/vv-content-workbench/skills/vv-content-workbench'
$targetSkill = Join-Path $profilePath '.agents/skills/vv-content-workbench'
if ([string]::IsNullOrWhiteSpace($Workspace)) {
    $Workspace = Join-Path $profilePath 'Documents/VV-Content-Workbench'
}
$workspacePath = [IO.Path]::GetFullPath($Workspace)
$utf8 = New-Object System.Text.UTF8Encoding($false)
function Write-JsonFile([string]$Path, $Value) {
    [IO.File]::WriteAllText($Path, ($Value | ConvertTo-Json -Depth 100), $utf8)
}
function Checked-Child([string]$Root, [string]$Relative) {
    $rootFull = [IO.Path]::GetFullPath($Root).TrimEnd([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar)
    $full = [IO.Path]::GetFullPath((Join-Path $rootFull $Relative))
    $prefix = $rootFull + [IO.Path]::DirectorySeparatorChar
    if (-not $full.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe package path.' }
    return $full
}
$manifest = Get-Content -LiteralPath (Join-Path $sourceSkill 'package-manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if ($manifest.name -ne $skillName) { throw 'Unexpected skill package.' }
foreach ($entry in $manifest.files) {
    $filePath = Checked-Child $sourceSkill $entry.path
    if (-not (Test-Path -LiteralPath $filePath -PathType Leaf)) { throw "Package file missing: $($entry.path)" }
    if ((Get-FileHash -LiteralPath $filePath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.sha256) {
        throw "Package checksum mismatch: $($entry.path)"
    }
}
$targetFull = [IO.Path]::GetFullPath($targetSkill)
if ($workspacePath.Equals($targetFull, [StringComparison]::OrdinalIgnoreCase) -or
    $workspacePath.StartsWith($targetFull + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Keep personal records outside the installed skill.'
}
# Inspect all existing targets before making changes.
if (Test-Path -LiteralPath $targetSkill) {
    foreach ($entry in $manifest.files) {
        $existing = Checked-Child $targetSkill $entry.path
        if (-not (Test-Path -LiteralPath $existing -PathType Leaf)) { throw 'A different installation exists. Preserve it and review the upgrade instructions.' }
        if ((Get-FileHash -LiteralPath $existing -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.sha256) {
            throw 'A different installation exists. No existing skill files were replaced.'
        }
    }
}
$markerPath = Join-Path $workspacePath '.vv-workbench.json'
$recordPath = Join-Path $workspacePath 'records'
if (Test-Path -LiteralPath $markerPath) {
    $marker = Get-Content -LiteralPath $markerPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($marker.kind -ne $skillName) { throw 'The target workspace has a different owner.' }
    $latestRecord = Get-ChildItem -LiteralPath $recordPath -File |
        Where-Object { $_.Name -match '^rev_\d{6}\.json$' } | Sort-Object Name | Select-Object -Last 1
    if ($null -eq $latestRecord) { throw 'Workspace marker exists but records are missing.' }
    $current = Get-Content -LiteralPath $latestRecord.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($current.learner_id -ne $marker.learner_id) { throw 'Workspace identity mismatch.' }
} elseif ((Test-Path -LiteralPath $recordPath) -and @(Get-ChildItem -LiteralPath $recordPath -Force).Count -gt 0) {
    throw 'Existing records found without a workspace marker. No personal data was replaced.'
}
if (-not (Test-Path -LiteralPath $targetSkill)) {
    New-Item -ItemType Directory -Path (Split-Path -Parent $targetSkill) -Force | Out-Null
    Copy-Item -LiteralPath $sourceSkill -Destination $targetSkill -Recurse
}
New-Item -ItemType Directory -Path $workspacePath -Force | Out-Null
foreach ($folder in @('records', 'outputs', 'inbox', 'knowledge-local', 'receipts')) {
    New-Item -ItemType Directory -Path (Join-Path $workspacePath $folder) -Force | Out-Null
}
if (-not (Test-Path -LiteralPath $markerPath)) {
    $blank = Get-Content -LiteralPath (Join-Path $sourceSkill 'assets/blank-record.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $blank.learner_id = 'learner-' + [Guid]::NewGuid().ToString('N').Substring(0,12)
    $initialRecord = Join-Path $recordPath 'rev_000000.json'
    Write-JsonFile $initialRecord $blank
    $reread = Get-Content -LiteralPath $initialRecord -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($reread.learner_id -ne $blank.learner_id -or $reread.revision -ne 0) { throw 'Initial record readback failed.' }
    $marker = [ordered]@{
        kind=$skillName; format_version='0.1'; package_version=$manifest.version; learner_id=$blank.learner_id;
        knowledge_access=@{ mode='local_snapshot'; checked_at=$null; library_id='VV-FEISHU'; onboarding_status='not_checked'; onboarding_required=$true; next_action='Follow references/connection-onboarding.md to help the learner connect and verify the knowledge library.' }
    }
    Write-JsonFile $markerPath $marker
}
$agentsPath = Join-Path $workspacePath 'AGENTS.md'
if (-not (Test-Path -LiteralPath $agentsPath)) {
    Copy-Item -LiteralPath (Join-Path $sourceSkill 'assets/workspace-AGENTS.md') -Destination $agentsPath
}
$installed = Get-Content -LiteralPath (Join-Path $targetSkill 'package-manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$finalMarker = Get-Content -LiteralPath $markerPath -Raw -Encoding UTF8 | ConvertFrom-Json
$result = [ordered]@{
    installed=$true; installed_version=$installed.version; skill_path=$targetSkill;
    workspace=$workspacePath; learner_id=$finalMarker.learner_id;
    remote_knowledge_connected=$false;
    next='Open this workspace in Codex. Start a new task and invoke $vv-content-workbench.'
}
$result | ConvertTo-Json -Depth 10
