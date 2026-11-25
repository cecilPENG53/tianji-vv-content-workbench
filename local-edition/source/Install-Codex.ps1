param(
    [string]$ProfileRoot = $env:USERPROFILE,
    [string]$Workspace,
    [string]$Python,
    [ValidateSet('auto', 'codex', 'claude')]
    [string[]]$Host_ = @('auto'),
    [switch]$Upgrade,
    [switch]$ApplyMigration,
    [switch]$NoMigration,
    [switch]$Pause,
    [switch]$NoInstallPython,
    [switch]$CheckOnly
)
# 本脚本需带 UTF-8 BOM 保存，否则 Windows PowerShell 5.1 会把中文读成乱码。
# 名字沿用 Install-Codex.ps1，实际同时支持 Codex 和 Claude Code。
$ErrorActionPreference = 'Stop'
# 中文 Windows 控制台默认 GB2312：AI 助手捕获输出时会乱码，Python 返回的 UTF-8 JSON 也会被解错。统一用 UTF-8。
try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    $OutputEncoding = [System.Text.Encoding]::UTF8
} catch { }
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$report = New-Object System.Collections.Generic.List[string]

function Say($text, $color) {
    if ($color) { Write-Host $text -ForegroundColor $color } else { Write-Host $text }
    $report.Add($text) | Out-Null
}

function Finish($code) {
    try {
        $file = Join-Path $PSScriptRoot '安装体检结果.txt'
        $report | Set-Content -LiteralPath $file -Encoding UTF8
        Write-Host ''
        Write-Host "本次体检和安装记录已保存到：$file"
    } catch { }
    if ($Pause) { Write-Host ''; Read-Host '按回车键关闭窗口' | Out-Null }
    exit $code
}

function Test-Python($exe, $prefix) {
    # 返回 3.10+ 是否可用；占位符、版本过低、不存在都返回 $false。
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
    $globs = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python3*\python.exe'),
        (Join-Path $env:ProgramFiles 'Python3*\python.exe'),
        (Join-Path $env:APPDATA 'uv\python\*\python.exe'),
        (Join-Path $env:USERPROFILE '.pyenv\pyenv-win\versions\*\python.exe')
    )
    foreach ($g in $globs) {
        Get-ChildItem -Path $g -ErrorAction SilentlyContinue | Sort-Object FullName -Descending |
            ForEach-Object { $candidates += , @($_.FullName, @()) }
    }
    foreach ($c in $candidates) {
        if (Test-Python $c[0] $c[1]) { return , $c }
    }
    return $null
}

function Install-PythonAuto {
    # 为当前用户安装 Python 3.12（不需要管理员）。先试 winget，失败再从 python.org 下载官方安装程序并验证签名。
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if ($winget) {
        Say '正在用 winget 安装 Python 3.12（约 1 分钟，请不要关闭窗口）……'
        $saved = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            & $winget.Source install --id Python.Python.3.12 -e --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Host
        } catch { }
        $ErrorActionPreference = $saved
        if (Find-Python) { return }
        Say 'winget 没有装成功，改用 python.org 官方安装程序……'
    }
    $url = 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe'
    $file = Join-Path $env:TEMP 'python-3.12.10-amd64.exe'
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
        Say '正在下载 Python 官方安装程序（约 26 MB）……'
        Invoke-WebRequest -Uri $url -OutFile $file -UseBasicParsing
        $sig = Get-AuthenticodeSignature -FilePath $file
        if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Python Software Foundation') {
            Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue
            Say '下载的安装程序签名校验未通过，已删除，没有运行。' Red
            return
        }
        Say '签名校验通过，正在安装（约 1 分钟）……'
        $p = Start-Process -FilePath $file -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_launcher=0', 'Include_test=0' -Wait -PassThru
        if ($p.ExitCode -ne 0) { Say "Python 安装程序返回错误码 $($p.ExitCode)。" Red }
    } catch {
        Say "自动下载或安装 Python 失败：$($_.Exception.Message)" Red
    } finally {
        Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue
    }
}

function Show-Checks($envResult) {
    foreach ($c in $envResult.checks) {
        if ($c.ok) { Say ("  [通过] {0}：{1}" -f $c.label, $c.detail) Green }
        else {
            Say ("  [需处理] {0}：{1}" -f $c.label, $c.detail) Yellow
            if ($c.fix) { Say ("           办法：{0}" -f $c.fix) Yellow }
        }
    }
}

Say "天机 VV 内容工作台 本地知识库版 · 安装（$(Get-Date -Format 'yyyy-MM-dd HH:mm')）"
Say ''
Say '第一步：环境自检'

# 1. 安装包是否完整解压
$installer = Join-Path $PSScriptRoot 'install.py'
if (-not (Test-Path -LiteralPath $installer) -or -not (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'codex'))) {
    Say '  [需处理] 安装包不完整：没有找到 install.py 或 codex 文件夹。' Red
    Say '           办法：先把压缩包"全部解压"到一个普通文件夹（例如桌面），再双击里面的"双击安装.bat"。不要在压缩包里直接运行。' Red
    Finish 4
}
# 资源管理器直接打开压缩包时会临时解到 Temp\Temp1_xxx.zip\，7-Zip 则是 Temp\7zXXXX\。
if ($PSScriptRoot -match '\\Temp\d+_[^\\]+\.zip(\\|$)' -or $PSScriptRoot -match '\\7z[A-Za-z0-9]{6,}(\\|$)') {
    Say '  [需处理] 安装包看起来是在压缩包预览里直接打开的。' Red
    Say '           办法：先"全部解压"到桌面等普通文件夹，再双击安装。' Red
    Finish 4
}
Say '  [通过] 安装包已解压' Green

# 安装包放得太深时，Python 读取包内文件会超过 Windows 路径长度限制（实测约 290 字符时导入失败）。
$longest = 0
try {
    Get-ChildItem -LiteralPath $PSScriptRoot -Recurse -File -ErrorAction Stop | ForEach-Object {
        if ($_.FullName.Length -gt $longest) { $longest = $_.FullName.Length }
    }
} catch { $longest = 999 }
if ($longest -gt 240) {
    Say "  [需处理] 安装包所在位置太深：包内最长路径 $longest 字符（需要不超过 240）。" Red
    Say '           办法：把整个安装包文件夹移到短一点的位置（例如 C:\tianji 或“下载”文件夹）再安装。' Red
    Finish 4
}
Say "  [通过] 安装包位置：包内最长路径 $longest 字符" Green

# 2. Python 3.10+，缺少就自动静默安装（仅当前用户，不需要管理员）
if ($Python) {
    if (-not (Test-Python $Python @())) {
        Say "  [需处理] 指定的 Python 不可用或低于 3.10：$Python" Red
        Finish 4
    }
    $found = @($Python, @())
} else {
    $found = Find-Python
    if (-not $found -and -not $NoInstallPython) {
        Say '  [自动处理] 没有找到 Python 3.10 或更高版本，现在自动安装 Python 3.12（官方版本，仅当前用户，需联网）。' Yellow
        Install-PythonAuto
        $found = Find-Python
        if ($found) { Say '  [已修复] Python 安装完成' Green }
    }
}
if (-not $found) {
    Say '  [需处理] 没有可用的 Python 3.10 或更高版本，自动安装也没有成功。' Red
    Say '           办法：'
    Say '             1. 打开 https://www.python.org/downloads/windows/ 下载 Python 3.12'
    Say '             2. 安装时务必勾选 "Add python.exe to PATH"'
    Say '             3. 装完关闭本窗口，重新双击"双击安装.bat"'
    Say '           （Windows 自带的 python 命令只是应用商店入口，不算已安装。）'
    Finish 4
}
$exe = $found[0]
$prefix = $found[1]

# 3. 其余检查（安装包校验、磁盘、路径、Codex/Claude Code、写入权限、资料工作区）由 install.py 完成
$vvArgs = @() + $prefix + @('-B', '-X', 'utf8', $installer, '--profile-root', $ProfileRoot, '--upgrade')
foreach ($h in $Host_) { $vvArgs += @('--host', $h) }
if ($Workspace) { $vvArgs += @('--workspace', $Workspace) }
if ($NoMigration) { $vvArgs += '--no-migrate' }
if ($CheckOnly) { $vvArgs += '--check-only' }

$saved = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
$global:LASTEXITCODE = $null
$stdout = & $exe @vvArgs 2>&1 | ForEach-Object { "$_" }
$code = $LASTEXITCODE
$ErrorActionPreference = $saved
$result = $null
try { $result = ($stdout -join "`n") | ConvertFrom-Json } catch { }
# 安装程序没能启动，或者没有返回能读懂的结果：一律当作失败，不能报成功。
if ($null -eq $code) { $code = 5 }
if ($code -eq 0 -and -not $result) { $code = 5 }

if ($result -and $result.environment) { Show-Checks $result.environment }

if ($code -eq 0 -and $result -and $result.installed) {
    Say ''
    Say '第二步：安装完成' Green
    foreach ($t in $result.targets) {
        $label = if ($t.host -eq 'claude') { 'Claude Code' } else { 'Codex' }
        $state = if ($t.existing_preserved) { '已是同一版本，保持不变' } else { '已安装' }
        Say "  $label：$state → $($t.skill_path)"
    }
    Say "  资料工作区：$($result.workspace)"
    $lib = $result.knowledge.library
    if ($lib) { Say "  随包知识库：$($lib.markdown_files) 篇文档、$($lib.section_count) 段可检索正文" }
    if ($result.messages) {
        Say ''
        Say '这次做了什么：'
        foreach ($m in $result.messages) { Say "  - $m" }
    }
    Say ''
    Say '下一步：'
    Say '  1. 完全关闭并重新打开 Codex 或 Claude Code（不重启看不到技能）。'
    Say '  2. 打开上面的"资料工作区"文件夹。'
    Say '  3. 输入开场白：'
    foreach ($t in $result.targets) {
        if ($t.host -eq 'claude') { Say '     Claude Code：/vv-content-workbench-local 先检查本地知识库，再帮我开始创作' }
        else { Say '     Codex：$vv-content-workbench-local 先检查本地知识库，再帮我开始创作' }
    }
    Say '  能做什么、怎么用，见安装包里的《02_使用手册.md》。'
    Finish 0
}
if ($CheckOnly -and $code -eq 0) {
    Say ''
    Say '自检通过，可以安装。' Green
    Finish 0
}

Say ''
if ($result -and $result.requires_migration) {
    Say "没有安装（错误码 $code）：资料需要先升级，而这次关闭了自动升级。" Yellow
} else {
    Say "安装没有完成（错误码 $code）。" Red
    if ($result -and $result.error) { Say "原因：$($result.error)" Red }
}
if ($result -and $result.messages) {
    foreach ($m in $result.messages) { Say "  - $m" }
} elseif (-not ($result -and $result.environment)) {
    Say '详细信息：'
    $stdout | ForEach-Object { Say "  $_" }
}
Say ''
Say '请把这个窗口截图，或把安装包文件夹里的"安装体检结果.txt"发给提供安装包的人。'
Finish $code
