#!/usr/bin/env python3
"""sly2_camdbg.py: tagged, env-gated (SLY2_CAMDBG=1) diagnostic inside lifted func_0002EDFC (camera spring/clamp update that
writes the camera angle at obj+0x34). Prints the direction vector, the tuning constants and the result whenever the
result is not finite, plus the first few normal calls. Idempotent. Usage: sly2_camdbg.py [root]
"""
import sys, glob
ROOT = sys.argv[1] if len(sys.argv) > 1 else "/root/sly2/infamous2-lle"
TAG = "/* sly2:camdbg */"
FUNC = "void func_0002EDFC(ppu_context* ctx) {\n"
ANCHOR = ("        { uint32_t tmp = vm_read32(ctx->gpr[11] + 0x0); float ftmp; memcpy(&ftmp, &tmp, 4); ctx->fpr[0] = ftmp; }\n"
          "        ctx->fpr[13] = ppu_fp_single(ppu_fmadd_core(ctx->fpr[0], ctx->fpr[13], ctx->fpr[12], 0, 0));\n")
HELPER = r'''%s
#include <stdio.h>
#include <stdlib.h>
static void sly2_camdbg(ppu_context* ctx) {
    static int en = -1; static int n = 0, bad = 0;
    if (en < 0) { const char* e = getenv("SLY2_CAMDBG"); en = (e && *e && *e != '0') ? 1 : 0; }
    if (!en) return;
    uint32_t sp = (uint32_t)ctx->gpr[1], r28 = (uint32_t)ctx->gpr[28], r30 = (uint32_t)ctx->gpr[30], r31 = (uint32_t)ctx->gpr[31];
    float v80[4], vD0[4], k[3];
    for (int i = 0; i < 4; i++) { uint32_t w = vm_read32(sp + 0x80 + 4 * i); memcpy(&v80[i], &w, 4); w = vm_read32(sp + 0xD0 + 4 * i); memcpy(&vD0[i], &w, 4); }
    for (int i = 0; i < 3; i++) { uint32_t w = vm_read32(r28 + 0x5D0 + 4 * i); memcpy(&k[i], &w, 4); }
    int nf = !(ctx->fpr[0] == ctx->fpr[0]) || !(ctx->fpr[13] == ctx->fpr[13]) || !(v80[0] == v80[0]) || !(vD0[0] == vD0[0]) || !(k[0] == k[0]) || !(k[1] == k[1]) || !(k[2] == k[2]);
    if (nf) { if (++bad > 40) return; } else { if (++n > 12) return; }
    float old34; { uint32_t w = vm_read32(r30 + 0x34); memcpy(&old34, &w, 4); }
    fprintf(stderr, "[cd] %%s n=%%d bad=%%d f0=%%g f9..13=%%g %%g %%g %%g %%g v80=%%g %%g %%g %%g vD0(vcall result)=%%g %%g %%g %%g k5D0..=%%g %%g %%g old[r30+34]=%%g r30=%%08X r31=%%08X\n",
        nf ? "BAD" : "ok", n, bad, ctx->fpr[0], ctx->fpr[9], ctx->fpr[10], ctx->fpr[11], ctx->fpr[12], ctx->fpr[13],
        v80[0], v80[1], v80[2], v80[3], vD0[0], vD0[1], vD0[2], vD0[3], k[0], k[1], k[2], old34, r30, r31);
}
''' % TAG
HELPER = HELPER.replace("%%", "%")
TAG2 = "/* sly2:camdbg2 */"
HELPER2 = r'''TAGX
static void sly2_camdbg2(ppu_context* ctx) {
    static int en = -1; static int n = 0, bad = 0;
    if (en < 0) { const char* e = getenv("SLY2_CAMDBG"); en = (e && *e && *e != '0') ? 1 : 0; }
    if (!en) return;
    uint32_t r31 = (uint32_t)ctx->gpr[31];
    float v[4]; for (int i = 0; i < 4; i++) { uint32_t w = vm_read32((uint32_t)ctx->gpr[1] + 0xD0 + 4 * i); memcpy(&v[i], &w, 4); }
    int nf = !(v[0] == v[0]);
    if (nf) { if (++bad > 3) return; } else { if (++n > 2) return; }
    uint32_t vt = vm_read32(r31), d = vm_read32(vt + 0x84), code = vm_read32(d);
    fprintf(stderr, "[cd2] %s obj=%08X vtable=%08X desc=%08X code=%08X vD0=%g %g %g %g\n", nf ? "BAD" : "ok", r31, vt, d, code, v[0], v[1], v[2], v[3]);
    for (int o = 0; o < 0x300; o += 4) { uint32_t w = vm_read32(r31 + o); if ((w & 0x7F800000u) == 0x7F800000u) fprintf(stderr, "[cd2]   obj+0x%X = %08X (nan/inf)\n", o, w); }
    for (int o = 0; o < 0x60; o += 16) { fprintf(stderr, "[cd2]   obj+0x%02X:", o); for (int j = 0; j < 4; j++) { uint32_t w = vm_read32(r31 + o + 4 * j); float f; memcpy(&f, &w, 4); fprintf(stderr, " %08X(%g)", w, (double)f); } fprintf(stderr, "\n"); }
}
'''.replace("TAGX", TAG2)

FUNC3 = "void func_00142FDC(ppu_context* ctx) {" + chr(10)
TAG3 = "/* sly2:camdbg3 */"
HELPER3 = r'''TAGX
static void sly2_camdbg3(ppu_context* ctx) {
    static int en = -1; static int n = 0, bad = 0;
    if (en < 0) { const char* e = getenv("SLY2_CAMDBG"); en = (e && *e && *e != '0') ? 1 : 0; }
    if (!en) return;
    double f1 = ctx->fpr[1];
    int nf = !(f1 == f1) || f1 > 1e30 || f1 < -1e30;
    if (nf) { if (++bad > 6) return; } else { if (++n > 3) return; }
    uint32_t a = (uint32_t)ctx->gpr[3], t = vm_read32(a + 0x140);
    fprintf(stderr, "[cd3] %s f1=%g lr=%08X actor=%08X state[+18A8]=%u sub[+18B0]=%d target[+140]=%08X\n", nf ? "BAD" : "ok", f1, (unsigned)ctx->lr, a, vm_read32(a + 0x18A8), (int)vm_read32(a + 0x18B0), t);
    if (t > 0x10000u && t < 0x50000000u) { fprintf(stderr, "[cd3]   target:"); for (int o = 0; o < 0x40; o += 4) { uint32_t w = vm_read32(t + o); float f; memcpy(&f, &w, 4); fprintf(stderr, " +%02X=%08X(%g)", o, w, (double)f); } fprintf(stderr, "\n"); }
}
'''.replace("TAGX", TAG3)
files = sorted(glob.glob(ROOT + "/recompiled/ppu_recomp_00*.cpp"))
edits = 0
for path in files:
    s = open(path).read()
    if FUNC not in s:
        continue
    o = s
    if TAG not in s:
        s = s.replace(FUNC, HELPER + FUNC, 1)
    if TAG2 not in s:
        s = s.replace(FUNC, HELPER2 + FUNC, 1)
    i = s.find(FUNC)
    j = s.find("\nvoid func_", i + 10)
    body = s[i:j if j > 0 else len(s)]
    if "SLY2_CAMDBG_CALL" not in body:
        k = body.find(ANCHOR)
        if k < 0:
            print("anchor not found in", path); sys.exit(1)
        nb = body[:k] + "        sly2_camdbg(ctx); /* SLY2_CAMDBG_CALL */\n" + body[k:]
        s = s[:i] + nb + s[i + len(body):]
        body = nb
    if "SLY2_CAMDBG2_CALL" not in body:
        k = body.find("        sly2_camdbg(ctx); /* SLY2_CAMDBG_CALL */\n")
        nb = body[:k] + "        sly2_camdbg2(ctx); /* SLY2_CAMDBG2_CALL */\n" + body[k:]
        s = s[:i] + nb + s[i + len(body):]
    if s != o:
        open(path, "w").write(s); edits += 1; print("edited", path)
for path in files:
    s = open(path).read()
    if FUNC3 not in s:
        continue
    o = s
    if TAG3 not in s:
        s = s.replace(FUNC3, HELPER3 + FUNC3, 1)
    if "SLY2_CAMDBG3_CALL" not in s[s.find(FUNC3):s.find(FUNC3) + 300]:
        s = s.replace(FUNC3, FUNC3 + "        sly2_camdbg3(ctx); /* SLY2_CAMDBG3_CALL */\n", 1)
    if s != o:
        open(path, "w").write(s); edits += 1; print("edited", path)
print("edits: %d" % edits)

# ---- probe 4: func_000D86B0 (heading/length/sincos helper whose atan2 result becomes NaN) ----
FUNC4 = "void func_000D86B0(ppu_context* ctx) {" + chr(10)
TAG4 = "/* sly2:camdbg4 */"
HELPER4 = r'''TAGX
static void sly2_camdbg4(ppu_context* ctx, int where) {
    static int en = -1; static int n[4] = {0,0,0,0}, bad[4] = {0,0,0,0};
    if (en < 0) { const char* e = getenv("SLY2_CAMDBG"); en = (e && *e && *e != '0') ? 1 : 0; }
    if (!en) return;
    uint32_t r5 = (uint32_t)ctx->gpr[5], r6 = (uint32_t)ctx->gpr[6], r7 = (uint32_t)ctx->gpr[7], r8 = (uint32_t)ctx->gpr[8], r9 = (uint32_t)ctx->gpr[9];
    float x, y, a, l, p;
    { uint32_t w = vm_read32((uint32_t)ctx->gpr[29]); memcpy(&x, &w, 4); w = vm_read32((uint32_t)ctx->gpr[28]); memcpy(&y, &w, 4);
      w = vm_read32((uint32_t)ctx->gpr[27]); memcpy(&a, &w, 4); w = vm_read32((uint32_t)ctx->gpr[31]); memcpy(&l, &w, 4); w = vm_read32((uint32_t)ctx->gpr[30]); memcpy(&p, &w, 4); }
    double f1 = ctx->fpr[1];
    int nf = !(f1 == f1) || !(x == x) || !(y == y);
    if (nf) { if (++bad[where] > 5) return; } else { if (++n[where] > 3) return; }
    fprintf(stderr, "[cd4] where=%d %s f1=%g f31=%g mem[r29]=%g mem[r28]=%g mem[r27]=%g mem[r31]=%g mem[r30]=%g lr=%08X\n", where, nf ? "BAD" : "ok", f1, ctx->fpr[31], (double)x, (double)y, (double)a, (double)l, (double)p, (unsigned)ctx->lr);
    (void)r5; (void)r6; (void)r7; (void)r8; (void)r9;
}
'''.replace("TAGX", TAG4)
A4 = "        ctx->lr = 0x000D87AC; func_002470C0(ctx); DRAIN_TRAMPOLINE(ctx);\n"
B4 = "        ctx->lr = 0x000D87C0; func_00197AB0(ctx); DRAIN_TRAMPOLINE(ctx);\n"
for path in files:
    s = open(path).read()
    if FUNC4 not in s:
        continue
    o = s
    if TAG4 not in s:
        s = s.replace(FUNC4, HELPER4 + FUNC4, 1)
    if "SLY2_CAMDBG4A" not in s:
        i = s.find(FUNC4); k = s.find(A4, i)
        s = s[:k + len(A4)] + "        sly2_camdbg4(ctx, 1); /* SLY2_CAMDBG4A */\n" + s[k + len(A4):]
        k = s.find(B4, i)
        s = s[:k + len(B4)] + "        sly2_camdbg4(ctx, 2); /* SLY2_CAMDBG4B */\n" + s[k + len(B4):]
    if s != o:
        open(path, "w").write(s); edits += 1; print("edited", path)
print("edits(total): %d" % edits)

# ---- probe 5: func_001952F0 (vector -> azimuth/elevation via func_002470C0 atan2) ----
FUNC5 = "void func_001952F0(ppu_context* ctx) {" + chr(10)
TAG5 = "/* sly2:camdbg5 */"
HELPER5 = r'''TAGX
static void sly2_camdbg5(ppu_context* ctx, int where) {
    static int en = -1; static int n[3] = {0,0,0}, bad[3] = {0,0,0};
    if (en < 0) { const char* e = getenv("SLY2_CAMDBG"); en = (e && *e && *e != '0') ? 1 : 0; }
    if (!en) return;
    uint32_t v = (uint32_t)ctx->gpr[29]; uint32_t w[3]; float f[3];
    for (int i = 0; i < 3; i++) { w[i] = vm_read32(v + 4 * i); memcpy(&f[i], &w[i], 4); }
    double r = ctx->fpr[1];
    int nf = !(r == r);
    if (nf) { if (++bad[where] > 5) return; } else { if (++n[where] > 2) return; }
    fprintf(stderr, "[cd5] where=%d %s result=%g vec@%08X x=%08X(%g) y=%08X(%g) z=%08X(%g) lr=%08X\n", where, nf ? "BAD" : "ok", r, v, w[0], (double)f[0], w[1], (double)f[1], w[2], (double)f[2], (unsigned)ctx->lr);
}
'''.replace("TAGX", TAG5)
A5 = "        ctx->lr = 0x00195320; func_002470C0(ctx); DRAIN_TRAMPOLINE(ctx);\n"
B5 = "        ctx->lr = 0x00195344; func_002470C0(ctx); DRAIN_TRAMPOLINE(ctx);\n"
for path in files:
    s = open(path).read()
    if FUNC5 not in s:
        continue
    o = s
    if TAG5 not in s:
        s = s.replace(FUNC5, HELPER5 + FUNC5, 1)
    if "SLY2_CAMDBG5A" not in s:
        i = s.find(FUNC5); k = s.find(A5, i)
        s = s[:k + len(A5)] + "        sly2_camdbg5(ctx, 1); /* SLY2_CAMDBG5A */\n" + s[k + len(A5):]
        k = s.find(B5, i)
        s = s[:k + len(B5)] + "        sly2_camdbg5(ctx, 2); /* SLY2_CAMDBG5B */\n" + s[k + len(B5):]
    if s != o:
        open(path, "w").write(s); edits += 1; print("edited", path)
print("edits(total5): %d" % edits)

# ---- probe 6: func_0003F2E8 (look-at: vr2=pos, vr3=target, f1/f2 angle offsets) -> func_0019B044 (vec -> yaw/pitch) ----
FUNC6 = "void func_0003F2E8(ppu_context* ctx) {" + chr(10)
TAG6 = "/* sly2:camdbg6b */"
HELPER6 = r'''TAGX
static void sly2_camdbg6(ppu_context* ctx, int where) {
    static int en = -1; static int n = 0, bad = 0; static float in[8]; static double a1, a2; static uint32_t lr0, r25, r27;
    if (en < 0) { const char* e = getenv("SLY2_CAMDBG"); en = (e && *e && *e != '0') ? 1 : 0; }
    if (!en) return;
    if (where == 0) {
        for (int i = 0; i < 4; i++) { uint32_t w = __builtin_bswap32(((uint32_t*)&ctx->vr[2])[i]); memcpy(&in[i], &w, 4); w = __builtin_bswap32(((uint32_t*)&ctx->vr[3])[i]); memcpy(&in[4 + i], &w, 4); }
        a1 = ctx->fpr[1]; a2 = ctx->fpr[2]; lr0 = (uint32_t)ctx->lr; r25 = (uint32_t)ctx->gpr[25]; r27 = (uint32_t)ctx->gpr[27];
        return;
    }
    float y, p; uint32_t sp = (uint32_t)ctx->gpr[1], w0 = vm_read32(sp + 0x70), w1 = vm_read32(sp + 0x74);
    memcpy(&y, &w0, 4); memcpy(&p, &w1, 4);
    int nf = !(y == y) || !(p == p);
    int inan = 0; for (int i = 0; i < 8; i++) if (!(in[i] == in[i])) inan = 1;
    if (nf) { if (++bad > 6) return; } else { if (++n > 3) return; }
    fprintf(stderr, "[cd6] %s yaw=%g pitch=%g f1=%g f2=%g inNaN=%d lr=%08X r25=%08X r27=%08X vr2=(%g,%g,%g,%g) vr3=(%g,%g,%g,%g)\n", nf ? "BAD" : "ok", (double)y, (double)p, a1, a2, inan, lr0, r25, r27, (double)in[0], (double)in[1], (double)in[2], (double)in[3], (double)in[4], (double)in[5], (double)in[6], (double)in[7]);
}
'''.replace("TAGX", TAG6)
A6 = "        ctx->lr = 0x0003F32C; func_0019B044(ctx); DRAIN_TRAMPOLINE(ctx);\n"
for path in files:
    s = open(path).read()
    if FUNC6 not in s:
        continue
    o = s
    if "/* sly2:camdbg6 */" in s:   # migrate older helper revision
        import re
        s = re.sub(r"/\* sly2:camdbg6 \*/.*?(?=void func_0003F2E8)", "", s, count=1, flags=re.S)
    if TAG6 not in s:
        s = s.replace(FUNC6, HELPER6 + FUNC6, 1)
    if "SLY2_CAMDBG6A" not in s:
        i = s.find(FUNC6); k = s.find(A6, i)
        s = s[:k] + "        sly2_camdbg6(ctx, 0); /* SLY2_CAMDBG6A */\n" + s[k:k + len(A6)] + "        sly2_camdbg6(ctx, 1); /* SLY2_CAMDBG6B */\n" + s[k + len(A6):]
    if s != o:
        open(path, "w").write(s); edits += 1; print("edited", path)
print("edits(total6): %d" % edits)

# ---- probe 7: func_0016A120 entry (camera target object r3: floats +0x60,+0x70..+0x78; r4 vectors +0x10,+0x40) ----
FUNC7 = "void func_0016A120(ppu_context* ctx) {" + chr(10)
TAG7 = "/* sly2:camdbg7 */"
HELPER7 = r'''TAGX
static void sly2_camdbg7(ppu_context* ctx) {
    static int en = -1; static int n = 0, bad = 0;
    if (en < 0) { const char* e = getenv("SLY2_CAMDBG"); en = (e && *e && *e != '0') ? 1 : 0; }
    if (!en) return;
    uint32_t o = (uint32_t)ctx->gpr[3], v = (uint32_t)ctx->gpr[4];
    float f[9]; static const int offs[9] = {0x60, 0x70, 0x74, 0x78, 0x80, 0x84, 0x88, 0x8C, 0x90};
    int nf = 0; uint32_t w[9];
    for (int i = 0; i < 9; i++) { w[i] = vm_read32(o + offs[i]); memcpy(&f[i], &w[i], 4); if (!(f[i] == f[i])) nf = 1; }
    float g[8]; uint32_t gw[8];
    for (int i = 0; i < 8; i++) { gw[i] = vm_read32(v + 0x10 + 4 * i); memcpy(&g[i], &gw[i], 4); if (!(g[i] == g[i])) nf = 1; }
    for (int i = 0; i < 4; i++) { uint32_t x = vm_read32(v + 0x40 + 4 * i); float y; memcpy(&y, &x, 4); if (!(y == y)) nf = 1; }
    if (nf) { if (++bad > 4) return; } else { if (++n > 2) return; }
    fprintf(stderr, "[cd7] %s obj=%08X vec=%08X lr=%08X  +60=%g +70=%g +74=%g +78=%g +80=%g +84=%g +88=%g +8C=%g +90=%g | v+10=(%g,%g,%g,%g) v+20=(%g,%g,%g,%g)\n", nf ? "BAD" : "ok", o, v, (unsigned)ctx->lr,
        (double)f[0], (double)f[1], (double)f[2], (double)f[3], (double)f[4], (double)f[5], (double)f[6], (double)f[7], (double)f[8], (double)g[0], (double)g[1], (double)g[2], (double)g[3], (double)g[4], (double)g[5], (double)g[6], (double)g[7]);
}
'''.replace("TAGX", TAG7)
for path in files:
    s = open(path).read()
    if FUNC7 not in s:
        continue
    o = s
    if TAG7 not in s:
        s = s.replace(FUNC7, HELPER7 + FUNC7, 1)
    i = s.find(FUNC7)
    if "SLY2_CAMDBG7" not in s[i:i + 200]:
        s = s[:i + len(FUNC7)] + "        sly2_camdbg7(ctx); /* SLY2_CAMDBG7 */\n" + s[i + len(FUNC7):]
    if s != o:
        open(path, "w").write(s); edits += 1; print("edited", path)
print("edits(total7): %d" % edits)

# ---- probe 8: func_0003D4DC (follow vector: angles [state+0x30]/[+0x34] -> func_0003D40C/func_0019969C -> vector) ----
FUNC8 = "void func_0003D4DC(ppu_context* ctx) {" + chr(10)
TAG8 = "/* sly2:camdbg8 */"
HELPER8 = r'''TAGX
static void sly2_camdbg8(ppu_context* ctx) {
    static int en = -1; static int n = 0, bad = 0;
    if (en < 0) { const char* e = getenv("SLY2_CAMDBG"); en = (e && *e && *e != '0') ? 1 : 0; }
    if (!en) return;
    uint32_t st = (uint32_t)ctx->gpr[27], sp = (uint32_t)ctx->gpr[1];
    uint32_t w[12]; float f[12]; int nf = 0;
    const uint32_t offs[8] = {st + 0x30, st + 0x34, st + 0x10, st + 0x14, sp + 0x70, sp + 0x74, sp + 0x78, sp + 0x7C};
    for (int i = 0; i < 8; i++) { w[i] = vm_read32(offs[i]); memcpy(&f[i], &w[i], 4); if (!(f[i] == f[i])) nf = 1; }
    if (nf) { if (++bad > 5) return; } else { if (++n > 2) return; }
    fprintf(stderr, "[cd8] %s state=%08X ang30=%08X(%g) ang34=%08X(%g) st+10=%g st+14=%g vec70=(%g,%g,%g,%g)\n", nf ? "BAD" : "ok", st, w[0], (double)f[0], w[1], (double)f[1], (double)f[2], (double)f[3], (double)f[4], (double)f[5], (double)f[6], (double)f[7]);
}
'''.replace("TAGX", TAG8)
A8 = "        ctx->lr = 0x0003D528; func_0003D40C(ctx); DRAIN_TRAMPOLINE(ctx);\n"
for path in files:
    s = open(path).read()
    if FUNC8 not in s:
        continue
    o = s
    if TAG8 not in s:
        s = s.replace(FUNC8, HELPER8 + FUNC8, 1)
    if "SLY2_CAMDBG8" not in s:
        i = s.find(FUNC8); k = s.find(A8, i)
        s = s[:k + len(A8)] + "        sly2_camdbg8(ctx); /* SLY2_CAMDBG8 */\n" + s[k + len(A8):]
    if s != o:
        open(path, "w").write(s); edits += 1; print("edited", path)
print("edits(total8): %d" % edits)

# ---- probe 9: func_0002EDFC just before state+0x34 is written (reports a NaN product with all operands) ----
TAG9 = "/* sly2:camdbg9 */"
HELPER9 = r'''TAGX
static void sly2_camdbg9(ppu_context* ctx, int where) {
    static int en = -1; static int bad = 0;
    if (en < 0) { const char* e = getenv("SLY2_CAMDBG"); en = (e && *e && *e != '0') ? 1 : 0; }
    if (!en) return;
    double r = ctx->fpr[0];
    if (r == r) return;
    if (++bad > 5) return;
    uint32_t sp = (uint32_t)ctx->gpr[1]; float v[8], d[4];
    for (int i = 0; i < 4; i++) { uint32_t w = vm_read32(sp + 0x80 + 4 * i); memcpy(&v[i], &w, 4); w = vm_read32(sp + 0xD0 + 4 * i); memcpy(&d[i], &w, 4); }
    fprintf(stderr, "[cd9] NaN where=%d f0=%g f9=%g f10=%g f11=%g f12=%g f13=%g f31(old+34)=%g L(sp80)=(%g,%g,%g,%g) vcall(spD0)=(%g,%g,%g,%g) r31=%08X\n", where, r, ctx->fpr[9], ctx->fpr[10], ctx->fpr[11], ctx->fpr[12], ctx->fpr[13], ctx->fpr[31], (double)v[0], (double)v[1], (double)v[2], (double)v[3], (double)d[0], (double)d[1], (double)d[2], (double)d[3], (unsigned)ctx->gpr[31]);
}
'''.replace("TAGX", TAG9)
FUNC9 = "void func_0002EDFC(ppu_context* ctx) {" + chr(10)
MUL9 = "        ctx->fpr[0] = ppu_fp_single(ppu_fmul(ctx->fpr[10], ctx->fpr[31]));\n"
for path in files:
    s = open(path).read()
    if FUNC9 not in s:
        continue
    o = s
    if TAG9 not in s:
        s = s.replace(FUNC9, HELPER9 + FUNC9, 1)
    i = s.find(FUNC9); j = s.find("\nvoid func_", i + 10); j = j if j > 0 else len(s)
    body = s[i:j]
    if "SLY2_CAMDBG9" not in body:
        parts = body.split(MUL9)
        assert len(parts) == 3, len(parts)
        body = parts[0] + MUL9 + "        sly2_camdbg9(ctx, 1); /* SLY2_CAMDBG9 */\n" + parts[1] + MUL9 + "        sly2_camdbg9(ctx, 2); /* SLY2_CAMDBG9 */\n" + parts[2]
        s = s[:i] + body + s[j:]
    if s != o:
        open(path, "w").write(s); edits += 1; print("edited", path)
print("edits(total9): %d" % edits)
