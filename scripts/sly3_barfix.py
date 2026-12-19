#!/usr/bin/env python3
"""sly3_barfix.py: Sly 3 letterbox bars that do not reach the screen edges (tagged, idempotent, per-game generated code only).

Cause (found on the PC build, 2026-12-13): Sly 3's 2D batch flush func_001E4DC0 maps a quad's x from the 640x480 HUD space to
the screen as ((x' * k) / w + 0.5) * screen_width, where k is a "safe area" factor read from a table in the display struct
(0.90 / 0.95 / 0.95 / 1.01 for SD / ED / HD / 3D). At 720p the factor is 0.95 for every 2D quad, so the cutscene letterbox
bars, which are authored 0.7% WIDER than the screen (x' = +-429.9 of +-426.7), end up 4.3% narrower: x = 27.37 .. 1252.63 of
1280 px, with the scene showing through at the left and right ends (the PS5 photos show the same gaps).
Fix: when a quad's own x' already reaches the screen edge (|x'| >= w/2) the factor is skipped for that vertex (k = 1), so the bars
span the full width. Quads that stay inside the screen (the HUD, text, menus) keep their safe-area scaling, unchanged.
Env SLY3_BARFIX=0 turns it off (default on); read once. Only the generated Sly 3 tree is touched, never the shared fork.

usage: sly3_barfix.py [infamous2-lle dir, default /root/sly3/infamous2-lle]
"""
import sys, glob

ROOT = sys.argv[1] if len(sys.argv) > 1 else "/root/sly3/infamous2-lle"
TAG = "/* sly3:barfix */"
FUNC = "void func_001E4DC0(ppu_context* ctx) {\n"
ANCHOR = ("        { uint32_t tmp = vm_read32(ctx->gpr[9] + 0x8); float ftmp; memcpy(&ftmp, &tmp, 4); ctx->fpr[0] = ftmp; }\n"
          "        ctx->fpr[0] = ppu_fp_single(ppu_fmul(ctx->fpr[10], ctx->fpr[0]));\n")
HELPER = r'''%s
static int sly3_barfix_on(void) {
    static int en = -1;
    if (en < 0) { const char* e = getenv("SLY3_BARFIX"); en = (e && *e == '0') ? 0 : 1; }
    return en;
}
''' % TAG
PATCH = ("        { uint32_t tmp = vm_read32(ctx->gpr[9] + 0x8); float ftmp; memcpy(&ftmp, &tmp, 4); ctx->fpr[0] = ftmp; }\n"
         "        " + TAG + " if (sly3_barfix_on() && fabs(ctx->fpr[10]) >= 0.5 * ctx->fpr[11]) ctx->fpr[0] = 1.0;\n"
         "        ctx->fpr[0] = ppu_fp_single(ppu_fmul(ctx->fpr[10], ctx->fpr[0]));\n")

done = 0
for fn in sorted(glob.glob(ROOT + "/recompiled/ppu_recomp_*.cpp")):
    s = open(fn, errors="surrogateescape").read()
    i = s.find(FUNC)
    if i < 0:
        continue
    if TAG in s:
        print(fn, "already patched")
        continue
    j = s.find("\nvoid func_", i + len(FUNC))
    body = s[i:j if j > 0 else len(s)]
    if body.count(ANCHOR) != 1:
        sys.exit("%s: anchor found %d times in func_001E4DC0, expected 1" % (fn, body.count(ANCHOR)))
    body = body.replace(ANCHOR, PATCH)
    s = s[:i] + HELPER + s[i:i + 0] + body + (s[j:] if j > 0 else "")
    if "#include <stdlib.h>" not in s[:600]:
        s = s.replace("#include <stdio.h>\n", "#include <stdio.h>\n#include <stdlib.h>\n", 1)
    open(fn, "w", errors="surrogateescape").write(s)
    print(fn, "patched")
    done += 1
print("edits:", done)
