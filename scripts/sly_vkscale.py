#!/usr/bin/env python3
# vk scale -- idempotent. Usage: sly_vkscale.py [/root/if2/ps3recomp-fork]
# PS3RECOMP_VK_SCALE=1..3 (quarter steps, default 1 = byte-for-byte the old behaviour): higher internal render
# resolution for the Vulkan backend's register-file draw engine (the Vulkan twin of the Metal backend's PS3_RES_SCALE).
# Every colour / depth target the engine creates is vk_psz(guest size); the object keeps the GUEST size in o->w/o->h
# (the engine's contract), only the image extents are scaled. Viewports, scissors, render areas, framebuffers, the
# RT->texture snapshots (depth R32F, RGBA8 copies, stencil plane), the CPU seed upload and the readbacks (point-sampled
# back down to the guest's rows) follow. The display image s_vk.color (and with it FSR, the dump, the overlay) is the
# scaled size; the engine is still initialised with the guest's 1280x720. Fragment WPOS is divided back by the shared
# decompiler (rsx_fp_set_wpos_scale_xy). The GPU light / SSAO passes (inFAMOUS only) return 0 when scaled.
import sys
root = sys.argv[1] if len(sys.argv) > 1 else "/root/if2/ps3recomp-fork"
p = root + "/libs/video/rsx_vulkan_backend.c"
s = open(p, newline="").read()
TAG = "vk scale"
edits = 0

def rep(old, new, cnt=1, scope=None):
    """replace `old` (exactly cnt times) by `new`; skipped when `new` is already there."""
    global s, edits
    if new in s:
        return
    assert s.count(old) == cnt, "anchor count %d != %d: %r" % (s.count(old), cnt, old[:90])
    s = s.replace(old, new)
    edits += 1

def func_slice(start, end):
    a = s.index(start); b = s.index(end, a)
    return a, b

def rep_in(start, end, old, new, cnt=1):
    """as rep(), inside the text between two anchors."""
    global s, edits
    a, b = func_slice(start, end)
    seg = s[a:b]
    if new in seg:
        return
    assert seg.count(old) == cnt, "scoped anchor count %d != %d: %r" % (seg.count(old), cnt, old[:90])
    s = s[:a] + seg.replace(old, new) + s[b:]
    edits += 1

# ---- helpers (before the occ-query code that needs them)
rep("static u32           s_rp_w, s_rp_h;\n",
    """static u32           s_rp_w, s_rp_h;
/* vk scale: PS3RECOMP_VK_SCALE (1 = off). vk_psz() maps a guest pixel count to the engine targets' own. */
static float s_vk_k = 1.0f;
static u32 s_vk_bw = 1280, s_vk_bh = 720;   /* the guest's display size (the engine is initialised with it) */
static inline u32 vk_psz(u32 v)
{
    if (s_vk_k == 1.0f || v > 0xFFFFu) return v;
    return (u32)((float)v * s_vk_k + 0.5f);
}
""")

# ---- occ query: sample counts of a scaled target are k^2 times the guest's
rep("    rsx_draw_engine_occq_result(L->id, (L->any && !L->lost) ? L->sum : RSX_OCCQ_NONE, L->w, L->h);",
    """    {   /* vk scale: the guest counts its own pixels */
        u32 sum = L->sum;
        if (s_vk_k != 1.0f && sum) { sum = (u32)((double)sum / ((double)s_vk_k * (double)s_vk_k) + 0.5); if (!sum) sum = 1; }
        rsx_draw_engine_occq_result(L->id, (L->any && !L->lost) ? sum : RSX_OCCQ_NONE, L->w, L->h);
    }""")

# ---- colour target
rep("    if (vf != VK_FORMAT_R8G8B8A8_UNORM || !w || !h || w > 4096u || h > 4096u) {",
    "    if (vf != VK_FORMAT_R8G8B8A8_UNORM || !w || !h || vk_psz(w) > 4096u || vk_psz(h) > 4096u) {   /* vk scale */")
rep("""    if (vk_create_image(&o->im, vf, w, h,
                        VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_SAMPLED_BIT |
                        VK_IMAGE_USAGE_TRANSFER_SRC_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT,""",
    """    if (vk_create_image(&o->im, vf, vk_psz(w), vk_psz(h),   /* vk scale */
                        VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_SAMPLED_BIT |
                        VK_IMAGE_USAGE_TRANSFER_SRC_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT,""")
rep("""    if (seed && seed_row_bytes)
        vk_eng_upload(o->im.img, 0, 0, w, h, bpp, seed, seed_row_bytes);
    return hd;""",
    """    if (seed && seed_row_bytes) {
        if (s_vk_k != 1.0f) {   /* vk scale: the guest's own bytes, nearest-expanded to the scaled target */
            const u32 pw = vk_psz(w), ph = vk_psz(h);
            u8* tmp = (u8*)malloc((size_t)pw * ph * bpp);
            if (tmp) {
                for (u32 y = 0; y < ph; y++) {
                    u32 sy = (u32)(((float)y + 0.5f) / s_vk_k); if (sy >= h) sy = h - 1;
                    for (u32 x = 0; x < pw; x++) {
                        u32 sx = (u32)(((float)x + 0.5f) / s_vk_k); if (sx >= w) sx = w - 1;
                        memcpy(tmp + ((size_t)y * pw + x) * bpp, (const u8*)seed + (size_t)sy * seed_row_bytes + (size_t)sx * bpp, bpp);
                    }
                }
                vk_eng_upload(o->im.img, 0, 0, pw, ph, bpp, tmp, pw * bpp);
                free(tmp);
            }
        } else
        vk_eng_upload(o->im.img, 0, 0, w, h, bpp, seed, seed_row_bytes);
    }
    return hd;""")

# ---- depth target
rep("""    if (!w || !h || w > 4096u || h > 4096u) return 0;
    const u32 hd = vk_eng_alloc();
    if (!hd) return 0;
    vk_eng_obj* o = &s_eobj[hd];
    if (vk_create_image(&o->im, vk_eng_zfmt(), w, h,   /* vk stencil */""",
    """    if (!w || !h || vk_psz(w) > 4096u || vk_psz(h) > 4096u) return 0;   /* vk scale */
    const u32 hd = vk_eng_alloc();
    if (!hd) return 0;
    vk_eng_obj* o = &s_eobj[hd];
    if (vk_create_image(&o->im, vk_eng_zfmt(), vk_psz(w), vk_psz(h),   /* vk stencil */   /* vk scale */""")

# ---- present: the surface's real extent
rep("            .srcOffsets = { { 0, 0, 0 }, { (int32_t)o->w, (int32_t)o->h, 1 } },",
    "            .srcOffsets = { { 0, 0, 0 }, { (int32_t)vk_psz(o->w), (int32_t)vk_psz(o->h), 1 } },   /* vk scale */")
rep("                        (o->w == s_vk.width && o->h == s_vk.height) ? VK_FILTER_NEAREST",
    "                        (vk_psz(o->w) == s_vk.width && vk_psz(o->h) == s_vk.height) ? VK_FILTER_NEAREST   /* vk scale */")

# ---- readbacks: the scaled region, point-sampled down to the guest's rows
rep("static vk_buffer* vk_dscratch_get(VkDeviceSize size, vk_buffer* own);   /* vk dscratch, below */",
    """static vk_buffer* vk_dscratch_get(VkDeviceSize size, vk_buffer* own);   /* vk dscratch, below */
/* vk scale: the scaled-image region that covers the guest rectangle, and the point sample back down. */
static void vk_rb_region(u32 x, u32 y, u32 w, u32 h, u32* px, u32* py, u32* pw, u32* ph)
{
    *px = vk_psz(x); *py = vk_psz(y);
    *pw = vk_psz(x + w) - *px; *ph = vk_psz(y + h) - *py;
    if (!*pw) *pw = 1;
    if (!*ph) *ph = 1;
}
static void vk_rb_down(u8* out, u32 out_pitch, const u8* src, u32 pw, u32 ph, u32 px, u32 py,
                       u32 x, u32 y, u32 w, u32 h, u32 bpp)
{
    for (u32 r = 0; r < h; r++) {
        u32 sy = (u32)(((float)(y + r) + 0.5f) * s_vk_k); sy = sy > py ? sy - py : 0; if (sy >= ph) sy = ph - 1;
        const u8* srow = src + (size_t)sy * pw * bpp;
        u8* drow = out + (size_t)r * out_pitch;
        for (u32 c = 0; c < w; c++) {
            u32 sx = (u32)(((float)(x + c) + 0.5f) * s_vk_k); sx = sx > px ? sx - px : 0; if (sx >= pw) sx = pw - 1;
            memcpy(drow + (size_t)c * bpp, srow + (size_t)sx * bpp, bpp);
        }
    }
}""")
# delayed path
rep_in("static int vk_rb_delayed(", "static void vk_eng_readback(",
       "    const size_t tight = (size_t)w * o->bpp;\n    int k = -1, fr = -1;",
       "    u32 qx = x, qy = y, qw = w, qh = h;   /* vk scale: the region of the image itself */\n"
       "    if (s_vk_k != 1.0f) vk_rb_region(x, y, w, h, &qx, &qy, &qw, &qh);\n"
       "    const size_t tight = (size_t)qw * o->bpp;\n    int k = -1, fr = -1;")
rep_in("static int vk_rb_delayed(", "static void vk_eng_readback(",
       "    if (!B->buf || B->size < (VkDeviceSize)tight * h) {",
       "    if (!B->buf || B->size < (VkDeviceSize)tight * qh) {")
rep_in("static int vk_rb_delayed(", "static void vk_eng_readback(",
       "if (vk_create_readback_buffer(B, (VkDeviceSize)tight * h, VK_BUFFER_USAGE_TRANSFER_DST_BIT)) {",
       "if (vk_create_readback_buffer(B, (VkDeviceSize)tight * qh, VK_BUFFER_USAGE_TRANSFER_DST_BIT)) {")
rep_in("static int vk_rb_delayed(", "static void vk_eng_readback(",
       """        vk_invalidate(B);
        for (u32 row = 0; row < h; row++)
            memcpy((u8*)out + (size_t)row * out_pitch, (const u8*)B->ptr + (size_t)row * tight, tight);""",
       """        vk_invalidate(B);
        if (s_vk_k != 1.0f) vk_rb_down((u8*)out, out_pitch, (const u8*)B->ptr, qw, qh, qx, qy, x, y, w, h, o->bpp);   /* vk scale */
        else
        for (u32 row = 0; row < h; row++)
            memcpy((u8*)out + (size_t)row * out_pitch, (const u8*)B->ptr + (size_t)row * tight, tight);""")
rep_in("static int vk_rb_delayed(", "static void vk_eng_readback(",
       ".imageOffset = { (int32_t)x, (int32_t)y, 0 }, .imageExtent = { w, h, 1 },",
       ".imageOffset = { (int32_t)qx, (int32_t)qy, 0 }, .imageExtent = { qw, qh, 1 },   /* vk scale */")
# synchronous path
rep_in("static void vk_eng_readback(", "static u32 vk_eng_texture_create(",
       "    const size_t tight = (size_t)w * o->bpp;\n    vk_buffer st_own = {0};\n    vk_buffer* stp = vk_dscratch_get((VkDeviceSize)tight * h, &st_own);",
       "    u32 qx = x, qy = y, qw = w, qh = h;   /* vk scale */\n"
       "    if (s_vk_k != 1.0f) vk_rb_region(x, y, w, h, &qx, &qy, &qw, &qh);\n"
       "    const size_t tight = (size_t)qw * o->bpp;\n    vk_buffer st_own = {0};\n    vk_buffer* stp = vk_dscratch_get((VkDeviceSize)tight * qh, &st_own);")
rep_in("static void vk_eng_readback(", "static u32 vk_eng_texture_create(",
       ".imageOffset = { (int32_t)x, (int32_t)y, 0 }, .imageExtent = { w, h, 1 },",
       ".imageOffset = { (int32_t)qx, (int32_t)qy, 0 }, .imageExtent = { qw, qh, 1 },   /* vk scale */")
rep_in("static void vk_eng_readback(", "static u32 vk_eng_texture_create(",
       """            vk_invalidate(&st);
            for (u32 row = 0; row < h; row++)
                memcpy((u8*)out + (size_t)row * out_pitch, (const u8*)st.ptr + (size_t)row * tight, tight);""",
       """            vk_invalidate(&st);
            if (s_vk_k != 1.0f) vk_rb_down((u8*)out, out_pitch, (const u8*)st.ptr, qw, qh, qx, qy, x, y, w, h, o->bpp);   /* vk scale */
            else
            for (u32 row = 0; row < h; row++)
                memcpy((u8*)out + (size_t)row * out_pitch, (const u8*)st.ptr + (size_t)row * tight, tight);""")

# ---- depth snapshot (R32F copy of the scaled depth)
DS0, DS1 = "static u32 vk_eng_depth_snapshot(void* user, u32 depth, u32 w, u32 h)\n{", "/* The snapshot texture a target keeps in snap2"
rep_in(DS0, DS1, "    if (!w || !h) return 0;\n\n    u32 snap = z->surface;",
       "    if (!w || !h) return 0;\n    const u32 pw = vk_psz(w), ph = vk_psz(h);   /* vk scale: the image's own extent */\n\n    u32 snap = z->surface;")
rep_in(DS0, DS1, "VK_IMAGE_ASPECT_COLOR_BIT, w, h, 1, 1, &t->im)) {", "VK_IMAGE_ASPECT_COLOR_BIT, pw, ph, 1, 1, &t->im)) {")
rep_in(DS0, DS1, "if (vk_create_image(&t->im, VK_FORMAT_R32_SFLOAT, w, h,", "if (vk_create_image(&t->im, VK_FORMAT_R32_SFLOAT, pw, ph,")
rep_in(DS0, DS1, "VK_IMAGE_ASPECT_COLOR_BIT, w, h, 1, 1, kid);", "VK_IMAGE_ASPECT_COLOR_BIT, pw, ph, 1, 1, kid);")
rep_in(DS0, DS1, "vk_dscratch_get((VkDeviceSize)w * h * 4u, &st_own);", "vk_dscratch_get((VkDeviceSize)pw * ph * 4u, &st_own);")
rep_in(DS0, DS1, ".imageExtent = { w, h, 1 } };", ".imageExtent = { pw, ph, 1 } };", 2)

# ---- colour snapshot / snap2
rep_in("static vk_eng_obj* vk_eng_snap2(", "static u32 vk_eng_color_snapshot(",
       "if (vk_create_image(&t->im, VK_FORMAT_R8G8B8A8_UNORM, w, h,", "if (vk_create_image(&t->im, VK_FORMAT_R8G8B8A8_UNORM, vk_psz(w), vk_psz(h),   /* vk scale */")
rep_in("static u32 vk_eng_color_snapshot(", "static u32 vk_eng_depth_rgba8_gpu(",
       "                       .extent = { w, h, 1 } };", "                       .extent = { vk_psz(w), vk_psz(h), 1 } };   /* vk scale */")

# ---- depth -> RGBA8, CPU path
RG0, RG1 = "static u32 vk_eng_depth_snapshot_rgba8(", "/* ---- E2: pipelines and draws"
rep_in(RG0, RG1, "    if (!w || !h) return 0;\n    vk_eng_obj* t = vk_eng_snap2(user, depth, w, h);",
       "    if (!w || !h) return 0;\n    const u32 pw = vk_psz(w), ph = vk_psz(h);   /* vk scale */\n    vk_eng_obj* t = vk_eng_snap2(user, depth, w, h);")
rep_in(RG0, RG1, "vk_dscratch_get((VkDeviceSize)w * h * 4u, &st_own);", "vk_dscratch_get((VkDeviceSize)pw * ph * 4u, &st_own);")
rep_in(RG0, RG1, ".imageExtent = { w, h, 1 } };", ".imageExtent = { pw, ph, 1 } };", 2)
rep_in(RG0, RG1, "for (size_t i = 0, n = (size_t)w * h; i < n; i++) {", "for (size_t i = 0, n = (size_t)pw * ph; i < n; i++) {")

# ---- stencil plane
ST0, ST1 = "static u32 vk_eng_stencil_plane(", "static u32 vk_eng_depth_rgba8_gpu(u32 depth"
if ST1 not in s:
    ST1 = "static u32 vk_eng_depth_rgba8_gpu(void* user"
rep_in(ST0, ST1, "if (vk_create_image(&t->im, VK_FORMAT_R8_UNORM, w, h,", "if (vk_create_image(&t->im, VK_FORMAT_R8_UNORM, vk_psz(w), vk_psz(h),   /* vk scale */")
rep_in(ST0, ST1, "vk_dscratch_get((VkDeviceSize)w * h, &st_own);", "vk_dscratch_get((VkDeviceSize)vk_psz(w) * vk_psz(h), &st_own);")
rep_in(ST0, ST1, ".imageExtent = { w, h, 1 } };", ".imageExtent = { vk_psz(w), vk_psz(h), 1 } };", 2)

# ---- the draw
rep("    const u32 w = rt0->w, h = rt0->h;\n    vk_eng_obj* zo = vk_eng_get(s_eng_bound.depth, VK_ENG_DEPTH);\n    VkImageView dview = (zo && zo->w >= w && zo->h >= h) ? zo->im.view : vk_eng_scratch_depth(w, h);",
    "    const u32 w = rt0->w, h = rt0->h;\n    const u32 pw = vk_psz(w), ph = vk_psz(h);   /* vk scale: the images' own extent (w, h stay the guest's) */\n"
    "    vk_eng_obj* zo = vk_eng_get(s_eng_bound.depth, VK_ENG_DEPTH);\n    VkImageView dview = (zo && zo->w >= w && zo->h >= h) ? zo->im.view : vk_eng_scratch_depth(pw, ph);")
rep("vk_eng_framebuffer(rp, s_eng_bound.rt, n, dview, dkey, w, h);", "vk_eng_framebuffer(rp, s_eng_bound.rt, n, dview, dkey, pw, ph);")
rep("s_rp_fb == fb && s_rp_w == w && s_rp_h == h;", "s_rp_fb == fb && s_rp_w == pw && s_rp_h == ph;")
rep("""                                      .renderPass = rp, .framebuffer = fb,
                                      .renderArea = { { 0, 0 }, { w, h } } };
        pvkCmdBeginRenderPass(s_vk.cmd, &rbi, VK_SUBPASS_CONTENTS_INLINE);
        s_rp_open = 1; s_rp_rp = rp; s_rp_fb = fb; s_rp_w = w; s_rp_h = h;""",
    """                                      .renderPass = rp, .framebuffer = fb,
                                      .renderArea = { { 0, 0 }, { pw, ph } } };
        pvkCmdBeginRenderPass(s_vk.cmd, &rbi, VK_SUBPASS_CONTENTS_INLINE);
        s_rp_open = 1; s_rp_rp = rp; s_rp_fb = fb; s_rp_w = pw; s_rp_h = ph;""")
rep("    VkViewport vp = { 0.0f, 0.0f, (float)w, (float)h, 0.0f, 1.0f };   /* vk dedup: pipeline bound below */\n"
    "    if (s_e2.have_vp && s_e2.vp[2] > 0.0f && s_e2.vp[3] > 0.0f) {\n"
    "        vp.x = s_e2.vp[0]; vp.y = s_e2.vp[1]; vp.width = s_e2.vp[2]; vp.height = s_e2.vp[3];\n    }\n"
    "    VkRect2D sc = { { 0, 0 }, { w, h } };",
    "    VkViewport vp = { 0.0f, 0.0f, (float)pw, (float)ph, 0.0f, 1.0f };   /* vk dedup: pipeline bound below */\n"
    "    if (s_e2.have_vp && s_e2.vp[2] > 0.0f && s_e2.vp[3] > 0.0f) {\n"
    "        vp.x = s_e2.vp[0]; vp.y = s_e2.vp[1]; vp.width = s_e2.vp[2]; vp.height = s_e2.vp[3];\n"
    "        if (s_vk_k != 1.0f) { vp.x *= s_vk_k; vp.y *= s_vk_k; vp.width *= s_vk_k; vp.height *= s_vk_k; }   /* vk scale */\n    }\n"
    "    VkRect2D sc = { { 0, 0 }, { pw, ph } };")
rep("""        u32 x0 = s_e2.sc[0] < w ? s_e2.sc[0] : w, y0 = s_e2.sc[1] < h ? s_e2.sc[1] : h;
        u32 x1 = s_e2.sc[0] + s_e2.sc[2], y1 = s_e2.sc[1] + s_e2.sc[3];
        if (x1 > w) x1 = w;
        if (y1 > h) y1 = h;""",
    """        const u32 sx0 = vk_psz(s_e2.sc[0]), sy0 = vk_psz(s_e2.sc[1]);   /* vk scale (identity at 1) */
        u32 x0 = sx0 < pw ? sx0 : pw, y0 = sy0 < ph ? sy0 : ph;
        u32 x1 = vk_psz(s_e2.sc[0] + s_e2.sc[2]), y1 = vk_psz(s_e2.sc[1] + s_e2.sc[3]);
        if (x1 > pw) x1 = pw;
        if (y1 > ph) y1 = ph;""")

# ---- GPU light / SSAO passes are built for guest-size targets: not when scaled
rep("    if (s_lp_failed || !s_g.on || !normals || !depth || !w || !h || !params || !spec_out) return 0;",
    "    if (s_lp_failed || !s_g.on || !normals || !depth || !w || !h || !params || !spec_out) return 0;\n    if (s_vk_k != 1.0f) return 0;   /* vk scale */")
rep("    if (s_ss_failed || !s_g.on || !depth || !normals || !consts || !fw || !fh || !hw || !hh) return 0;",
    "    if (s_ss_failed || !s_g.on || !depth || !normals || !consts || !fw || !fh || !hw || !hh) return 0;\n    if (s_vk_k != 1.0f) return 0;   /* vk scale */")

# ---- init: display size, wpos scale, the engine at the guest's size
rep("    s_vk.height = height ? height : 720;\n    s_vk.dump_path = getenv(\"PS3RECOMP_VK_DUMP\");",
    """    s_vk.height = height ? height : 720;
    s_vk_bw = s_vk.width; s_vk_bh = s_vk.height;   /* vk scale */
    {   const char* e = getenv("PS3RECOMP_VK_SCALE");
        float k = e && *e ? (float)atof(e) : 1.0f;
        if (!(k >= 1.0f && k <= 3.0f)) k = 1.0f;
        k = (float)((int)(k * 4.0f + 0.5f)) / 4.0f;   /* quarter steps */
        if (k != 1.0f) {
            s_vk_k = k;
            s_vk.width = vk_psz(s_vk_bw); s_vk.height = vk_psz(s_vk_bh);
            rsx_fp_set_wpos_scale_xy(k, k);   /* the decompiler divides WPOS back to the guest's pixels */
            VK_LOG("render scale %.2f: %ux%u engine targets, display image %ux%u\\n", (double)k, s_vk_bw, s_vk_bh, s_vk.width, s_vk.height);
        }
    }
    s_vk.dump_path = getenv("PS3RECOMP_VK_DUMP");""")
rep("rsx_draw_engine_enabled() && rsx_draw_engine_init(s_vk.width, s_vk.height) == 0)",
    "rsx_draw_engine_enabled() && rsx_draw_engine_init(s_vk_bw, s_vk_bh) == 0)   /* vk scale: the guest's size */")

open(p, "w", newline="").write(s)
print("edits: %d" % edits)
