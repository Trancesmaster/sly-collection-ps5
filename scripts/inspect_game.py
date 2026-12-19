"""Read-only look at a PS3 game folder: PARAM.SFO fields, executables (SELF/ELF/SPRX) and top-level data layout.
Usage: python inspect_game.py <folder containing PS3_GAME>
Prints nothing from the game's data except names, sizes and header magic."""
import os, struct, sys
from collections import Counter

root = sys.argv[1]
game = os.path.join(root, "PS3_GAME")

def sfo(path):
    b = open(path, "rb").read()
    magic, ver, key_off, data_off, n = struct.unpack_from("<4sIIII", b, 0)
    out = {}
    for i in range(n):
        ko, fmt, ln, mx, do = struct.unpack_from("<HHIII", b, 20 + i * 16)
        k = b[key_off + ko:b.index(b"\0", key_off + ko)].decode()
        raw = b[data_off + do:data_off + do + ln]
        out[k] = struct.unpack("<I", raw)[0] if fmt == 0x404 else raw.rstrip(b"\0").decode("utf-8", "replace")
    return out

p = sfo(os.path.join(game, "PARAM.SFO"))
for k in ("TITLE_ID", "TITLE", "APP_VER", "VERSION", "PS3_SYSTEM_VER", "CATEGORY"):
    print(f"{k:15} {p.get(k)}")

print("\n== executables (header magic) ==")
exe_ext = (".bin", ".self", ".sprx", ".elf", ".prx")
ext_count, ext_size = Counter(), Counter()
total = 0
for dp, dn, fn in os.walk(game):
    for f in fn:
        fp = os.path.join(dp, f)
        sz = os.path.getsize(fp)
        total += sz
        e = os.path.splitext(f)[1].lower()
        ext_count[e] += 1; ext_size[e] += sz
        if e in exe_ext:
            with open(fp, "rb") as h:
                m = h.read(4)
            kind = {b"SCE\0": "SELF (encrypted)", b"\x7fELF": "ELF (decrypted)"}.get(m)
            if kind or f.upper() == "EBOOT.BIN":
                print(f"{os.path.relpath(fp, root):70} {sz/1e6:9.1f} MB  {kind or m}")

print("\n== USRDIR top level ==")
u = os.path.join(game, "USRDIR")
for n in sorted(os.listdir(u)):
    fp = os.path.join(u, n)
    if os.path.isdir(fp):
        s = sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(fp) for f in fs)
        print(f"  [dir] {n:40} {s/1e9:7.2f} GB")
    else:
        print(f"        {n:40} {os.path.getsize(fp)/1e6:7.1f} MB")

print(f"\n== totals: {total/1e9:.2f} GB ==")
for e, c in ext_count.most_common(15):
    print(f"  {e or '(none)':10} {c:6} files {ext_size[e]/1e9:7.2f} GB")
