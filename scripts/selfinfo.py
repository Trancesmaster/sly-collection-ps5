"""Print SELF header info: key revision, header type, app type, and whether an NPDRM (NPD) block is present.
Usage: python3 selfinfo.py file.self ..."""
import struct, sys

APP = {1: "LV0", 2: "LV1", 3: "LV2", 4: "APP", 5: "ISO", 6: "LDR", 8: "NPDRM"}
for path in sys.argv[1:]:
    b = open(path, "rb").read(0x1000)
    magic, ver, key_rev, hdr_type, meta_off, hdr_len, data_len = struct.unpack_from(">4sIHHIQQ", b, 0)
    # extended header follows at 0x20
    ext_ver, ai_off, elf_off, phdr_off, shdr_off, sinfo_off, sver_off, ctrl_off, ctrl_len = struct.unpack_from(">9Q", b, 0x20)
    auth_id, vendor_id, self_type, app_ver = struct.unpack_from(">QIIQ", b, ai_off)
    npd = b.find(b"NPD\0")
    print(f"{path.split('/')[-1]:12} key_rev={key_rev:#x} hdr_type={hdr_type} self_type={APP.get(self_type, self_type)} "
          f"auth_id={auth_id:#018x} vendor={vendor_id:#x} NPD_block={'yes @%#x' % npd if npd >= 0 else 'no'}")
    if npd >= 0:
        v, lic, app_type = struct.unpack_from(">III", b, npd + 4)
        cid = b[npd + 16:npd + 64].split(b"\0")[0].decode(errors="replace")
        print(f"{'':12} NPD version={v} license_type={lic} ({ {1:'network',2:'local',3:'free'}.get(lic,'?') }) "
              f"app_type={app_type:#x} content_id={cid}")
