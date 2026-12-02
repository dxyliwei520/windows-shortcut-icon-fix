# Remove Windows shortcut arrows (without black boxes)

One-click removal of the little arrow overlay on desktop shortcuts.
**Key detail: the ICO must be 24bpp with a full AND mask.** 32bpp / PNG-frame
"transparent" icons produce **black squares** or even make shortcut icons disappear.

![before/after](docs/preview.png)

## Quick start

```powershell
# remove arrows
.\fix-desktop-icons.ps1

# restore the default arrows
.\fix-desktop-icons.ps1 -Restore
```

The script self-elevates (HKLM write), then:

1. copies `assets\blank.ico` to `C:\Windows\blank-shortcut-arrow.ico`
2. points `HKLM\...\Explorer\Shell Icons\29` at it
3. clears the icon cache
4. resets the desktop Shell Bags
5. restarts Explorer

## Why black boxes happen

Windows overlay icons are picky about ICO encoding:

| ICO variant | Result |
|---|---|
| PIL default export (PNG frames, multi-size) | ❌ black square |
| Hand-written BMP 32bpp + alpha=0 | ❌ black square (especially after reboot) |
| Hand-written BMP 32bpp, only 16/32/48 | ❌ black square, icons may disappear |
| **Hand-written BMP 24bpp (no alpha) + AND mask 0xFF** | ✅ clean transparency |

With 32bpp, Shell composites using the alpha channel and treats `alpha=0` as opaque
black. 24bpp has no alpha, so it must fall back to the AND mask (1 = transparent),
which is stable.

## Generate your own ICO

```bash
python assets/make_blank_ico.py
```

```python
import struct

def bmp24(w, h):
    row = ((w * 3 + 3) // 4) * 4
    xor = b'\xff' * (row * h)
    bih = struct.pack('<IiiHHIIiiII', 40, w, h * 2, 1, 24, 0, len(xor), 0, 0, 0, 0)
    mrow = ((w + 31) // 32) * 4
    mask = b'\xff' * (mrow * h)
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

Do **not** add a 256×256 BMP frame — it is rejected after a reboot.

## Already broken? (black boxes / missing icons)

Run the script with `-Restore`, or manually:

```powershell
Remove-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons' -Name 29 -Force
Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Windows\Explorer" -Filter 'iconcache*.db' | Remove-Item -Force
ie4uinit.exe -ClearIconCache
Remove-Item 'HKCU:\Software\Microsoft\Windows\Shell\Bags\1\Desktop' -Recurse -Force
Remove-Item 'HKCU:\Software\Microsoft\Windows\Shell\BagMRU' -Recurse -Force
Stop-Process -Name explorer -Force
```

## Run without UAC prompts

Register a `RunLevel=Highest` scheduled task once, then trigger it with `schtasks /run`:

```powershell
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
  -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$PWD\fix-desktop-icons.ps1`""
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" `
  -LogonType Interactive -RunLevel Highest
Register-ScheduledTask -TaskName 'FixDesktopIcons' -Action $action -Principal $principal -Force
```

```bat
schtasks /run /tn "FixDesktopIcons"
```

## Tested on

Windows 11 25H2 (build 26200), 3840×2160 @150%.
Black boxes may reappear after a reboot (Explorer rendering path); re-run the script.

## License

MIT, see [LICENSE](LICENSE).
