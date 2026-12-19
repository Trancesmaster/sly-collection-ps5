#!/usr/bin/env python3
"""sly1_patch_toolkit.py <ps3recomp fork>: Sly 1's edits to the shared ps3recomp runtime (libs/video).

Anchor-based and idempotent: every edit carries a tag comment ("sly1:<name>") and is skipped when the tag
is already in the file; an anchor that is missing (the file changed upstream) stops the script with an
error instead of guessing. All edits are generic PS3 behaviour or off-by-default diagnostics, so the
inFAMOUS builds that share the fork keep working.

Edits:
  attrlog   PS3RECOMP_ENG_ATTRLOG=<n>[:<from frame>]: diagnostic. For the first n draws (from that frame)
            print each enabled vertex attribute of draws that have a unorm8 (colour) attribute: type/size/stride/frequency, location, offset, guest EA and
            the first two elements' raw bytes. Off unless set.
  main-io   cellGcmResolveLocated: a MAIN offset goes through the IO table first (vertex colours).
  brb1..5   FIX (the grey shape): vertex-program BRB/CLB branch on NV4097_SET_TRANSFORM_BRANCH_BITS (0x1FF8),
            fed to the shader in vp_posscale.w / vp_posoffset.w by the draw engine.
  capblend, drawshot1..3, drawdiff, drawdiff2, plrepeat, capvtx, capvtx2: off-by-default diagnostics (blend state
            in the draw capture; per-draw readbacks / pixel diffs of a logged frame; vertex dumps). See below.
"""
import sys, os

FORK = sys.argv[1] if len(sys.argv) > 1 else '/root/if2/ps3recomp-fork'
changed = 0


def edit(rel, tag, anchor, new, before=False):
    """Insert `new` after (or before) the unique `anchor` in fork/<rel>, unless `tag` is already there."""
    global changed
    path = os.path.join(FORK, rel)
    s = open(path).read()
    if tag in s:
        return
    if s.count(anchor) != 1:
        sys.exit(f'sly1_patch_toolkit: anchor for {tag} found {s.count(anchor)} times in {rel}')
    s = s.replace(anchor, (new + anchor) if before else (anchor + new))
    open(path, 'w').write(s)
    changed += 1
    print(f'  {rel}: {tag}')


def replace(rel, tag, old, new):
    """Replace the unique `old` with `new` (which must contain `tag`), unless `tag` is already there."""
    global changed
    assert tag in new
    path = os.path.join(FORK, rel)
    s = open(path).read()
    if tag in s:
        return
    if s.count(old) != 1:
        sys.exit(f'sly1_patch_toolkit: text for {tag} found {s.count(old)} times in {rel}')
    s = s.replace(old, new)
    open(path, 'w').write(s)
    changed += 1
    print(f'  {rel}: {tag}')


DE = 'libs/video/rsx_draw_engine.c'

# ---- attrlog (diagnostic) --------------------------------------------------------------------------
edit(DE, 'sly1:attrlog2', '    rsx_vertex_fetch_plan_prepare_ex(&dc.fetch_plan, dc.refs, dc.n_refs, consecutive);\n', r'''    { /* sly1:attrlog2 -- PS3RECOMP_ENG_ATTRLOG=<n>[:<from frame>]: each attribute of the first n draws with vertex colours */
      static int on = -1; static u32 left, from;
      if (on < 0) { const char* e = getenv("PS3RECOMP_ENG_ATTRLOG"); on = e && *e;
                    if (on) { char* d; left = (u32)strtoul(e, &d, 10); from = *d == ':' ? (u32)strtoul(d + 1, NULL, 10) : 0; } }
      int ub = 0;   /* only draws with a unorm8 attribute (vertex colours) */
      for (u32 s = 0; on && s < layout->count; s++) ub |= dc.fetch_plan.attr[layout->attrs[s]].desc.type == 4;
      if (on && ub && left && g.frames >= from && dc.n_refs) { left--;
        fprintf(stderr, "[attrlog] frame %u draw: %u refs, first id %u base %u, inline %u, vertex base 0x%X\n",
                g.frames, dc.n_refs, dc.refs[0].vertex_id, dc.refs[0].base_index, dc.inl_bytes,
                dc.fetch_plan.base_offset);
        for (u32 s = 0; s < layout->count; s++) {
            const u32 a = layout->attrs[s];
            const rsx_vertex_fetch_attr* f = &dc.fetch_plan.attr[a];
            const u32 el = rsx_vertex_element_index(dc.refs[0].vertex_id, dc.refs[0].base_index, f->desc.frequency, 0);
            const u32 off = dc.fetch_plan.base_offset + f->desc.offset + el * f->stride;
            const u8* p = (f->desc.type && f->desc.size) ? eng_guest_ptr(NULL, f->desc.location, off, f->stride * 2u) : NULL;
            char hex[200]; int n = 0; hex[0] = 0;
            for (u32 k = 0; p && k < f->stride * 2u && k < 48u; k++) n += snprintf(hex + n, sizeof hex - n, "%s%02X", (k && k == f->stride) ? " | " : "", p[k]);
            fprintf(stderr, "[attrlog]   a%-2u type %u size %u stride %u freq %u loc %u off 0x%08X ea 0x%08X def (%g %g %g %g) %s\n",
                    a, f->desc.type, f->desc.size, f->desc.stride, f->desc.frequency, f->desc.location, off,
                    p ? (u32)(p - vm_base) : 0u, f->default_value[0], f->default_value[1], f->default_value[2],
                    f->default_value[3], hex);
        } } }
''', before=True)

# ---- blend capture (diagnostic) --------------------------------------------------------------------
# The draw capture (PS3RECOMP_ENG_CAPTURE / PS3_SNAP_AT / snap combo) also prints each blended draw's
# factors, equations and constant colours (NV4097 0x031C BLEND_COLOR, 0x037C BLEND_COLOR2).
edit(DE, 'sly1:capblend', "        if (rs.stencil_enable)   /* eng stencil: the draw's stencil state, for the capture */\n", r'''        if (rs.blend_enable || rs.blend_mrt)   /* sly1:capblend -- the draw's blend state, for the capture */
            fprintf(stderr, "[cap]   bl d=%u sf=0x%X/0x%X df=0x%X/0x%X eq=0x%X/0x%X col=0x%08X col2=0x%08X fp16=%u cfmt=%u\n",
                    g.guest_draws, rs.sf_rgb, rs.sf_a, rs.df_rgb, rs.df_a, rs.eq_rgb, rs.eq_a,
                    rsx_dsp_reg(&g.rsx, 0x031C), rsx_dsp_reg(&g.rsx, 0x037C), rs.rt_fp16, sf.color_format);
''', before=True)

# ---- drawshot (diagnostic) -------------------------------------------------------------------------
# The pass log (PS3RECOMP_ENG_PASSLOG=<sec> + PASSLOG_DIR) reads back each pass's target. Two knobs, off by
# default: PS3RECOMP_ENG_PASSLOG_EVERY=<n> also reads the target back after every n-th drawn draw of a pass
# (file names carry the frame's draw number), to find the draw that paints a glitch; PS3RECOMP_ENG_PASSLOG_MIN
# =<draws> is the size of the frame that ends the log (default 2500: Sly 1's frames have ~1500).
replace(DE, 'sly1:drawshot1',
        '''    char path[512]; snprintf(path, sizeof path, "%s/p%02u_%07x_%ux%u.rgba", dir, s_pl_n, s_pl_key[0], w, h);''',
        '''    char path[512]; snprintf(path, sizeof path, "%s/f%05u_p%02u_d%05u_%07x_%ux%u.rgba", dir, g.frames, s_pl_n, g.guest_draws, s_pl_key[0], w, h);   /* sly1:drawshot1 */''')
replace(DE, 'sly1:drawshot2',
        '''    if (ev == 0) s_pl_issued++; else if (ev == 1) s_pl_drawn++; else s_pl_clear |= mask;
''',
        '''    if (ev == 0) s_pl_issued++; else if (ev == 1) s_pl_drawn++; else s_pl_clear |= mask;
    { static int every = -1;   /* sly1:drawshot2 -- PS3RECOMP_ENG_PASSLOG_EVERY=<n>: the target after every n-th draw */
      if (every < 0) { const char* e = getenv("PS3RECOMP_ENG_PASSLOG_EVERY"); every = e ? atoi(e) : 0; }
      if (ev == 1 && every > 0 && s_pl_drawn % (u32)every == 0) eng_pl_dump();
      if (every > 0 && s_cap_until <= g.frames) s_cap_until = g.frames + 1u; }   /* and the draw capture of the same frame */
''')
replace(DE, 'sly1:drawshot3',
        '''    if (frame_draws > 2500) {
        fprintf(stderr, "[passlog] frame''',
        '''    static long pl_min = -1;   /* sly1:drawshot3 -- PS3RECOMP_ENG_PASSLOG_MIN=<draws> */
    if (pl_min < 0) { const char* e = getenv("PS3RECOMP_ENG_PASSLOG_MIN"); pl_min = e ? atol(e) : 2500; }
    if (frame_draws > (u32)pl_min) {
        fprintf(stderr, "[passlog] frame''')

# ---- capvtx (diagnostic) ---------------------------------------------------------------------------
# PS3RECOMP_ENG_CAPVTX=<vertex count>: in the draw capture, a draw with that many unique vertices (fetched this
# draw, not a vertex-cache hit) prints its guest vertex ids, every slot of each vertex and its index list.
edit(DE, 'sly1:capvtx', '''    const u32 uploaded = indexed ? dc.n_verts : n_draw;
    DS_MARK(ns_bind);
''', r'''    { static int cv = -1;   /* sly1:capvtx -- PS3RECOMP_ENG_CAPVTX=<unique vertex count> */
      if (cv < 0) { const char* e = getenv("PS3RECOMP_ENG_CAPVTX"); cv = e ? atoi(e) : 0; }
      if (cv > 0 && g.frames < s_cap_until && dc.n_verts == (u32)cv && !dc.vbuf_hit && dc.verts) {
          fprintf(stderr, "[capvtx] f=%u d=%u n=%u stride=%u slots=%u indexed=%d n_draw=%u refs=%u src_refs=%u\n", g.frames,
                  g.guest_draws, dc.n_verts, layout.stride, layout.count, indexed, n_draw, dc.n_refs, dc.n_source_refs);
          for (u32 v = 0; v < dc.n_verts; v++) {
              char line[600]; int o = snprintf(line, sizeof line, "[capvtx]  v%u id=%u:", v, v < dc.n_refs ? dc.refs[v].vertex_id : 0u);
              for (u32 sl = 0; sl < layout.count && o < 520; sl++) {
                  const float* q = (const float*)(dc.verts + (size_t)v * layout.stride + (size_t)sl * 16u);
                  o += snprintf(line + o, sizeof line - o, " a%u(%g %g %g %g)", layout.attrs[sl], q[0], q[1], q[2], q[3]); }
              fprintf(stderr, "%s\n", line); }
          if (indexed && draw_idx) { char line[4096]; int o = 0;
              for (u32 i = 0; i < n_draw && o < 4000; i++) o += snprintf(line + o, sizeof line - o, "%u ", draw_idx[i]);
              fprintf(stderr, "[capvtx]  idx %s\n", line); } } }
''', before=True)

# ---- drawdiff (diagnostic) -------------------------------------------------------------------------
# PS3RECOMP_ENG_PASSLOG_DIFF=<pixels> (with PASSLOG/PASSLOG_DIR; EVERY=1): instead of a file per draw, each drawn
# draw of the logged frame reads the target back and prints how many pixels it changed ("[drawdiff]", plus the
# fragment program); a draw that changed at least <pixels> also writes its file.
edit(DE, 'sly1:drawdiff', 'static void eng_pl_flush_pass(void)\n', r'''static int eng_pl_diff(void)   /* sly1:drawdiff -- PS3RECOMP_ENG_PASSLOG_DIFF=<pixels> */
{
    static long min = -2;
    if (min == -2) { const char* e = getenv("PS3RECOMP_ENG_PASSLOG_DIFF"); min = e ? atol(e) : -1; }
    if (min < 0) return 0;
    const u32 w = s_pl_key[2] >> 16, h = s_pl_key[2] & 0xFFFF;
    if (!s_pl_handle || !w || !h || w * h > 4096u * 4096u || !g.be->readback || !g.be->submit_and_wait) return 1;
    static u8* prev; static u32 prev_n, prev_key, prev_handle;
    u8* px = (u8*)calloc((size_t)w * h, 4);
    if (!px) return 1;
    g.be->submit_and_wait(g.be->user, RSX_BE_FLUSH_GUEST_REFERENCE);
    g.be->readback(g.be->user, s_pl_handle, 0, 0, w, h, px, w * 4);
    u32 changed = 0, x0 = w, y0 = h, x1 = 0, y1 = 0;
    if (prev && prev_n == w * h && prev_key == s_pl_key[0] && prev_handle == s_pl_handle)
        for (u32 i = 0; i < w * h; i++)
            if (memcmp(px + i * 4u, prev + i * 4u, 3)) { changed++; const u32 x = i % w, y = i / w;
                if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    fprintf(stderr, "[drawdiff] f=%u d=%u fp=%016llx changed=%u box=%u,%u-%u,%u\n", g.frames, g.guest_draws,
            (unsigned long long)eng_current_fp_structural(), changed, x0, y0, x1, y1);
    if (changed >= (u32)min) eng_pl_dump();
    free(prev); prev = px; prev_n = w * h; prev_key = s_pl_key[0]; prev_handle = s_pl_handle;
    return 1;
}
''', before=True)
replace(DE, 'sly1:drawdiff2',
        '''      if (ev == 1 && every > 0 && s_pl_drawn % (u32)every == 0) eng_pl_dump();''',
        '''      if (ev == 1 && every > 0 && s_pl_drawn % (u32)every == 0 && !eng_pl_diff()) eng_pl_dump();   /* sly1:drawdiff2 */''')

# PS3RECOMP_ENG_PASSLOG_REPEAT=<sec>: log another frame that many seconds after each logged one (file names carry
# the frame number), to catch a glitch whose time varies from run to run.
replace(DE, 'sly1:plrepeat', '''        s_pl_done = 1;
''', '''        s_pl_done = 1;
        { static long rep = -1;   /* sly1:plrepeat -- PS3RECOMP_ENG_PASSLOG_REPEAT=<sec> */
          if (rep < 0) { const char* e = getenv("PS3RECOMP_ENG_PASSLOG_REPEAT"); rep = e ? atol(e) : 0; }
          if (rep > 0) { extern unsigned long long ps3_ms_now(void);
                         s_pl_done = 0; s_pl_rec = 0; s_pl_sec = rep; s_pl_t0 = ps3_ms_now(); } }
''')

# capvtx: each slot's array (type/size/stride/frequency/location/offset, the frequency-divider mode bits).
edit(DE, 'sly1:capvtx2', '''                  g.guest_draws, dc.n_verts, layout.stride, layout.count, indexed, n_draw, dc.n_refs, dc.n_source_refs);
''', r'''          for (u32 sl = 0; sl < layout.count; sl++) {   /* sly1:capvtx2 -- the arrays */
              const u32 a = layout.attrs[sl]; const rsx_vertex_fetch_attr* f = &dc.fetch_plan.attr[a];
              fprintf(stderr, "[capvtx]  a%u type %u size %u stride %u (plan %u) freq %u loc %u off 0x%08X base 0x%X freqop 0x%X\n", a,
                      f->desc.type, f->desc.size, f->desc.stride, f->stride, f->desc.frequency, f->desc.location, f->desc.offset,
                      dc.fetch_plan.base_offset, rsx_dsp_reg(&g.rsx, 0x1FC0)); }
''')

# capvtx3: PS3RECOMP_ENG_CAPVTX=9000+<prim> dumps every captured draw of that primitive type (e.g. 9002 = LINES).
replace(DE, 'sly1:capvtx3', "dc.n_verts == (u32)cv && !dc.vbuf_hit && dc.verts) {",
        "(cv >= 9000 ? prim == (u32)(cv - 9000) : dc.n_verts == (u32)cv) && dc.verts) {   /* sly1:capvtx3 */")
# capvtx4: PS3RECOMP_ENG_CAPVTX=7777 + PS3RECOMP_ENG_CAPVTX_FP=<fp structural hash, hex> dumps every captured draw of that fragment program.
edit(DE, 'sly1:capvtx4', "static int eng_pl_diff(void)   /* sly1:drawdiff", r"""static int eng_capvtx_fp_match(void)   /* sly1:capvtx4 -- PS3RECOMP_ENG_CAPVTX_FP=<fp hash hex> */
{
    static unsigned long long want = ~0ull;
    if (want == ~0ull) { const char* e = getenv("PS3RECOMP_ENG_CAPVTX_FP"); want = e && *e ? strtoull(e, NULL, 16) : 0; }
    return want && (unsigned long long)eng_current_fp_structural() == want;
}
""", before=True)
replace(DE, 'sly1:capvtx5', "(cv >= 9000 ? prim == (u32)(cv - 9000) : dc.n_verts == (u32)cv) && dc.verts) {   /* sly1:capvtx3 */",
        "(cv >= 9000 ? prim == (u32)(cv - 9000) : cv == 7777 ? eng_capvtx_fp_match() : dc.n_verts == (u32)cv) && dc.verts) {   /* sly1:capvtx3 sly1:capvtx5 */")

# ---- BRB/CLB: vertex-program branches on the transform branch bits ---------------------------------
# THE GREY SHAPE (2026-12-11). Sly 1's world vertex program (vp 239f8da4d0a91b3f) starts with
#   BRB @1 -> 21  -- skip the 4-bone skinning block (instructions 2..20) when a TRANSFORM_BRANCH_BITS bit says so
# BRB/CLB ("branch/call on boolean") were emitted as a fall-through, so EVERY draw ran the skinning block. A static
# mesh drawn with that program but with attribute 1 (weights, float4 stride 16) still pointing at a stale array
# blended its vertices with garbage weights x the matrix rows in c[32..43]: triangles hundreds of units long, i.e.
# the flat grey/tan planes over the title screen and rooftops (draws with n=84/83/44/68 verts, pixel-diffed and
# vertex-dumped with the diagnostics above: a1 = (0,1,0,0) for v0..5 then 1056.86/3921.41/-nan...).
# RSX semantics (RPCS3 VertexProgramDecompiler::GetOptionalBranchCond): D3[23:27] = bit index into
# NV4097_SET_TRANSFORM_BRANCH_BITS (0x1FF8), D3[28] = taken when the bit is set (else when clear); the target is
# the usual branch address. The bits are a draw-time register, not part of the program, so they reach the shader
# through the two unused .w lanes of the viewport rows after the 512 constants (vp_posscale.w = bits[0:15],
# vp_posoffset.w = bits[16:31], exact in a float). Only the draw engine (which fills them) turns this on; other
# callers of the decompiler keep the old fall-through.
VD = 'libs/video/rsx_vp_decompiler.c'
edit(VD, 'sly1:brb1', 'void rsx_vp_set_branch_base(u32 start_slot) { s_vp_branch_base = start_slot; }\n', r"""/* sly1:brb1 -- BRB/CLB read the transform branch bits from vp_posscale.w / vp_posoffset.w (set by the caller) */
static int s_vp_brb_live;
void rsx_vp_set_branch_bits_live(int on) { s_vp_brb_live = on; }
""")
replace(VD, 'sly1:brb2',
        """            else {                                         /* BRB/CLB: boolean-register branches */
                n_flow_skipped++;""",
        """            else if (s_vp_brb_live && (sca_op == 0x11 || sca_op == 0x12)) {   /* sly1:brb2 -- BRB/CLB on the branch bits */
                char bc[64];
                snprintf(bc, sizeof bc, "((_bb & %uu) %s 0u)", 1u << ((d3 >> 23) & 31u), ((d3 >> 28) & 1u) ? "!=" : "==");
                if (sca_op == 0x11)
                    snprintf(flow_term, sizeof flow_term, "        _pc = %s ? %u : %d; /* BRB */\\n", bc, tgt, next);
                else
                    snprintf(flow_term, sizeof flow_term,
                             "        if (%s) { _cs[_csp] = %d; _csp = min(_csp + 1, 7); _pc = %u; } else _pc = %d; /* CLB */\\n",
                             bc, next, tgt, next);
            }
            else {                                         /* BRB/CLB: boolean-register branches */
                n_flow_skipped++;""")
edit(VD, 'sly1:brb3', '    if (has_flow)\n        emit(&o, "    int _pc = 0; int _cs[8]; int _csp = 0;\\n"', r"""    if (has_flow && s_vp_brb_live)   /* sly1:brb3 -- the transform branch bits */
        emit(&o, "    uint _bb = (uint)vp_posscale.w | ((uint)vp_posoffset.w << 16);\n");
""", before=True)
replace(DE, 'sly1:brb4',
        """        vi = rsx_vp_decompile_compact_ex(vp_uc, vp_instrs * 16u, vtex_mask,
                                         layout->mask, s_vs_hlsl,
                                         sizeof s_vs_hlsl);""",
        """        { extern void rsx_vp_set_branch_bits_live(int on); rsx_vp_set_branch_bits_live(1); }   /* sly1:brb4 */
        vi = rsx_vp_decompile_compact_ex(vp_uc, vp_instrs * 16u, vtex_mask,
                                         layout->mask, s_vs_hlsl,
                                         sizeof s_vs_hlsl);
        { extern void rsx_vp_set_branch_bits_live(int on); rsx_vp_set_branch_bits_live(0); }""")
replace(DE, 'sly1:brb5',
        """        xf[6] = vp.translate[2];
    }
""",
        """        xf[6] = vp.translate[2];
    }
    {   /* sly1:brb5 -- NV4097_SET_TRANSFORM_BRANCH_BITS for the program's BRB/CLB (vp_posscale.w, vp_posoffset.w) */
        const u32 bb = rsx_dsp_reg(&g.rsx, 0x1FF8);
        xf[3] = (float)(bb & 0xFFFFu); xf[7] = (float)(bb >> 16);
    }
""")

# ---- main-located (IO) resolve ---------------------------------------------------------------------
# A caller that KNOWS an offset is MAIN (vertex array bit 31, texture/surface location bits) went through
# cellGcmResolveOffset, whose "this page number was once derived from a LOCAL EA" shortcut sends it to VRAM.
# Sly 1 maps 74 MB of main memory (MapMainMemory 0x40500000, offsets 0x100000..) and also converts VRAM EAs
# whose offset pages overlap (0x034xxxxx): its main-memory vertex colour arrays (unorm8x4, attributes 3/4/9)
# were fetched from VRAM -- zeros (black geometry) or unrelated bytes (the rainbow tint). On the RSX a MAIN
# offset is ALWAYS translated by the IO table (RPCS3 rsx::get_address, CELL_GCM_LOCATION_MAIN); only an
# offset the table does not map keeps the old guess.
replace('libs/video/cellGcmSys.c', 'sly1:main-io',
        '''    if (local)
        return s_config.localAddress + offset;
    return cellGcmResolveOffset(offset);
}''',
        '''    if (local)
        return s_config.localAddress + offset;
    {   /* sly1:main-io -- MAIN: the IO table first, never the local-page shortcut (RPCS3 get_address) */
        const u32 ea = cellGcmResolveIO(offset);
        if (ea) return ea;
    }
    return cellGcmResolveOffset(offset);
}''')

# ---- texfp (diagnostic) ----------------------------------------------------------------------------
# PS3RECOMP_ENG_TEXFP=<fp structural hash, hex | all>[:<max lines>]: for draws of that fragment program, every enabled
# texture unit's raw state (format, size, mips, wrap, filter, control0 LOD range, border) and the vertex colour
# attribute, once per distinct state.
edit(DE, 'sly1:texfp', '    /* eng texwatch: PS3RECOMP_ENG_TEXWATCH=<hex>[,..] -- what a watched texture offset resolves to */\n', r"""    { static unsigned long long want = ~0ull; static u32 left = 40; static u64 seen[4096]; static u32 ns; static int all;   /* sly1:texfp */
      if (want == ~0ull) { const char* e = getenv("PS3RECOMP_ENG_TEXFP"); want = e && *e ? strtoull(e, NULL, 16) : 0; if (e && !strncmp(e, "all", 3)) { all = 1; want = 1; }
                           const char* c = e ? strchr(e, ':') : NULL; if (c) left = (u32)atoi(c + 1); }
      if (want && left && (all || (unsigned long long)eng_current_fp_structural() >> 32 == want >> 32)) {
          for (u32 u = 0; u < RSX_BE_MAX_TEXTURES; u++) {
              rsx_dsp_texture t; rsx_dsp_get_texture(&g.rsx, u, &t);
              if (!t.enabled) continue;
              u64 k = ((u64)t.offset << 24) ^ ((u64)t.wrap * 31u) ^ ((u64)t.filter << 7) ^ t.control0 ^ ((u64)t.border_color << 3);
              u32 i = 0; while (i < ns && seen[i] != k) i++;
              if (i < ns) continue;
              if (ns < 4096) seen[ns++] = k;
              left--;
              fprintf(stderr, "[texfp] fp=%016llx f=%u d=%u unit %u h%u loc %u off 0x%08X fmt 0x%02X %ux%u mips %u pitch %u remap 0x%08X filter 0x%08X ctl0 0x%08X wrap 0x%08X border 0x%08X\n",
                      (unsigned long long)eng_current_fp_structural(), g.frames, g.guest_draws, u, textures[u], t.location, t.offset, t.format, t.width, t.height, t.mipmaps, t.pitch,
                      t.remap, t.filter, t.control0, t.wrap, t.border_color);
          } } }
""", before=True)
# ---- lodbias: the RSX texture LOD bias --------------------------------------------------------------
# SET_TEXTURE_FILTER [12:0] is a signed 4.8 fixed-point LOD bias that the hardware adds to the computed LOD
# (RPCS3 fragment_texture::bias()). The engine decoded min/max LOD but ignored the bias ("the reference leaves it
# at zero"), so a title that sharpens (negative) or softens a texture with it sampled a different mip than on the
# console. Every texture Paris binds has bias 0 (checked with sly1:texfp), so nothing changes there.
# PS3_TEX_LODBIAS=0 turns it off.
replace('libs/video/rsx_draw_engine.h', 'sly1:lodbias',
        '    float min_lod, max_lod;\n} rsx_be_sampler_desc;',
        '    float min_lod, max_lod;\n    float lod_bias;   /* sly1:lodbias -- SET_TEXTURE_FILTER [12:0], signed 4.8 fixed point (PS3_TEX_LODBIAS=0: 0) */\n} rsx_be_sampler_desc;')
replace(DE, 'sly1:lodbias2',
        '    if (out->max_lod < out->min_lod) out->max_lod = out->min_lod;\n}\n\n/* ---- pipelines',
        '    if (out->max_lod < out->min_lod) out->max_lod = out->min_lod;\n'
        '    {   /* sly1:lodbias2 */\n'
        '        static int on = -1;\n'
        '        if (on < 0) { const char* e = getenv("PS3_TEX_LODBIAS"); on = e && *e ? atoi(e) : 1; }\n'
        '        s32 b = (s32)(filter & 0x1FFFu); if (b & 0x1000) b -= 0x2000;\n'
        '        out->lod_bias = on ? (float)b / 256.0f : 0.0f;\n'
        '    }\n}\n\n/* ---- pipelines')
VK = 'libs/video/rsx_vulkan_backend.c'
replace(VK, 'sly1:lodbias3',
        '| ((u64)(d->border & 3u) << 48);   /* vk border */',
        '| ((u64)(d->border & 3u) << 48)   /* vk border */\n'
        '                  | ((u64)((u32)(int)lrintf(d->lod_bias * 16.0f) & 0x3FFu) << 50);   /* sly1:lodbias3 */')
edit(VK, 'sly1:lodbias4', '    /* vk border: SET_TEXTURE_BORDER_COLOR (desc.border) -- was always transparent black,',
     '    sci.mipLodBias = d->lod_bias > 8.0f ? 8.0f : d->lod_bias < -8.0f ? -8.0f : d->lod_bias;   /* sly1:lodbias4 */\n', before=True)
print(f'sly1_patch_toolkit: {changed} edit(s)')
