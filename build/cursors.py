"""Resize mode's edge cursors: @Resources\\Cursors\\SizeNS.cur and SizeWE.cur, drawn here (a white double arrow with a
black outline, like Windows' own). Rainmeter takes custom cursors only from a skin's @Resources\\Cursors folder, named
with the extension (MouseActionCursorName=SizeNS.cur); its built-in names are just Hand, Text, Help, Busy, Cross and Pen."""
import os, struct
from PIL import Image, ImageDraw
from rm import OUT

N, K = 32, 8   # cursor size; drawn K times larger, then scaled down for smooth edges


def arrow():
    """vertical double arrow, centred, as a polygon in N x N units"""
    c, shaft, head, tip = N / 2, 1.5, 5.5, 3.5      # half widths and the tips' distance from the edge
    neck = tip + 6.0
    return [(c, tip), (c + head, neck), (c + shaft, neck), (c + shaft, N - neck), (c + head, N - neck), (c, N - tip),
            (c - head, N - neck), (c - shaft, N - neck), (c - shaft, neck), (c - head, neck)]


def draw(rotate):
    big = Image.new('RGBA', (N * K, N * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.polygon([(x * K, y * K) for x, y in arrow()], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=K)
    img = big.resize((N, N), Image.LANCZOS)
    return img.rotate(90) if rotate else img


def cur_bytes(img, hx, hy):
    """a .cur file: one 32-bit image with alpha (BMP data, bottom-up, empty AND mask), hotspot hx, hy"""
    px = img.load()
    xor = b''.join(bytes((px[x, y][2], px[x, y][1], px[x, y][0], px[x, y][3])) for y in range(N - 1, -1, -1) for x in range(N))
    mask = b'\x00' * (4 * N)                                   # 32 one-bit pixels per row = 4 bytes, alpha does the work
    bih = struct.pack('<IiiHHIIiiII', 40, N, N * 2, 1, 32, 0, len(xor) + len(mask), 0, 0, 0, 0)
    data = bih + xor + mask
    return struct.pack('<HHH', 0, 2, 1) + struct.pack('<BBBBHHII', N, N, 0, 0, hx, hy, len(data), 22) + data


def build():
    folder = os.path.join(OUT, '@Resources', 'Cursors')
    os.makedirs(folder, exist_ok=True)
    for name, rot in (('SizeNS', False), ('SizeWE', True)):
        open(os.path.join(folder, name + '.cur'), 'wb').write(cur_bytes(draw(rot), N // 2, N // 2))
