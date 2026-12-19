"""Survey decrypted PS3 ELFs: PT segments, imported system modules (from the .rodata.sceFNID/module name strings
in the sceStub import table), and embedded SPU ELFs (32-bit big-endian SPU executables).
Usage: python3 elfsurvey.py a.elf b.elf ..."""
import re, struct, sys

def segs(b):
    phoff, = struct.unpack_from(">Q", b, 0x20)
    phentsize, phnum = struct.unpack_from(">HH", b, 0x36)
    out = []
    for i in range(phnum):
        t, fl, off, va, pa, fs, ms, al = struct.unpack_from(">IIQQQQQQ", b, phoff + i * phentsize)
        out.append((t, va, fs, ms))
    return out

def imports(b):
    """PS3 PRX import stubs: sys_prx_module_info points to a table of 0x2C-byte import entries whose name_ptr is a
    VA of a module-name string. Simpler and robust: find the module-name strings that appear in the import table
    area by matching known PS3 library naming."""
    names = set(m.decode() for m in re.findall(rb"\0((?:cell|sys|sce|libsre|libgcm|libfs|libnet|libpngdec|libjpgdec|"
                                               rb"libsysutil|libaudio|libio|libspurs|libsync|libmic|libvdec|libadec|libdmux|libpamf|libl10n|libhttp|libssl)"
                                               rb"[A-Za-z0-9_]{1,40})\0", b))
    return sorted(n for n in names if not n.endswith("_") and len(n) > 4)

for path in sys.argv[1:]:
    b = open(path, "rb").read()
    print(f"\n### {path.split('/')[-1]}  ({len(b)/1e6:.1f} MB)")
    for t, va, fs, ms in segs(b):
        if t in (1, 7, 0x60000001, 0x60000002):
            print(f"  seg type={t:#x} va={va:#010x} file={fs/1e6:6.2f} MB mem={ms/1e6:6.2f} MB")
    spu = [m.start() for m in re.finditer(rb"\x7fELF\x01\x02\x01", b)]
    spu = [o for o in spu if struct.unpack_from(">H", b, o + 0x12)[0] == 0x17]  # e_machine 23 = SPU
    print(f"  embedded SPU ELFs: {len(spu)}")
    im = imports(b)
    print(f"  system-library names found ({len(im)}): " + ", ".join(im[:80]))
    tags = [k for k in ("SPURS", "spurs", "cellSpurs", "Edge", "edge", "PhyreEngine", "Bink", "bink", "FMOD", "fmod",
                        "Havok", "havok", "Sanzaru", "sanzaru", "PS2", "ps2", "Emotion", "VU0", "vu0", "VIF", "GS_")
            if k.encode() in b]
    print(f"  notable strings: {', '.join(tags)}")
