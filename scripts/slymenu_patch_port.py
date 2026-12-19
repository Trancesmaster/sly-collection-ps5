"""Turn a copy of the inFAMOUS 2 port template (infamous2-recomp/infamous2-lle) into one for The Sly Collection's own menu
program (USRDIR/EBOOT.BIN, decrypted to EBOOT.elf). Run after infamous-ps5's tools/if2_patch_rebuild.py. Idempotent
(anchor-based, stops when an anchor is missing). Derived from sly3_patch_port.py; differences: this executable is NOT the Sanzaru
game engine but the "MCGames" front end (21 small SPU ELFs, entry 0xC8; libgem/camera/mic/net imports), has no Wws_Job policy module
and no C0DEC0DE/DA7ABA5E job modules.

EBOOT.elf: sha256 ebb5b40ca6482f53a38abf2bf20aaf80a71fee41628b429eaeaf067239530071, 7,182,768 bytes.
  TITLE_ID BCUS98246, APP_VER 01.00
  code end 0x5ac400 (226 import stubs 0x5aa7c0..0x5ac3e0, +0x20)
  SPU images: 21 embedded SPU ELFs (found by extract_spu_images.py)
  HLE imports it needs that the library leaves unresolved: 0xFAA275A4 cellVideoOutGetScreenSize, 0xE7FA820B cellSaveDataEnableOverlay
  (more are added after the first runs, see work/SLYMENU_LIFT.md)

usage: slymenu_patch_port.py <port src dir (.../src/infamous2-lle)>
"""
import sys
from pathlib import Path

port = Path(sys.argv[1])


def edit_file(path, tag, pairs):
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


def edit_any(path, tag, olds, new):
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


r = port / "tools" / "rebuild.py"
OPTIONAL = "        except StepError:\n            emit('WARN', 'jobs', '%s')\n"
edit_file(r, "Sly menu numbers", [
    ("TITLE_ID = 'NPUA80638'", "TITLE_ID = 'BCUS98246'"),
    ("TESTED_APP_VER = '01.03'", "TESTED_APP_VER = '01.00'"),
    ("TESTED_EBOOT_ELF_SHA256 = '3bfe08df4e2ed1201a83be3d38f13a66e900153dd4071f25a35c3c95a1717298'",
     "TESTED_EBOOT_ELF_SHA256 = 'ebb5b40ca6482f53a38abf2bf20aaf80a71fee41628b429eaeaf067239530071'   # collection EBOOT.BIN"),
    ("'--code-end', '0x742e18'", "'--code-end', '0x5ac400'"),
    ("JOBMOD_EXTRA = (('jobmod_ab654d30fd90_efe70', ('0x15280', '0x155EC')),\n"
     "                ('jobmod_cbb4b5c85d75_e59f8', ('0x6C44', '0x6C64')))",
     "JOBMOD_EXTRA = ()   # Sly menu: none"),
])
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
PM_MENU = "        # Sly menu: no Wws_Job policy module (slymenu_patch_port.py)\n"
edit_any(r, "Sly menu no policy module", [PM_IF2], PM_MENU)
edit_any(r, "Sly menu SPU lift args", [
    "'--constructor', '--title', 'infamous2', '--eboot', self.elf,\n"
    "                         '--extra-funcs', 'wwsjob_pm_at_008E5B00=0xA2C',\n"
    "                         '--extra-funcs', 'spu_0000_at_007FA100=' + ','.join(SPU_IMAGE_EXTRA)],"],
    "'--constructor', '--title', 'slymenu', '--eboot', self.elf],")
edit_file(r, "Sly menu optional jobs", [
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

HLE_FNS = '''
/* Sly menu: firmware imports the HLE library leaves unresolved (scripts/slymenu_patch_port.py), as RPCS3 answers them. */
#include "ppu_recomp.h"
extern "C" void ps3_hle_register_ctx(uint32_t nid, const char* name, void (*fn)(ppu_context*));
static void slymenu_cellVideoOutGetScreenSize(ppu_context* ctx)   /* cellSysutilAvconfExt 0xFAA275A4 */
{
    const uint32_t videoOut = (uint32_t)ctx->gpr[3], screenSize = (uint32_t)ctx->gpr[4];
    int32_t rc;
    if (!screenSize) rc = (int32_t)0x8002B222;
    else if (videoOut != 0) rc = (int32_t)0x8002B225;
    else rc = (int32_t)0x8002B228;                    /* VALUE_IS_NOT_SET: no 3D TV */
    ctx->gpr[3] = (uint64_t)(int64_t)rc;
}
static void slymenu_cellSaveDataEnableOverlay(ppu_context* ctx)   /* cellSysutil 0xE7FA820B */
{
    ctx->gpr[3] = 0;
}

extern "C" void ps3_load_prx_modules(void)
'''
if "slymenu_cellVideoOutGetScreenSize" in (port / "stubs.cpp").read_text():   # (the exitspawn block sits between it and ps3_load_prx_modules)
    print("stubs.cpp: Sly menu HLE imports: already there")
else:
    edit_any(port / "stubs.cpp", "Sly menu HLE imports", ["\nextern \"C\" void ps3_load_prx_modules(void)\n"], HLE_FNS)
edit_any(port / "stubs.cpp", "Sly menu registrations", [
    "extern \"C\" void ps3_load_prx_modules(void)\n{\n"
    "    spu_overlay_register_region_at(WWSJOB_PM_EA, 0xA00u, WWSJOB_PM_SIZE, WWSJOB_PM_IMAGE);\n}\n"],
    "extern \"C\" void ps3_load_prx_modules(void)\n{\n"
    "    /* Sly menu: no policy module; HLE answers (tools: scripts/slymenu_patch_port.py). */\n"
    "    ps3_hle_register_ctx(0xFAA275A4u, \"cellVideoOutGetScreenSize\", slymenu_cellVideoOutGetScreenSize);\n"
    "    ps3_hle_register_ctx(0xE7FA820Bu, \"cellSaveDataEnableOverlay\", slymenu_cellSaveDataEnableOverlay);\n}\n")

# ---- exitspawn2: how the menu starts a game (Phase 1 finding) --------------------------------------------------
# NOTE: the NID cannot be hooked with ps3_hle_register_ctx (the LLE liblv2 export wins in ps3_hle_call, and the game ends in lv2
# syscall 26 with a packed buffer), so scripts/slymenu_exitfix.py makes the generated import stub call this handler directly.
# The menu prints "Start launching /dev_bdvd/PS3_GAME/USRDIR/Sly<N>.self" and calls the sysPrxForUser import
# sys_game_process_exitspawn2 (NID 0x67F9FEDB: path, argv, envp, data, data_size, priority, flags). The handler below
# (port-only code in stubs.cpp, NOT the shared runtime) logs every argument, writes the path to $SLYMENU_LAUNCH_FILE if set,
# then hands over to slymenu_launch_hook(path) when the build defines one (the PS5 glue does), else exits the process (the
# Linux host test: the "exit" half of exitspawn).
EXIT_FNS = r"""/* slymenu:exitspawn2 */
extern "C" int slymenu_launch_hook(const char* path) __attribute__((weak));
static std::string slymenu_guest_str(uint32_t ea)
{
    std::string s;
    if (!ea) return "(null)";
    for (int i = 0; i < 512; i++) { char c = (char)vm_read8(ea + i); if (!c) break; s += c; }
    return s;
}
extern "C" void slymenu_exitspawn2(ppu_context* ctx)   /* called from the generated import stub func_005AC1A0 (scripts/slymenu_exitfix.py) */
{
    const uint32_t path = (uint32_t)ctx->gpr[3], argv = (uint32_t)ctx->gpr[4], envp = (uint32_t)ctx->gpr[5];
    const uint32_t data = (uint32_t)ctx->gpr[6], dsize = (uint32_t)ctx->gpr[7];
    const int prio = (int)(int32_t)ctx->gpr[8]; const uint64_t flags = ctx->gpr[9];
    const std::string p = slymenu_guest_str(path);
    fprintf(stderr, "[slymenu] exitspawn2(path='%s' argv=0x%X envp=0x%X data=0x%X size=%u prio=%d flags=0x%llX)\n",
            p.c_str(), argv, envp, data, dsize, prio, (unsigned long long)flags);
    for (int i = 0; argv && i < 16; i++) { uint32_t a = vm_read32(argv + 4 * i); if (!a) break;
        fprintf(stderr, "[slymenu]   argv[%d]='%s'\n", i, slymenu_guest_str(a).c_str()); }
    for (int i = 0; envp && i < 16; i++) { uint32_t a = vm_read32(envp + 4 * i); if (!a) break;
        fprintf(stderr, "[slymenu]   envp[%d]='%s'\n", i, slymenu_guest_str(a).c_str()); }
    if (const char* f = getenv("SLYMENU_LAUNCH_FILE")) { if (FILE* o = fopen(f, "w")) { fprintf(o, "%s\n", p.c_str()); fclose(o); } }
    if (slymenu_launch_hook) slymenu_launch_hook(p.c_str());
    fflush(stderr); fflush(stdout);
    _exit(0);
}

"""
edit_any(port / "stubs.cpp", "Sly menu exitspawn2 handler", [
    "\nextern \"C\" void ps3_load_prx_modules(void)\n{\n    /* Sly menu: no policy module;"],
    "\n" + EXIT_FNS + "extern \"C\" void ps3_load_prx_modules(void)\n{\n    /* Sly menu: no policy module;")
edit_file(port / "stubs.cpp", "Sly menu includes", [
    ("#include <cstdio>\n#include <cstring>\n", "#include <cstdio>\n#include <cstdlib>\n#include <cstring>\n#include <string>\n#include <unistd.h>\n")])

(port / "gpu_light.c").write_text("/* Sly menu: no GPU light offload. */\nvoid infamous2_gpu_light_install(void) {}\n")
(port / "gpu_ssao.c").write_text("/* Sly menu: no GPU SSAO offload. */\nvoid infamous2_gpu_ssao_install(void) {}\n")
print("gpu_light.c, gpu_ssao.c: empty installers")
edit_file(port / "run.sh", "Sly menu title/lang", [
    ("export PS3_TITLE=\"inFAMOUS 2\"", "export PS3_TITLE=\"The Sly Collection\""),
    ("    export PS3_LANG=pt\n", "    export PS3_LANG=en\n"),
])
print("Sly menu port numbers applied")
