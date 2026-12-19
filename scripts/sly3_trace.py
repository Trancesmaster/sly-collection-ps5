#!/usr/bin/env python3
"""sly3_trace.py [infamous2-lle dir]: SLY3_TRACE quad trace in the generated Sly 3 2D batch func_001E4DC0 (tag sly3:trace, idempotent, default OFF).

Needs sly3_barfix.py applied first (it defines sly3_barfix_on). With SLY3_TRACE=1 (env.txt on the PS5), for the first SLY3_TRACE_SECS seconds (default 45)
the log gets "[sly3trace] t=.. quad x|y p=.. dim=.. k=.. scr=.. before=.. after=.." for every distinct 2D-quad vertex whose screen x (or y) lands within 40 px of
either screen edge: p = the quad's own coordinate in the 640x480 HUD space (x: +-426.7 = screen edge), dim = the space's half... (fpr[11] for x, 480 for y), k = the safe-area
factor from the display table (0.95 HD), scr = screen width/height, before = ((p*k)/dim + 0.5)*scr as the game computes it, after = the same with sly3_barfix's rule
(k = 1 when |p| >= dim/2; y is not changed). At most 3000 lines, repeated identical vertices are skipped. Generated Sly 3 tree only; the shared fork is not touched.
"""
import sys, glob
ROOT = sys.argv[1] if len(sys.argv) > 1 else "/root/sly3/infamous2-lle"
TAG = "/* sly3:trace */"
FUNC = "void func_001E4DC0(ppu_context* ctx) {\n"
AX = "        /* sly3:barfix */ if (sly3_barfix_on() && fabs(ctx->fpr[10]) >= 0.5 * ctx->fpr[11]) ctx->fpr[0] = 1.0;\n"
AY = "loc_001E52C4:\n        ctx->fpr[0] = ppu_fp_single(ppu_fmul(ctx->fpr[12], ctx->fpr[0]));\n"
HELPER = r'''%s
#include <time.h>
static int sly3_trace_on(void) { static int on = -1; if (on < 0) { const char* e = getenv("SLY3_TRACE"); on = e && *e && *e != '0'; } return on; }
static void sly3_trace_v(char axis, double p, double dim, double k, double scr)
{
    static double t0 = -1, win; static unsigned lines; static double seen[16][4]; static unsigned ns;
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    const double now = (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9;
    if (t0 < 0) { t0 = now; const char* e = getenv("SLY3_TRACE_SECS"); win = e && atof(e) > 0 ? atof(e) : 45.0; }
    if (now - t0 >= win || lines >= 3000 || dim == 0.0 || scr <= 0.0) return;
    const double before = ((p * k) / dim + 0.5) * scr;
    const double ka = (axis == 'x' && sly3_barfix_on() && fabs(p) >= 0.5 * dim) ? 1.0 : k;
    const double after = ((p * ka) / dim + 0.5) * scr;
    if (!(before < 40.0 || before > scr - 40.0 || after < 40.0 || after > scr - 40.0)) return;
    const double key[4] = { axis == 'x' ? 1.0 : 2.0, p, k, scr };
    for (unsigned i = 0; i < 16 && i < ns; i++) if (!memcmp(seen[i], key, sizeof key)) return;
    memcpy(seen[ns++ & 15u], key, sizeof key);
    printf("[sly3trace] t=%%.2f quad %%c p=%%.2f dim=%%.1f k=%%.3f scr=%%.0f before=%%.1f after=%%.1f\n", now - t0, axis, p, dim, k, scr, before, after);
    fflush(stdout); lines++;
}
''' % TAG
HELPER = HELPER.replace("%%", "%")
PX = "        " + TAG + " if (sly3_trace_on()) sly3_trace_v('x', ctx->fpr[10], ctx->fpr[11], ctx->fpr[0], ctx->fpr[13]);\n"
PY = ("loc_001E52C4:\n"
      "        " + TAG + " if (sly3_trace_on()) { uint32_t hh = vm_read32(ctx->gpr[7] + 0xD4); float hf; memcpy(&hf, &hh, 4);\n"
      "            sly3_trace_v('y', ctx->fpr[0], hf, ctx->fpr[12], (double)vm_read16(ctx->gpr[10] + 0x6)); }\n"
      "        ctx->fpr[0] = ppu_fp_single(ppu_fmul(ctx->fpr[12], ctx->fpr[0]));\n")
done = 0
for fn in sorted(glob.glob(ROOT + "/recompiled/ppu_recomp_*.cpp")):
    s = open(fn, errors="surrogateescape").read()
    i = s.find(FUNC)
    if i < 0:
        continue
    if TAG in s:
        print(fn, "already patched"); continue
    if "sly3_barfix_on" not in s:
        sys.exit("%s: run sly3_barfix.py first" % fn)
    if s.count(AX) != 1 or s.count(AY) != 1:
        sys.exit("%s: anchors found %d / %d times" % (fn, s.count(AX), s.count(AY)))
    s = s.replace(AX, PX + AX).replace(AY, PY)
    i = s.find(FUNC)
    s = s[:i] + HELPER + s[i:]
    open(fn, "w", errors="surrogateescape").write(s)
    print(fn, "patched"); done += 1
print("edits:", done)
