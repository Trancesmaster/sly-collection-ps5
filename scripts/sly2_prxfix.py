#!/usr/bin/env python3
# sly2:prxfix -- idempotent. Usage: sly2_prxfix.py [/root/if2/ps3recomp-fork]
# prx_place_module() registered EVERY entry of a lifted PRX function table at its raw address. The generated tables of
# libsysmodule / liblv2 also hold bogus entries (data words decoded as code) whose addresses lie OUTSIDE the module image
# -- some of them inside the main program's address space (libsysmodule 0x0008456C, liblv2 0x0005E544). Registering them
# overwrote the real game functions at those addresses (ppu_register_function overwrites on a duplicate address).
# Sly 2: func_0008456C ("script entity: start linked entity", called through a vtable) was replaced by a garbage
# function, so the "start child script" message (type-9 action 0x24BDA on the museum security switch) did nothing.
# Fix: only register functions that lie inside [base, base + image_size).
import sys
root = sys.argv[1] if len(sys.argv) > 1 else "/root/if2/ps3recomp-fork"
p = root + "/runtime/prx/prx_loader.c"
s = open(p).read()
TAG = "sly2:prxfix"
if TAG in s:
    print("edits: 0"); sys.exit(0)
old = """        for (uint64_t i = 0; i < m->func_count; i++)
            if (m->funcs[i].func) reg((uint32_t)m->funcs[i].addr, m->funcs[i].func);
    return 1;"""
new = """        for (uint64_t i = 0; i < m->func_count; i++) {
            /* sly2:prxfix -- a function outside the module image is a bogus table entry; registering it at its raw
             * address overwrites a real main-program function with the same address */
            const uint64_t a = m->funcs[i].addr;
            if (a < (uint64_t)m->base || a >= (uint64_t)m->base + m->image_size) continue;
            if (m->funcs[i].func) reg((uint32_t)a, m->funcs[i].func);
        }
    return 1;"""
assert old in s, "prx_place_module body not found"
open(p, "w").write(s.replace(old, new, 1))
print("edits: 1")
