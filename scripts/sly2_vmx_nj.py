#!/usr/bin/env python3
"""Tagged, idempotent edit of the shared ps3recomp fork: optional forced VSCR[NJ] (non-Java mode) for VMX ops.

Why: Sly 2's camera computes sqrt(x) as x*rsqrte(x) (Newton idiom, then vcmpeqfp/vand to zero a NaN).
For a denormal x the PS3 (NJ=1: denormal inputs flush to zero) takes rsqrte(0)=inf, 0*inf=NaN, masked to 0.
The recompiled VSCR starts at 0 (NJ off), so the exact 1/sqrt(denormal)=2.4e19 overflows inside the idiom,
yields -inf, and the camera angle becomes NaN (door black screen).

Default is OFF (no behaviour change for Sly 1 / inFAMOUS); enable with env PS3RECOMP_VMX_NJ=1.
Usage: python3 sly2_vmx_nj.py [fork_root]   (second run must print 'edits: 0')
"""
import sys
root = sys.argv[1] if len(sys.argv) > 1 else "/root/if2/ps3recomp-fork"
p = root + "/runtime/ppu/ppu_vmx.h"
s = open(p).read()
TAG = "/* sly2:vmxnj */"
edits = 0
if TAG not in s:
    a = "#define VMX_INL static inline\n"
    assert a in s, "anchor VMX_INL not found"
    add = (a + TAG + "\n#include <stdlib.h>\n"
           "static inline uint32_t vmx_nj_force(void) { static int v = -1; if (v < 0) { const char* e = getenv(\"PS3RECOMP_VMX_NJ\"); v = (e && *e && *e != '0') ? (int)VMX_NJ : 0; } return (uint32_t)v; }\n")
    s = s.replace(a, add, 1); edits += 1
old1 = "return ((vscr & VMX_NJ) && (x & 0x7F800000u) == 0) ? (x & 0x80000000u) : x;"
new1 = "return (((vscr | vmx_nj_force()) & VMX_NJ) && (x & 0x7F800000u) == 0) ? (x & 0x80000000u) : x;"
if old1 in s:
    s = s.replace(old1, new1, 1); edits += 1
old2 = "if (!(vscr & VMX_NJ)) return x;"
new2 = "if (!((vscr | vmx_nj_force()) & VMX_NJ)) return x;"
if old2 in s:
    s = s.replace(old2, new2, 1); edits += 1
if edits:
    open(p, "w").write(s)
print("edits: %d" % edits)
