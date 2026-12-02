# 去掉 Windows 快捷方式小箭头（且不出黑块）

一键修复/去除桌面快捷方式左下角的小箭头。**关键点：ICO 必须是 24bpp + AND 掩码**，
用 32bpp/PNG 帧的透明图标会导致**黑块**甚至**快捷方式图标消失**。

![效果](docs/preview.png)

## 快速使用

```powershell
# 去掉小箭头
.\fix-desktop-icons.ps1

# 恢复系统默认箭头
.\fix-desktop-icons.ps1 -Restore
```

脚本会自动请求管理员权限（改 HKLM 必需），然后：

1. 把 `assets\blank.ico` 复制到 `C:\Windows\blank-shortcut-arrow.ico`
2. 设置 `HKLM\...\Explorer\Shell Icons\29` 指向它
3. 清空图标缓存
4. 重置桌面图标位置记录（Shell Bags）
5. 重启 Explorer

> 双击运行请在 PowerShell 里执行，或右键 →「使用 PowerShell 运行」。
> 想完全免 UAC，可参考文末"做成免 UAC 的一键脚本"。

## 为什么会有黑块（重要）

Windows 的覆盖层图标（overlay icon）对 ICO 格式很挑：

| ICO 形式 | 结果 |
|---|---|
| PIL 默认导出（PNG 帧，多尺寸） | ❌ 箭头位置变**黑块** |
| 手写 BMP 32bpp + alpha=0 | ❌ 黑块（重启后尤其明显） |
| 手写 BMP 32bpp，仅 16/32/48 | ❌ 黑块，甚至**图标整体不画** |
| **手写 BMP 24bpp（无 alpha）+ AND 掩码全 1** | ✅ **正常透明，箭头消失** |

原因：32bpp 时 Shell 会按 alpha 通道合成，`alpha=0` 的帧被当成"不透明黑"；
24bpp 没有 alpha，只能走 AND 掩码（bit=1 表示透明），反而稳定。

## 生成自己的透明 ICO

```bash
python assets/make_blank_ico.py
```

核心逻辑（纯标准库）：

```python
import struct

def bmp24(w, h):
    row = ((w * 3 + 3) // 4) * 4
    xor = b'\xff' * (row * h)                 # 24bpp 位图（被掩码遮住）
    bih = struct.pack('<IiiHHIIiiII', 40, w, h * 2, 1, 24, 0, len(xor), 0, 0, 0, 0)
    mrow = ((w + 31) // 32) * 4
    mask = b'\xff' * (mrow * h)               # AND 全 1 = 透明
    return bih + xor + mask

def make_ico(path, sizes=(16, 32, 48)):
    frames = [(s, bmp24(s, s)) for s in sizes]
    head = struct.pack('<HHH', 0, 1, len(frames))
    entries, datas, off = b'', b'', 6 + 16 * len(frames)
    for s, data in frames:
        entries += struct.pack('<BBBBHHII', s, s, 0, 0, 1, 24, len(data), off)
        off += len(data); datas += data
    open(path, 'wb').write(head + entries + datas)
```

注意：
- **不要加 256×256 帧**（BMP 格式的 256 帧会在重启后被判非法）
- 尺寸 16 / 32 / 48 就够

## 已经出现黑块 / 图标消失怎么办

按顺序执行（脚本已全部包含）：

```powershell
# 1) 删除覆盖层设置
Remove-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons' -Name 29 -Force

# 2) 清图标缓存
Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Windows\Explorer" -Filter 'iconcache*.db' | Remove-Item -Force
ie4uinit.exe -ClearIconCache

# 3) 重置桌面图标位置记录（图标"全部消失"的解药）
Remove-Item 'HKCU:\Software\Microsoft\Windows\Shell\Bags\1\Desktop' -Recurse -Force
Remove-Item 'HKCU:\Software\Microsoft\Windows\Shell\BagMRU' -Recurse -Force

# 4) 重启 Explorer
Stop-Process -Name explorer -Force
```

## 做成免 UAC 的一键脚本

新建一个 `RunLevel=Highest` 的计划任务，之后用 `schtasks /run` 触发就不会弹 UAC：

```powershell
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
  -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$PWD\fix-desktop-icons.ps1`""
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" `
  -LogonType Interactive -RunLevel Highest
Register-ScheduledTask -TaskName 'FixDesktopIcons' -Action $action -Principal $principal -Force
```

之后双击一个 .bat：

```bat
schtasks /run /tn "FixDesktopIcons"
```

## 测试环境

- Windows 11 25H2 (build 26200)，3840×2160 @150%
- 重启后黑块会复现，跑一次脚本即恢复 —— 这是 Explorer 的渲染路径差异，无法彻底避免

## 许可

MIT License，见 [LICENSE](LICENSE)。
