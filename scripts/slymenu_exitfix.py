#!/usr/bin/env python3
"""slymenu_exitfix.py: route the Sly Collection menu's sys_game_process_exitspawn2 import to slymenu_exitspawn2 (stubs.cpp).

The menu starts a game by calling the sysPrxForUser import 0x67F9FEDB (stub func_005AC1A0): sys_game_process_exitspawn2(path,
argv, envp, data, data_size, priority, flags). ps3_hle_call prefers the lifted liblv2 export for that NID, which ends in lv2
syscall 26 (unimplemented, returns 0) and leaves the process spinning after "Calling PS3 _Exitspawn()". The generated stub is
patched to call slymenu_exitspawn2 (log the arguments, write $SLYMENU_LAUNCH_FILE, call the PS5 glue's slymenu_launch_hook if
present, else exit). Only the generated tree of the menu is touched, never the shared fork. Tagged, idempotent, redone after a re-lift.
usage: slymenu_exitfix.py [infamous2-lle dir, default /root/slymenu/infamous2-lle]
"""
import sys, glob
ROOT = sys.argv[1] if len(sys.argv) > 1 else "/root/slymenu/infamous2-lle"
TAG = "/* slymenu:exitspawn2 */"
OLD = "void func_005AC1A0(ppu_context* ctx) {\n        ps3_hle_call(0x67F9FEDBu, ctx); return;  /* import stub */\n}\n"
NEW = ("extern \"C\" void slymenu_exitspawn2(ppu_context* ctx);\n"
       "void func_005AC1A0(ppu_context* ctx) {\n        " + TAG + " slymenu_exitspawn2(ctx); return;\n}\n")
n = 0
for fn in sorted(glob.glob(ROOT + "/recompiled/ppu_recomp_*.cpp")):
    s = open(fn, errors="surrogateescape").read()
    if TAG in s:
        print(fn, "already patched"); n += 1; continue
    if OLD in s:
        open(fn, "w", errors="surrogateescape").write(s.replace(OLD, NEW, 1)); print(fn, "patched"); n += 1
if not n:
    sys.exit("slymenu_exitfix: func_005AC1A0 import stub not found")
