# -*- coding: utf-8 -*-
"""生成可用于 Shell 覆盖层（Shell Icons\\29）的透明 ICO。

要点：必须用 24bpp（无 alpha）+ AND 掩码全 1。
用 32bpp/PNG 帧会被渲染成黑块，甚至导致快捷方式图标消失。
"""
import struct
import os


def bmp_frame_24(w, h):
    row = ((w * 3 + 3) // 4) * 4
    xor = b'\xff' * (row * h)
    bih = struct.pack('<IiiHHIIiiII', 40, w, h * 2, 1, 24, 0, len(xor), 0, 0, 0, 0)
    mrow = ((w + 31) // 32) * 4
    mask = b'\xff' * (mrow * h)
    return bih + xor + mask


def make_ico(path, sizes=(16, 32, 48)):
    frames = [(s, bmp_frame_24(s, s)) for s in sizes]
    head = struct.pack('<HHH', 0, 1, len(frames))
    entries, datas, off = b'', b'', 6 + 16 * len(frames)
    for s, data in frames:
        entries += struct.pack('<BBBBHHII', s, s, 0, 0, 1, 24, len(data), off)
        off += len(data)
        datas += data
    with open(path, 'wb') as f:
        f.write(head + entries + datas)
    print('written', path, os.path.getsize(path), 'bytes')


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blank.ico')
    make_ico(out)
