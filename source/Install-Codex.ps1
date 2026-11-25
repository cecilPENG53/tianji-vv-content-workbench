param(
    [string]$ProfileRoot = $env:USERPROFILE,
    [string]$Workspace,
    [string]$Python,
    [Alias('Host')]
    [ValidateSet('codex', 'claude', 'auto')]
    [string[]]$Target = @('codex'),
    [switch]$Upgrade,
    [switch]$ApplyMigration,
    [switch]$NoMigration,
    [switch]$Json,
    [switch]$Pause
)
# 本脚本需带 UTF-8 BOM 保存，否则 Windows PowerShell 5.1 会把中文读成乱码。
# 名字沿用 Install-Codex.ps1；-Target claude 装到 Claude Code，-Target auto 检测到哪个装哪个。
# 已装有旧版本时默认升级（旧版本移到备份目录）；给了 -Workspace 且资料是旧格式时默认自动升级资料，-NoMigration 关闭。
# -Upgrade、-ApplyMigration 是旧写法，现在是默认行为，写不写都一样。
$ErrorActionPreference = 'Stop'
# 中文 Windows 控制台默认不是 UTF-8：不统一的话，Python 返回的中文会被读成乱码。
try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    $OutputEncoding = [System.Text.Encoding]::UTF8
} catch { }
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'

function Say($text, $color) {
    if ($Json) { return }
    if ($color) { Write-Host $text -ForegroundColor $color } else { Write-Host $text }
}

function Finish($code) {
    if ($Pause) { Write-Host ''; Read-Host '按回车键关闭窗口' | Out-Null }
    exit $code
}

function Test-Python($exe, $prefix) {
    # 3.10 及以上才算可用；应用商店占位符、版本过低、不存在都返回 $false。
    $saved = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $out = & $exe @prefix -c "import sys;print(sys.version_info[0]*100+sys.version_info[1])" 2>$null
        if ($LASTEXITCODE -eq 0 -and "$out".Trim() -match '^\d+$' -and [int]"$out".Trim() -ge 310) { return $true }
    } catch { }
    finally { $ErrorActionPreference = $saved }
    return $false
}

function Find-Python {
    $candidates = @()
    foreach ($name in 'python', 'python3') {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) { $candidates += , @($cmd.Source, @()) }
    }
    $py = Get-Command 'py' -ErrorAction SilentlyContinue
    if ($py) { $candidates += , @($py.Source, @('-3')) }
    $globs = @()
    if ($env:LOCALAPPDATA) { $globs += (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python3*\python.exe') }
    if ($env:ProgramFiles) { $globs += (Join-Path $env:ProgramFiles 'Python3*\python.exe') }
    if ($env:APPDATA) { $globs += (Join-Path $env:APPDATA 'uv\python\*\python.exe') }
    if ($env:USERPROFILE) { $globs += (Join-Path $env:USERPROFILE '.pyenv\pyenv-win\versions\*\python.exe') }
    foreach ($g in $globs) {
        Get-ChildItem -Path $g -ErrorAction SilentlyContinue | Sort-Object FullName -Descending |
            ForEach-Object { $candidates += , @($_.FullName, @()) }
    }
    foreach ($c in $candidates) {
        if (Test-Python $c[0] $c[1]) { return , $c }
    }
    return $null
}

$labels = @{ codex = 'Codex'; claude = 'Claude Code'; auto = '自动检测（Codex 和 Claude Code，检测到哪个装哪个）' }
Say "天机 VV 内容工作台 · 安装（$(Get-Date -Format 'yyyy-MM-dd HH:mm')）"
Say ("安装目标：" + (($Target | ForEach-Object { $labels[$_] }) -join '、'))

$installer = Join-Path $PSScriptRoot 'install.py'
if (-not (Test-Path -LiteralPath $installer) -or -not (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'codex'))) {
    Say '安装包不完整：没有找到 install.py 或 codex 文件夹。什么都没有安装。' Red
    Say '办法：先把压缩包全部解压到一个普通文件夹（例如桌面），再运行里面的安装脚本，不要在压缩包里直接运行。' Red
    Finish 4
}

if ($Python) {
    if (-not (Test-Python $Python @())) {
        Say "指定的 Python 不可用或低于 3.10：$Python。什么都没有安装。" Red
        Finish 4
    }
    $found = @($Python, @())
} else {
    $found = Find-Python
}
if (-not $found) {
    Say '没有找到 Python 3.10 或更高版本。什么都没有安装，资料也没有动。' Red
    Say '办法：'
    Say '  1. 打开 https://www.python.org/downloads/windows/ 下载 Python 3.12，安装时勾选 Add python.exe to PATH。'
    Say '  2. 装完关闭本窗口，重新运行安装。已经装在别处的，用 -Python 指定 python.exe 的完整路径。'
    Say '  （Windows 自带的 python 命令只是应用商店入口，不算已安装。）'
    Finish 4
}
$exe = $found[0]
$prefix = $found[1]
Say "Python：$exe"

$vvArgs = @() + $prefix + @('-B', '-X', 'utf8', $installer, '--profile-root', $ProfileRoot, '--upgrade')
foreach ($t in $Target) { $vvArgs += @('--host', $t) }
if ($Workspace) { $vvArgs += @('--workspace', $Workspace) }
if ($NoMigration) { $vvArgs += '--no-migrate' }

if ($Json) {
    # 原样输出 install.py 的 JSON（成功在标准输出，失败在标准错误），给脚本和 AI 助手解析用。
    $ErrorActionPreference = 'Continue'
    $global:LASTEXITCODE = $null
    & $exe @vvArgs
    if ($null -eq $LASTEXITCODE) { Finish 5 }
    Finish $LASTEXITCODE
}

$saved = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
$global:LASTEXITCODE = $null
$output = & $exe @vvArgs 2>&1 | ForEach-Object { "$_" }
$code = $LASTEXITCODE
$ErrorActionPreference = $saved
$result = $null
try { $result = ($output -join "`n") | ConvertFrom-Json } catch { }
# 安装程序没能启动，或者没有返回能读懂的结果：一律当作失败，不能报成功。
if ($null -eq $code) { $code = 5 }
if ($code -eq 0 -and -not ($result -and $result.installed)) { $code = 5 }

Say ''
if ($code -eq 0 -and $result -and $result.installed) {
    Say '安装完成。' Green
} elseif ($result -and $result.requires_migration) {
    Say "没有安装（错误码 $code）：资料需要先升级，而这次关闭了自动升级。" Yellow
} else {
    Say "安装没有完成（错误码 $code）。" Red
    if ($result -and $result.error) { Say "原因：$($result.error)" Red }
}
if ($result -and $result.messages) {
    foreach ($m in $result.messages) { Say "  - $m" }
} elseif (-not ($code -eq 0 -and $result)) {
    Say '详细信息：'
    $output | ForEach-Object { Say "  $_" }
}
if ($code -ne 0) {
    Say ''
    Say '请把这个窗口里的文字截图或复制下来，发给提供安装包的人。'
}
Finish $code
