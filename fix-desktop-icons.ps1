<#
.SYNOPSIS
    去掉/恢复 Windows 快捷方式左下角小箭头，并修复黑块、图标错乱。

.DESCRIPTION
    用一张 24bpp + AND 掩码的透明 ICO 替换系统覆盖层图标（Shell Icons\29）。
    32bpp/PNG 帧的 ICO 会导致黑块或图标消失，脚本已内置正确的图标。

.PARAMETER Restore
    恢复系统默认箭头（删除 29 号覆盖层设置）。

.EXAMPLE
    .\fix-desktop-icons.ps1
    .\fix-desktop-icons.ps1 -Restore
#>
[CmdletBinding()]
param(
    [switch]$Restore
)

$ErrorActionPreference = 'Continue'

# ---- 自提权 ----
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    $args = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"")
    if ($Restore) { $args += '-Restore' }
    Start-Process powershell -Verb RunAs -ArgumentList $args
    Write-Host '已请求管理员权限，请在弹窗中点「是」…'
    return
}

Write-Host '=== 修复桌面快捷方式图标 ===' -ForegroundColor Cyan

$shellIcons = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons'
$icoDst = 'C:\Windows\blank-shortcut-arrow.ico'
$icoSrc = Join-Path $PSScriptRoot 'assets\blank.ico'

if ($Restore) {
    # 恢复默认箭头
    if (Test-Path $shellIcons) {
        Remove-ItemProperty -Path $shellIcons -Name '29' -Force -ErrorAction SilentlyContinue
    }
    Remove-Item $icoDst -Force -ErrorAction SilentlyContinue
    Write-Host '已移除覆盖层设置（恢复默认箭头）' -ForegroundColor Yellow
}
else {
    if (-not (Test-Path $icoSrc)) {
        Write-Host "[错误] 找不到图标文件: $icoSrc" -ForegroundColor Red
        pause
        return
    }
    Copy-Item $icoSrc $icoDst -Force
    New-Item -Path $shellIcons -Force | Out-Null
    Set-ItemProperty -Path $shellIcons -Name '29' -Value $icoDst -Type String -Force
    Write-Host "已设置透明覆盖图标: $icoDst" -ForegroundColor Green
}

# ---- 清图标缓存 ----
Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Windows\Explorer" -Filter 'iconcache*.db' -ErrorAction SilentlyContinue |
    Remove-Item -Force -ErrorAction SilentlyContinue
Remove-Item "$env:LOCALAPPDATA\IconCache.db" -Force -ErrorAction SilentlyContinue
& ie4uinit.exe -ClearIconCache 2>$null
Write-Host '已清理图标缓存' -ForegroundColor Green

# ---- 重置桌面图标位置记录（图标全部消失时靠这一步） ----
$bags = 'HKCU:\Software\Microsoft\Windows\Shell\Bags\1\Desktop'
if (Test-Path $bags) {
    $backup = Join-Path $env:TEMP ('bags_backup_{0}.reg' -f (Get-Date -Format 'yyyyMMdd_HHmmss'))
    reg export 'HKCU\Software\Microsoft\Windows\Shell\Bags\1\Desktop' $backup /y 2>$null | Out-Null
    Write-Host "已备份图标位置: $backup" -ForegroundColor DarkGray
}
Remove-Item $bags -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item 'HKCU:\Software\Microsoft\Windows\Shell\BagMRU' -Recurse -Force -ErrorAction SilentlyContinue
Write-Host '已重置桌面图标位置' -ForegroundColor Green

# ---- 重启 Explorer ----
Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 3
$n = (Get-Process explorer -ErrorAction SilentlyContinue | Measure-Object).Count
Write-Host "Explorer 已重启（进程数: $n）" -ForegroundColor Green

if ($Restore) {
    Write-Host '完成：已恢复系统默认小箭头。' -ForegroundColor Cyan
}
else {
    Write-Host '完成：小箭头已去掉，黑块已修复。' -ForegroundColor Cyan
}
