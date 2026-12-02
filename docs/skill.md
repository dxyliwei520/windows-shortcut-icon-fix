# 技能卡：Windows 快捷方式小箭头 / 黑块 / 图标消失

> 适用于 Windows 10 / 11。核心结论：用 **24bpp + AND 掩码** 的透明 ICO，
> 别用 32bpp/PNG 帧，否则黑块或图标消失。

## 症状

1. 快捷方式左下角出现**黑色小方块**（本来是箭头位置）
2. 快捷方式**图标整个消失**，只剩文字
3. 改过 `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons\29` 之后出现

## 诊断

```powershell
# 覆盖层是否被改过
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons' -Name 29 -ErrorAction SilentlyContinue

# 桌面快捷方式数量 vs 实际显示的图标（数量对不上 = 绘制失败）
(Get-ChildItem ([Environment]::GetFolderPath('Desktop')) -Filter *.lnk).Count

# Shell 视角的项目数
(New-Object -ComObject Shell.Application).Namespace(0x10).Items().Count
```

## 修复（四步，缺一不可）

1. 删除 `Shell Icons\29`（恢复默认箭头）
2. 清图标缓存（`iconcache*.db` + `ie4uinit -ClearIconCache`）
3. 重置 `HKCU\Software\Microsoft\Windows\Shell\Bags\1\Desktop` 和 `BagMRU`
4. 重启 Explorer

脚本已封装：`fix-desktop-icons.ps1`（加 `-Restore` 则是恢复箭头）。

## 正确去箭头的做法

- ICO：**24bpp、无 alpha、AND 掩码全 1**，尺寸 16/32/48
- 不要包含 256×256 的 BMP 帧（重启后会被判非法）
- 设置 `Shell Icons\29` 指向该 ICO，清缓存后重启 Explorer

生成脚本：`assets/make_blank_ico.py`

## 经验值

| ICO 形式 | 结果 |
|---|---|
| PIL 默认（PNG 帧） | 黑块 |
| BMP 32bpp + alpha=0 | 黑块（重启后更明显） |
| BMP 32bpp 仅 16/32/48 | 黑块 + 图标消失 |
| **BMP 24bpp + mask 0xFF** | ✅ 正常 |

- 黑块会在**重启后复现**（Explorer 渲染路径不同），跑一次修复脚本即可
- 改完必须重启 Explorer 才会重绘
- 免 UAC：把脚本注册成 `RunLevel=Highest` 的计划任务，用 `schtasks /run` 触发
