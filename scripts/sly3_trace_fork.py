#!/usr/bin/env python3
"""sly3_trace_fork.py [/root/if2/ps3recomp-fork]: SLY3_TRACE rect trace in the shared fork (tag ps3:trace, idempotent, default OFF).

Adds a diagnostic that does nothing unless the environment has SLY3_TRACE=1 (the PS5 app: a line in env.txt). With it, for the first
SLY3_TRACE_SECS seconds (default 45) after the first presented frame, the game's log gets one "[sly3trace]" line per presented frame
whose content changed (and every 60th frame otherwise; at most 4000 lines):
  present src=<render size> swap=<swapchain size> fsr=<0/1>   what the host presents (the blit/FSR always covers the whole swapchain)
  d: surf=WxH sc=(x,y,w,h) reg=<SCISSOR h,v regs> vp=<VIEWPORT h,v regs> xf=(translate x,y scale x,y) xN   each distinct draw state of the frame
  clear: mask rect-regs surf xN                                the clears (the engine clears the whole target, whatever the clear rect)
Three edits: rsx_draw_engine.c (helpers + the draw's scissor block + sink_clear) and rsx_vulkan_backend.c (vk_cb_present).
"""
import sys
root = sys.argv[1] if len(sys.argv) > 1 else "/root/if2/ps3recomp-fork"
TAG = "ps3:trace"
pe = root + "/libs/video/rsx_draw_engine.c"
pv = root + "/libs/video/rsx_vulkan_backend.c"
se = open(pe, newline="").read(); sv = open(pv, newline="").read()
TAG2 = "ps3:scissorfull"
A0 = "#define M_SCISSOR_VERTICAL    0x08C4\n"
A1 = "        g.be->set_scissor(g.be->user, sx, sy, sw, sh);\n    }\n    /* Dynamic, and deliberately outside the pipeline key. */\n"
A2 = "    const u32 n_targets = eng_current_target_set(targets);\n    if (s_dtm_n > 1) s_dtm_seq++;"
B0 = "static void vk_cb_present(void* ud, u32 buffer_id)\n{\n    (void)ud; (void)buffer_id;\n    if (!s_vk.device) return;\n"
for name, s, a in (("A0", se, A0), ("A1", se, A1), ("A2", se, A2), ("B0", sv, B0)):
    if TAG in s:
        continue
    if s.count(a) != 1:
        sys.exit("sly3_trace_fork: anchor %s found %d times" % (name, s.count(a)))
HELP = r'''/* ps3:trace -- SLY3_TRACE=1 rect trace (scripts/sly3_trace_fork.py); off unless the env var is set */
typedef struct { u32 sw, sh, hr, vr, sx, sy, swd, sht, vh, vv, tx, ty, kx, ky, n; } ps3_trace_d;
static ps3_trace_d s_ptd[8]; static u32 s_ptdn, s_ptd_over, s_ptc_n, s_ptc_mask, s_ptc_w, s_ptc_h, s_ptc_rh, s_ptc_rv, s_pt_draws;
static pthread_mutex_t s_pt_mx = PTHREAD_MUTEX_INITIALIZER;
static int ps3_trace_on(void) { static int on = -1; if (on < 0) { const char* e = getenv("SLY3_TRACE"); on = e && *e && *e != '0'; } return on; }
static double ps3_trace_t(void) { struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); return (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9; }
static void ps3_trace_draw(u32 sw, u32 sh, u32 hr, u32 vr, u32 sx, u32 sy, u32 swd, u32 sht, u32 vh, u32 vv, u32 tx, u32 ty, u32 kx, u32 ky)
{
    if (!ps3_trace_on()) return;
    pthread_mutex_lock(&s_pt_mx);
    s_pt_draws++;
    const ps3_trace_d k = { sw, sh, hr, vr, sx, sy, swd, sht, vh, vv, tx, ty, kx, ky, 1 };
    u32 i = 0;
    for (; i < s_ptdn; i++) { const ps3_trace_d* d = &s_ptd[i]; if (!memcmp(d, &k, sizeof k - sizeof k.n)) { s_ptd[i].n++; break; } }
    if (i == s_ptdn) { if (s_ptdn < 8) s_ptd[s_ptdn++] = k; else s_ptd_over++; }
    pthread_mutex_unlock(&s_pt_mx);
}
static void ps3_trace_clear(u32 mask, u32 w, u32 h, u32 rh, u32 rv)
{
    if (!ps3_trace_on()) return;
    pthread_mutex_lock(&s_pt_mx);
    s_ptc_n++; s_ptc_mask = mask; s_ptc_w = w; s_ptc_h = h; s_ptc_rh = rh; s_ptc_rv = rv;
    pthread_mutex_unlock(&s_pt_mx);
}
/* called by the Vulkan backend for every presented frame; prints (or not) and resets the per-frame state */
void ps3_trace_present(u32 srcw, u32 srch, u32 dstw, u32 dsth, int fsr);
void ps3_trace_present(u32 srcw, u32 srch, u32 dstw, u32 dsth, int fsr)
{
    if (!ps3_trace_on()) return;
    static double t0 = -1, win = 0; static u32 frame, lines; static char last[1024];
    if (t0 < 0) { t0 = ps3_trace_t(); const char* e = getenv("SLY3_TRACE_SECS"); win = e && atof(e) > 0 ? atof(e) : 45.0;
                  fprintf(stdout, "[sly3trace] on: %.0f s window, one line per changed frame (every 60th otherwise), max 4000 lines\n", win); }
    const double t = ps3_trace_t() - t0;
    frame++;
    pthread_mutex_lock(&s_pt_mx);
    if (t < win && lines < 4000) {
        char b[1024]; int n = snprintf(b, sizeof b, "present src=%ux%u swap=%ux%u fsr=%d draws=%u", srcw, srch, dstw, dsth, fsr, s_pt_draws);
        n = n < 0 ? 0 : n;
        for (u32 i = 0; i < s_ptdn && n < (int)sizeof b - 160; i++) { const ps3_trace_d* d = &s_ptd[i]; float tx, ty, kx, ky;
            memcpy(&tx, &d->tx, 4); memcpy(&ty, &d->ty, 4); memcpy(&kx, &d->kx, 4); memcpy(&ky, &d->ky, 4);
            n += snprintf(b + n, sizeof b - (size_t)n, " | d surf=%ux%u sc=(%u,%u,%u,%u) reg=%08X,%08X vp=%08X,%08X xf=(%.1f,%.1f,%.1f,%.1f) x%u", d->sw, d->sh,
                          d->sx, d->sy, d->swd, d->sht, d->hr, d->vr, d->vh, d->vv, tx, ty, kx, ky, d->n); }
        if (s_ptd_over && n < (int)sizeof b - 40) n += snprintf(b + n, sizeof b - (size_t)n, " | +%u more states", s_ptd_over);
        if (s_ptc_n && n < (int)sizeof b - 120) n += snprintf(b + n, sizeof b - (size_t)n, " | clear mask=%X surf=%ux%u rect=%08X,%08X x%u", s_ptc_mask, s_ptc_w, s_ptc_h, s_ptc_rh, s_ptc_rv, s_ptc_n);
        if (strcmp(b, last) != 0 || frame % 60u == 0) {
            printf("[sly3trace] t=%.2f f=%u %s\n", t, frame, b); fflush(stdout); lines++;
            snprintf(last, sizeof last, "%s", b);
        }
    }
    s_ptdn = 0; s_ptd_over = 0; s_ptc_n = 0; s_pt_draws = 0;
    pthread_mutex_unlock(&s_pt_mx);
}
'''
DRAW = r'''        g.be->set_scissor(g.be->user, sx, sy, sw, sh);
        if (ps3_trace_on()) /* ps3:trace */
            ps3_trace_draw(g.surfaces[target].w, g.surfaces[target].h, h, v, sx, sy, sw, sh,
                           rsx_dsp_reg(&g.rsx, 0x0A00u), rsx_dsp_reg(&g.rsx, 0x0A04u), rsx_dsp_reg(&g.rsx, 0x0A20u), rsx_dsp_reg(&g.rsx, 0x0A24u),
                           rsx_dsp_reg(&g.rsx, 0x0A30u), rsx_dsp_reg(&g.rsx, 0x0A34u));
    }
    /* Dynamic, and deliberately outside the pipeline key. */
'''
CLR = r'''    const u32 n_targets = eng_current_target_set(targets);
    if (ps3_trace_on()) /* ps3:trace */
        ps3_trace_clear(mask, n_targets ? g.surfaces[targets[0]].w : 0u, n_targets ? g.surfaces[targets[0]].h : 0u,
                        rsx_dsp_reg(&g.rsx, 0x1D98u), rsx_dsp_reg(&g.rsx, 0x1D9Cu));
    if (s_dtm_n > 1) s_dtm_seq++;'''
PRES = B0 + "    { extern void ps3_trace_present(u32, u32, u32, u32, int);   /* ps3:trace (rsx_draw_engine.c): SLY3_TRACE=1 only */\n" \
       "      ps3_trace_present(s_vk.width, s_vk.height, s_vk.sc_extent.width, s_vk.sc_extent.height, vk_fsr_enabled()); }\n"
if TAG not in se:
    se = se.replace(A0, A0 + HELP, 1).replace(A1, DRAW, 1).replace(A2, CLR, 1)
    open(pe, "w", newline="").write(se)
if TAG not in sv:
    sv = sv.replace(B0, PRES, 1)
    open(pv, "w", newline="").write(sv)
# second, separate switch: SLY3_SCISSOR_FULL=1 treats a guest scissor that is within 4 px of the whole surface as the whole surface
# (the Sly 3 rain intro sets 1278x717 for some draws; PC trace). Off unless the env var is set.
se = open(pe, newline="").read()
B1 = "        g.be->set_scissor(g.be->user, sx, sy, sw, sh);\n        if (ps3_trace_on()) /* ps3:trace */\n"
if TAG2 not in se:
    if se.count(B1) != 1:
        sys.exit("sly3_trace_fork: scissor anchor found %d times" % se.count(B1))
    SC = ("        { static int sf = -1; if (sf < 0) { const char* e = getenv(\"SLY3_SCISSOR_FULL\"); sf = e && *e && *e != '0'; }   /* ps3:scissorfull */\n"
          "          if (sf && sx == 0 && sy == 0 && sw + 4u >= g.surfaces[target].w && sh + 4u >= g.surfaces[target].h) { sw = g.surfaces[target].w; sh = g.surfaces[target].h; s_ct_sc[2] = sw; s_ct_sc[3] = sh; } }\n")
    se = se.replace(B1, SC + B1, 1)
    open(pe, "w", newline="").write(se)
print("sly3_trace_fork: applied")
