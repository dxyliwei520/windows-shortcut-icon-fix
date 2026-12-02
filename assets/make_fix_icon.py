# -*- coding: utf-8 -*-
"""修复图标用的专属图标：深色圆角底 + 绿色刷新箭头 + 小扳手点缀"""
import math
from PIL import Image, ImageDraw

S = 1024
BG1, BG2 = (20, 30, 42), (12, 18, 26)
GREEN = (61, 220, 151, 255)
CYAN = (90, 200, 250, 255)
WHITE = (240, 248, 252, 255)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make():
    img = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(img)
    for y in range(S):
        d.line([(0, y), (S, y)], fill=lerp(BG1, BG2, y / (S - 1)))
    img = img.convert("RGBA")

    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.22), fill=255)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    d = ImageDraw.Draw(out)
    d.rounded_rectangle([2, 2, S - 3, S - 3], radius=int(S * 0.22), outline=(255, 255, 255, 34), width=3)

    # 圆形箭头（刷新）
    cx = cy = S // 2
    r = int(S * 0.28)
    w = int(S * 0.085)
    box = [cx - r, cy - r, cx + r, cy + r]
    d.arc(box, start=305, end=610, fill=GREEN, width=w)
    # 箭头（切向，接在 start=305 处）
    ang = math.radians(305)
    ax, ay = cx + r * math.cos(ang), cy + r * math.sin(ang)
    tang = ang + math.pi / 2          # 切线方向（顺时针）
    L = S * 0.115
    Wd = S * 0.085
    tip = (ax + L * 0.9 * math.cos(tang), ay + L * 0.9 * math.sin(tang))
    back = (ax - L * 0.15 * math.cos(tang), ay - L * 0.15 * math.sin(tang))
    n1 = (back[0] + Wd * math.cos(tang + math.pi / 2), back[1] + Wd * math.sin(tang + math.pi / 2))
    n2 = (back[0] - Wd * math.cos(tang + math.pi / 2), back[1] - Wd * math.sin(tang + math.pi / 2))
    d.polygon([tip, n1, n2], fill=GREEN)

    # 中心小扳手（简化：一根斜杠 + 两个圆头）
    d.line([(cx - int(S * 0.06), cy + int(S * 0.06)),
            (cx + int(S * 0.06), cy - int(S * 0.06))], fill=CYAN, width=int(S * 0.045))
    for dx, dy in ((-0.075, 0.075), (0.075, -0.075)):
        px, py = cx + int(S * dx), cy + int(S * dy)
        rr = int(S * 0.032)
        d.ellipse([px - rr, py - rr, px + rr, py + rr], outline=CYAN, width=int(S * 0.018))
    return out


if __name__ == "__main__":
    img = make()
    path = r"E:\DM软件\工具\fix-icons.ico"
    sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    frames = [img.resize(s, Image.LANCZOS) for s in sizes]
    frames[0].save(path, format="ICO", sizes=sizes, append_images=frames[1:])
    img.resize((256, 256), Image.LANCZOS).save(r"E:\DM软件\工具\fix-icons-preview.png")
    print("ok", path)
