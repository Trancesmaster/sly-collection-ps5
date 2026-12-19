#!/bin/bash
# Sly Collection menu's executable-specific numbers for the port (the Sly equivalent of infamous-ps5's tools/if1_map.sh):
# import stubs (-> --code-end), the embedded SPU ELFs, and whether the inFAMOUS-only SPU pieces exist in it.
# Writes only under /root/slymenu/map.  usage: slymenu_map.sh [ELF]  (default EBOOT.elf)
set -e
E=${1:-/root/SlyPS5/games/sly/elf/EBOOT.elf}
TK=/root/if2/ps3recomp-fork
IF=/root/SlyPS5/infamous-ps5
PY=/root/if2/.venv/bin/python
O=/root/slymenu/map
rm -rf $O && mkdir -p $O/out $O/spu
echo "ELF: $E  sha256 $(sha256sum "$E" | cut -c1-16)...  $(stat -c %s "$E") bytes"
$PY $TK/tools/ppu_loader.py "$E" -o $O/out > $O/loader.log 2>&1 || { tail -20 $O/loader.log; exit 1; }
tail -5 $O/loader.log
ls $O/out
$PY $TK/tools/extract_spu_images.py "$E" -o $O/spu > $O/spu.log 2>&1 || true
tail -15 $O/spu.log
python3 - "$O" <<'PYEOF'
import json, sys, glob, os
o = sys.argv[1]
fs = json.load(open(glob.glob(o + "/out/*.functions.json")[0]))
imps = json.load(open(glob.glob(o + "/out/*.imports.json")[0]))
stubs = sorted(int(i["stub"], 16) for i in imps)
print(len(fs), "functions;", len(imps), "imports; first stub", hex(stubs[0]), "last stub", hex(stubs[-1]),
      "-> code end", hex(stubs[-1] + 0x20))
mods = {}
for i in imps:
    mods.setdefault(i.get("module", "?"), 0); mods[i.get("module", "?")] += 1
print("imports by module:", mods)
PYEOF
echo "--- find_spu_elfs.py"
python3 $IF/tools/find_spu_elfs.py "$E" || true
echo "--- SPU images extracted:"; (cd $O/spu && ls -l | awk 'NR>1{print $5, $9}')
echo "--- Sucker Punch job-module magic (C0DEC0DE) / data modules (DA7ABA5E) / wwsjob strings:"
python3 - "$E" <<'PYEOF'
import sys
d = open(sys.argv[1], "rb").read()
for name, pat in (("C0DEC0DE", bytes.fromhex("C0DEC0DE")), ("DA7ABA5E", bytes.fromhex("DA7ABA5E")),
                  ("wwsjob", b"wwsjob"), ("Wws", b"Wws"), ("SPURS", b"SPURS"), ("spurs", b"spurs"),
                  ("bink", b"bink"), ("Bink", b"Bink"), ("taskset", b"taskset"), ("Taskset", b"Taskset")):
    n = d.count(pat); i = d.find(pat)
    print(f"  {name}: {n} hit(s)" + (f", first at file 0x{i:X}" if i >= 0 else ""))
PYEOF
