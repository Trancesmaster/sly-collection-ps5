"""PS5 dashboard icon (sce_sys/icon0.png, 512x512) from the game's own PS3_GAME/ICON0.PNG, the way infamous-ps5's
package_if2.sh makes its art from ICON0 (it uses another project's make_sce_art.py, which is not available here, and
there is no PIL in WSL): pure Python, no packages. The 320x176 icon is scaled (bilinear) to the full width and centred
on an opaque black square.
  usage: sly1_make_icon.py <ICON0.PNG> <out icon0.png> [size, default 512]
Handles 8-bit RGB / RGBA, non-interlaced PNGs (what the PS3 uses).
"""
import struct
import sys
import zlib


def read_png(path):
    d = open(path, "rb").read()
    if d[:8] != b"\x89PNG\r\n\x1a\n":
        sys.exit("not a PNG")
    pos, idat, w = 8, b"", None
    while pos < len(d):
        n, typ = struct.unpack(">I4s", d[pos:pos + 8])
        body = d[pos + 8:pos + 8 + n]
        pos += 12 + n
        if typ == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", body)
            if depth != 8 or ctype not in (2, 6) or inter:
                sys.exit(f"unsupported PNG (depth {depth}, colour type {ctype}, interlace {inter})")
            bpp = 4 if ctype == 6 else 3
        elif typ == b"IDAT":
            idat += body
        elif typ == b"IEND":
            break
    raw = zlib.decompress(idat)
    stride = w * bpp
    rows, prev, i = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[i]
        line = bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        rows.append(line)
        prev = line
    px = [[tuple(r[x * bpp:x * bpp + 3]) + ((r[x * bpp + 3],) if bpp == 4 else (255,)) for x in range(w)] for r in rows]
    return w, h, px


def write_png(path, w, h, rows):
    raw = b"".join(b"\0" + bytes(r) for r in rows)

    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xFFFFFFFF)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    src, dst = sys.argv[1], sys.argv[2]
    size = int(sys.argv[3]) if len(sys.argv) > 3 else 512
    w, h, px = read_png(src)
    sw = size
    sh = max(1, round(h * size / w))
    top = (size - sh) // 2
    rows = [bytearray([0, 0, 0, 255] * size) for _ in range(size)]
    for y in range(sh):
        fy = (y + 0.5) * h / sh - 0.5
        y0 = min(max(int(fy), 0), h - 1)
        y1 = min(y0 + 1, h - 1)
        ty = min(max(fy - y0, 0.0), 1.0)
        out = rows[top + y]
        for x in range(sw):
            fx = (x + 0.5) * w / sw - 0.5
            x0 = min(max(int(fx), 0), w - 1)
            x1 = min(x0 + 1, w - 1)
            tx = min(max(fx - x0, 0.0), 1.0)
            p00, p01, p10, p11 = px[y0][x0], px[y0][x1], px[y1][x0], px[y1][x1]
            al = [(p00[3] * (1 - tx) + p01[3] * tx) * (1 - ty) + (p10[3] * (1 - tx) + p11[3] * tx) * ty]
            a = al[0] / 255.0
            for k in range(3):
                v = (p00[k] * (1 - tx) + p01[k] * tx) * (1 - ty) + (p10[k] * (1 - tx) + p11[k] * tx) * ty
                out[x * 4 + k] = int(round(v * a))   # over the black background
            out[x * 4 + 3] = 255
    write_png(dst, size, size, rows)
    print(f"icon: {src} {w}x{h} -> {dst} {size}x{size}")


main()
