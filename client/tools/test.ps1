# 沙盒反应炉 无头冒烟：编译后在 UiDriver 下跑几帧再退出。
#
# 判据：exe 编译得过、帧循环不崩、POWDER 冒烟标记能让程序跑满若干帧
# 自行退出（顺带验证资源查找路径通不通）。GUI 游戏没有断言式用例套件，
# 这里以"进程按脚本正常退出 + 输出冒烟标记"为通过条件。
param(
    [string]$Compiler = $env:ZANC,
    [string]$PackageProject = '',
    [int]$TimeoutSeconds = 90
)
$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$repo = Split-Path -Parent $project
if (-not $Compiler) {
    $local = if ($env:ZAN_HOME) { Join-Path $env:ZAN_HOME 'build/zanc.exe' } else { '' }
    if ($local -and (Test-Path $local)) { $Compiler = $local } else { $Compiler = (Get-Command zanc -ErrorAction Stop).Source }
}
if (-not $PackageProject) { if ($env:ZAN_HOME) { $PackageProject = $env:ZAN_HOME } else { throw '需要 $env:ZAN_HOME 指向 zan-lang 仓库（公共包在它的 packages/ 下）' } }
$out = Join-Path $repo 'build/powder'
& (Join-Path $PSScriptRoot 'build.ps1') -Compiler $Compiler -PackageProject $PackageProject -Output $out
$exe = Join-Path $out 'Powder.exe'
if (-not (Test-Path $exe)) { throw "缺少可执行文件：$exe" }
# 冒烟标记：跑满 N 帧后程序自行退出（不走 UiDriver 脚本，避免桌面事件污染）
$env:POWDER_SMOKE = '1'
$env:POWDER_FRAMES = '90'
$log = Join-Path $out 'powder_smoke.log'
if (Test-Path $log) { Remove-Item $log -Force }
$proc = Start-Process -FilePath $exe -WorkingDirectory $out -PassThru -WindowStyle Hidden `
    -RedirectStandardOutput $log -RedirectStandardError (Join-Path $out 'powder_smoke.err')
if (-not $proc.WaitForExit($TimeoutSeconds * 1000)) {
    $proc.Kill()
    throw "无头冒烟超时：应用没在 $TimeoutSeconds 秒内退出"
}
if ($proc.ExitCode -ne 0) { throw "无头冒烟失败：exit=$($proc.ExitCode)" }
if (-not (Select-String -Path $log -Pattern 'POWDER_SMOKE_OK' -Quiet)) {
    throw "无头冒烟未收尾（缺 POWDER_SMOKE_OK）：$log"
}
Write-Host "powder_SMOKE_OK"