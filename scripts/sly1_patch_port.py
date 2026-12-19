"""Turn a copy of the inFAMOUS 2 port template (infamous2-recomp/infamous2-lle) into a Sly 1 one: the
executable-specific numbers in rebuild.py and stubs.cpp, and inFAMOUS-only steps made optional or removed.
The Sly Collection equivalent of infamous-ps5's tools/if1_patch_port.py. Run after infamous-ps5's
tools/if2_patch_rebuild.py. Idempotent: every edit is anchor-based, skipped when its result is already
there, and stops (never skips silently) when its anchor is missing.

Executable: Sly1.elf (The Sly Collection, USA disc BCUS98246, USRDIR/Sly1.self decrypted by RPCS3 --decrypt;
sha256 efaa11e8727134c5cb5574da0f5801d4ec72713b7d32f9087127080dd7cb9142, 3,591,528 bytes). rebuild.py reads it as <out>/infamous2/game/EBOOT.elf, and the
PPU step's file names (out/EBOOT.functions.json, out/EBOOT.imports.json) follow from that name.

Numbers (scripts/sly1_map.sh: ppu_loader.py + extract_spu_images.py + infamous-ps5 tools/find_spu_elfs.py):
  TITLE_ID       BCUS98246   (PS3_GAME/PARAM.SFO TITLE_ID; inFAMOUS 2 port: NPUA80638)
  APP_VER        01.00       (PARAM.SFO; only used by the 'game' step's warning, which this build skips)
  code end       0x299a30    (142 import stubs 0x298870..0x299a10; last stub 0x299a10 + 0x20, as
                              if1_patch_port.py derives inFAMOUS 1's 0x55dc4c; inFAMOUS 2: 0x742e18)
  SPU images     4 embedded SPU ELFs, all entry 0x4080 (found by extract_spu_images.py itself, by content):
                   file 0x2B7200 (guest 0x2C7200)  76,588 B   spu_0000_at_002B7200
                   file 0x2C9D80 (guest 0x2D9D80) 142,800 B   spu_0001_at_002C9D80
                   file 0x2ECB80 (guest 0x2FCB80)  78,616 B   spu_0002_at_002ECB80
                   file 0x2FFF00 (guest 0x30FF00)  32,256 B   spu_0003_at_002FFF00
  policy module  file 0x307D00 (guest 0x317D00), 12032 B, LS 0xA00, interrupt handler 0xA2C: Sly 1's own copy
                 of the Wws_Job SPURS policy module (inFAMOUS 2: file 0x8D5B00, 11904 B). It has no "wwsjob"
                 string (raw code), so the first lift (2026-12-10) missed it; the 2026-12-11 run log showed
                 the SPURS kernel DMA it in ("[spu-ovl] ... GET ea=0x00317D00 -> LS 0x00A00 size=12032") and
                 run it in the SPU interpreter, which never takes the stall-and-notify interrupt (vector at
                 LS 0 = br 0xA2C), so g_WwsJob_loadJobState (LS 0x12A0) stayed kReadCommands(1) and the job
                 manager spun forever. Carved, wrapped and lifted with --extra-funcs 0xA2C exactly like
                 inFAMOUS 2's, and registered in stubs.cpp (WWSJOB_PM_*: image 5, after spu_0000..0003).
  extra SPU entries none. inFAMOUS 2's --extra-funcs (policy module 0xA2C, spu_0000 0x9C84/0x9DB8) and
                 JOBMOD_EXTRA (job modules 0x15280/0x155EC, data modules 0x6C44/0x6C64) name inFAMOUS 2's
                 code; the SPU interpreter covers entry points the lift lacks.
  job modules    Sucker Punch "C0DEC0DE" job modules / "DA7ABA5E" data modules / relocatable jobs: Sly 1 has
                 4 C0DEC0DE hits (all inside spu_0000's image) and no DA7ABA5E; every jobs sub-step is made
                 optional (a WARN instead of a failed build when the executable has none).
  firmware       unchanged: the same decrypted PS3 firmware 4.93 liblv2/libsysmodule/libsre as infamous-ps5
                 ("fw493"), so the libsre SPU kernel --body offsets stay as they are.

Port files (copied into the port by rebuild.py's 'port' step, so edited here in the source tree):
  stubs.cpp      ps3_load_prx_modules(): Sly 1's Wws_Job policy-module region, and HLE handlers for two
                 unresolved imports (cellVideoOutGetScreenSize 0xFAA275A4, cellSaveDataEnableOverlay
                 0xE7FA820B)
  gpu_light.c    empty infamous2_gpu_light_install (inFAMOUS 2's GPU light offload hooks its own job module)
  gpu_ssao.c     empty infamous2_gpu_ssao_install (same, SSAO)
  run.sh         PS3_TITLE "Sly Cooper and the Thievius Raccoonus", PS3_LANG default en (the template's pt
                 is for inFAMOUS 2's Brazilian dub)
Kept as they are: main.cpp (after if2_patch_rebuild.py: Linux VM, Vulkan present, vblank 59.94), edge_watch.c
(only active with PS3_EDGE_WATCH=1), game_patches.cpp (PS3_PATCHES reads RPCS3 patches keyed by this ELF's own
PPU hash; PS3_ASPECT is hash-checked against inFAMOUS 2 and leaves any other executable alone).
Not applied: if1_patch_port.py's inFAMOUS 1-only edits (language list, RPCS3 data patches, unstable-audio
switch, PPU_VM_BASE_CONST guest base).

usage: sly1_patch_port.py <port src dir (.../src/infamous2-lle)>
"""
import sys
from pathlib import Path

port = Path(sys.argv[1])


def edit_file(path, tag, pairs):
    """Apply (old, new) pairs: skip a pair whose new text is already there, stop if old is not there once."""
    t = path.read_text()
    changed = False
    for old, new in pairs:
        if new and new in t and (old not in t or old in new):
            continue
        n = t.count(old)
        if n != 1:
            sys.exit(f"{path.name}: {tag}: anchor found {n} times, expected 1: {old[:80]!r}")
        t = t.replace(old, new, 1)
        changed = True
    if changed:
        path.write_text(t)
    print(f"{path.name}: {tag}: {'applied' if changed else 'already there'}")


# ---- rebuild.py -------------------------------------------------------------------------------------------
r = port / "tools" / "rebuild.py"
OPTIONAL = "        except StepError:\n            emit('WARN', 'jobs', '%s')\n"
edit_file(r, "Sly 1 numbers", [
    ("TITLE_ID = 'NPUA80638'", "TITLE_ID = 'BCUS98246'"),
    ("TESTED_APP_VER = '01.03'", "TESTED_APP_VER = '01.00'"),
    ("TESTED_EBOOT_ELF_SHA256 = '3bfe08df4e2ed1201a83be3d38f13a66e900153dd4071f25a35c3c95a1717298'",
     "TESTED_EBOOT_ELF_SHA256 = 'efaa11e8727134c5cb5574da0f5801d4ec72713b7d32f9087127080dd7cb9142'   # Sly1.elf"),
    ("'--code-end', '0x742e18'", "'--code-end', '0x299a30'"),
    ("JOBMOD_EXTRA = (('jobmod_ab654d30fd90_efe70', ('0x15280', '0x155EC')),\n"
     "                ('jobmod_cbb4b5c85d75_e59f8', ('0x6C44', '0x6C64')))",
     "JOBMOD_EXTRA = ()   # Sly 1: none (see tools/sly1_patch_port.py)"),
])
def edit_any(path, tag, olds, new):
    """Replace whichever of `olds` is in the file (exactly once) by `new`; skip if `new` is already there.
    For an edit whose target text changed between versions of this script (the older result is one of olds)."""
    t = path.read_text()
    if new in t:
        print(f"{path.name}: {tag}: already there")
        return
    for old in olds:
        if t.count(old) == 1:
            path.write_text(t.replace(old, new, 1))
            print(f"{path.name}: {tag}: applied")
            return
    sys.exit(f"{path.name}: {tag}: none of {len(olds)} anchors found once")


# SPU step: Sly 1's own Wws_Job policy module (see the docstring, "policy module") is carved, wrapped and
# lifted the way inFAMOUS 2's is, at Sly 1's numbers; no inFAMOUS 2 extra entry points.
PM_IF2 = ("        # the Wws_Job policy module: a raw blob the title hands to\n"
          "        # cellSpursAddWorkload (guest 0x8E5B00, 11904 bytes, file offset 0x8D5B00)\n"
          "        with open(self.elf, 'rb') as f:\n"
          "            f.seek(0x8D5B00)\n"
          "            blob = f.read(11904)\n"
          "        pm = os.path.join(self.port, 'out', 'wwsjob_pm.bin')\n"
          "        with open(pm, 'wb') as f:\n"
          "            f.write(blob)\n"
          "        self.run('spu', [self.py, self.T('wrap_spu_elf.py'), 'out/wwsjob_pm.bin', '--base', '0xA00',\n"
          "                         '--entry', '0xA00', '--out', 'spu/images/wwsjob_pm_at_008E5B00.elf'], cwd=self.port)\n")
PM_SLY_OLD = ("        # Sly 1: no Wws_Job policy module to carve (inFAMOUS 2 only); its SPURS job chains run\n"
              "        # through the lifted libsre.\n")
PM_SLY = ("        # Sly 1's Wws_Job policy module: a raw blob the title hands to cellSpursAddWorkload\n"
          "        # (guest 0x317D00, 12032 bytes, file offset 0x307D00), DMA'd to LS 0xA00 (sly1_patch_port.py)\n"
          "        with open(self.elf, 'rb') as f:\n"
          "            f.seek(0x307D00)\n"
          "            blob = f.read(12032)\n"
          "        pm = os.path.join(self.port, 'out', 'wwsjob_pm.bin')\n"
          "        with open(pm, 'wb') as f:\n"
          "            f.write(blob)\n"
          "        self.run('spu', [self.py, self.T('wrap_spu_elf.py'), 'out/wwsjob_pm.bin', '--base', '0xA00',\n"
          "                         '--entry', '0xA00', '--out', 'spu/images/wwsjob_pm_at_00317D00.elf'], cwd=self.port)\n")
edit_any(r, "Sly 1 policy module carve", [PM_IF2, PM_SLY_OLD], PM_SLY)
edit_any(r, "Sly 1 SPU lift args", [
    "'--constructor', '--title', 'infamous2', '--eboot', self.elf,\n"
    "                         '--extra-funcs', 'wwsjob_pm_at_008E5B00=0xA2C',\n"
    "                         '--extra-funcs', 'spu_0000_at_007FA100=' + ','.join(SPU_IMAGE_EXTRA)],",
    "'--constructor', '--title', 'sly1', '--eboot', self.elf],"],
    "'--constructor', '--title', 'sly1', '--eboot', self.elf,\n"
    "                         '--extra-funcs', 'wwsjob_pm_at_00317D00=0xA2C'],")
# jobs step: every sub-step optional (Sly 1 may have none of inFAMOUS's job/data/relocatable modules).
edit_file(r, "Sly 1 optional jobs", [
    ("        self.run('jobs', [self.py, os.path.join(tools, 'extract_eboot_jobmods.py'), self.elf,\n"
     "                          '--out', 'spu/jobmods'], cwd=self.port)\n"
     "        self.run('jobs', [self.py, self.T('lift_jobmods.py'), '--jobmods', 'spu/jobmods', '--out', 'spu',\n"
     "                          '--register', 'spu/jobmods_register.c', '--symbol-prefix', 'infamous2'], cwd=self.port)\n",
     "        try:\n"
     "            self.run('jobs', [self.py, os.path.join(tools, 'extract_eboot_jobmods.py'), self.elf,\n"
     "                              '--out', 'spu/jobmods'], cwd=self.port)\n"
     "            self.run('jobs', [self.py, self.T('lift_jobmods.py'), '--jobmods', 'spu/jobmods', '--out', 'spu',\n"
     "                              '--register', 'spu/jobmods_register.c', '--symbol-prefix', 'infamous2'],\n"
     "                     cwd=self.port)\n"
     + OPTIONAL % 'no C0DEC0DE job modules lifted from this executable'),
    ("        self.run('jobs', [self.py, os.path.join(tools, 'lift_datamods.py'), self.elf,\n"
     "                          '--out', 'spu', '--extra', '0x6C44,0x6C64'], cwd=self.port)\n",
     "        try:\n"
     "            self.run('jobs', [self.py, os.path.join(tools, 'lift_datamods.py'), self.elf,\n"
     "                              '--out', 'spu'], cwd=self.port)\n"
     + OPTIONAL % 'no data modules in this executable'),
    ("        self.run('jobs', [self.py, os.path.join(tools, 'lift_relocmods.py'), self.elf, '--out', 'spu'],\n"
     "                 cwd=self.port)\n",
     "        try:\n"
     "            self.run('jobs', [self.py, os.path.join(tools, 'lift_relocmods.py'), self.elf, '--out', 'spu'],\n"
     "                     cwd=self.port)\n"
     + OPTIONAL % 'no relocatable jobs in this executable'),
])

# ---- stubs.cpp: Sly 1's Wws_Job policy-module region --------------------------------------------------------
# The image id is the one build_spu_workloads.py gives wwsjob_pm_at_00317D00.elf: images are numbered from 1
# in name order (spu_0000..spu_0003 = 1..4), so the policy module is 5. sly1_build.sh checks it against
# spu/spu_workloads.c after the SPU step.
edit_file(port / "stubs.cpp", "Sly 1 policy module numbers", [
    ("#define WWSJOB_PM_EA    0x008E5B00u\n#define WWSJOB_PM_SIZE  11904u\n#define WWSJOB_PM_IMAGE 3\n",
     "#define WWSJOB_PM_EA    0x00317D00u   /* Sly 1 (inFAMOUS 2: 0x008E5B00) */\n"
     "#define WWSJOB_PM_SIZE  12032u        /* Sly 1 (inFAMOUS 2: 11904) */\n"
     "#define WWSJOB_PM_IMAGE 5             /* Sly 1: after spu_0000..0003 (inFAMOUS 2: 3) */\n"),
])
# Two firmware imports Sly 1 calls that the HLE library does not answer ("[hle] unresolved NID", which returns
# 0 without a word). NIDs = sha1(name + the PS3 NID suffix)[:4] LE (scripts/nid_lookup.py). Behaviour as RPCS3's:
#   cellSysutilAvconfExt 0xFAA275A4 cellVideoOutGetScreenSize(videoOut, float* screenSize): the physical screen
#     size in inches, which only a 3D TV reports; RPCS3 (3D off) leaves *screenSize alone and returns
#     CELL_VIDEO_OUT_ERROR_VALUE_IS_NOT_SET (0x8002B228); a NULL pointer is ILLEGAL_PARAMETER (0x8002B222),
#     a video out other than PRIMARY (0) UNSUPPORTED_VIDEO_OUT (0x8002B225).
#   cellSysutil 0xE7FA820B cellSaveDataEnableOverlay(int enable): a UI hint, void in RPCS3 (r3 = 0).
HLE_FNS = '''
/* Sly 1: firmware imports the HLE library leaves unresolved (scripts/sly1_patch_port.py), as RPCS3 answers them. */
#include "ppu_recomp.h"
extern "C" void ps3_hle_register_ctx(uint32_t nid, const char* name, void (*fn)(ppu_context*));
static void sly1_cellVideoOutGetScreenSize(ppu_context* ctx)   /* cellSysutilAvconfExt 0xFAA275A4 */
{
    const uint32_t videoOut = (uint32_t)ctx->gpr[3], screenSize = (uint32_t)ctx->gpr[4];
    int32_t rc;
    if (!screenSize) rc = (int32_t)0x8002B222;        /* CELL_VIDEO_OUT_ERROR_ILLEGAL_PARAMETER */
    else if (videoOut != 0) rc = (int32_t)0x8002B225; /* CELL_VIDEO_OUT_ERROR_UNSUPPORTED_VIDEO_OUT */
    else rc = (int32_t)0x8002B228;                    /* CELL_VIDEO_OUT_ERROR_VALUE_IS_NOT_SET: no 3D TV */
    { static int n = 0; if (n++ < 4) fprintf(stderr, "[cellAvconfExt] VideoOutGetScreenSize(out=%u) -> 0x%08X (no 3D TV)\\n", videoOut, (uint32_t)rc); }
    ctx->gpr[3] = (uint64_t)(int64_t)rc;
}
static void sly1_cellSaveDataEnableOverlay(ppu_context* ctx)   /* cellSysutil 0xE7FA820B */
{
    { static int n = 0; if (n++ < 4) fprintf(stderr, "[cellSaveData] EnableOverlay(%d)\\n", (int)(int32_t)ctx->gpr[3]); }
    ctx->gpr[3] = 0;
}

extern "C" void ps3_load_prx_modules(void)
'''
edit_any(port / "stubs.cpp", "Sly 1 HLE imports", [
    "\nextern \"C\" void ps3_load_prx_modules(void)\n"], HLE_FNS)
edit_any(port / "stubs.cpp", "Sly 1 policy module region", [
    "extern \"C\" void ps3_load_prx_modules(void)\n{\n"
    "    /* Sly 1: no Wws_Job policy module (inFAMOUS 2's WWSJOB_PM_* above name inFAMOUS 2's EBOOT). */\n}\n",
    "extern \"C\" void ps3_load_prx_modules(void)\n{\n"
    "    spu_overlay_register_region_at(WWSJOB_PM_EA, 0xA00u, WWSJOB_PM_SIZE, WWSJOB_PM_IMAGE);\n}\n"],
    "extern \"C\" void ps3_load_prx_modules(void)\n{\n"
    "    /* Sly 1's Wws_Job policy module (numbers above; tools: scripts/sly1_patch_port.py). */\n"
    "    spu_overlay_register_region_at(WWSJOB_PM_EA, 0xA00u, WWSJOB_PM_SIZE, WWSJOB_PM_IMAGE);\n"
    "    ps3_hle_register_ctx(0xFAA275A4u, \"cellVideoOutGetScreenSize\", sly1_cellVideoOutGetScreenSize);\n"
    "    ps3_hle_register_ctx(0xE7FA820Bu, \"cellSaveDataEnableOverlay\", sly1_cellSaveDataEnableOverlay);\n}\n")

# ---- inFAMOUS 2's GPU offloads hook its own job modules: empty for Sly 1 ------------------------------------
(port / "gpu_light.c").write_text(
    "/* Sly 1: no GPU light offload (inFAMOUS 2's hooks name its own light job module). */\n"
    "void infamous2_gpu_light_install(void) {}\n")
(port / "gpu_ssao.c").write_text(
    "/* Sly 1: no GPU SSAO offload (inFAMOUS 2's hooks name its own SSAO job module). */\n"
    "void infamous2_gpu_ssao_install(void) {}\n")
print("gpu_light.c, gpu_ssao.c: empty installers")

# ---- run.sh: title and language -----------------------------------------------------------------------------
edit_file(port / "run.sh", "Sly 1 title/lang", [
    ("export PS3_TITLE=\"inFAMOUS 2\"", "export PS3_TITLE=\"Sly Cooper and the Thievius Raccoonus\""),
    ("    export PS3_LANG=pt\n", "    export PS3_LANG=en\n"),
])

print("Sly 1 port numbers applied")
