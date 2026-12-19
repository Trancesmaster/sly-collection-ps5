"""Sly 3's PS5 glue, made from infamous-ps5's tools/ps5 files (the Sly version of what build_if2.sh copies into
~/if2/ps5). Every output file is regenerated from the unmodified infamous-ps5 original on each run, so this is
idempotent; each edit stops with an error if its anchor is not found exactly once.

  usage: sly3_patch_ps5.py <infamous-ps5 dir> <out dir (e.g. /root/sly3/ps5)>

Writes <out>/ps5_app.c, <out>/ps5_shims.c (copied unchanged) and <out>/ps5link.sh.

ps5link.sh
  - compiles ps5_app.c / ps5_shims.c from its own folder (<out>), not from ~/if2/ps5 (so an inFAMOUS build in
    the same toolchain folder never mixes with Sly's)
  - a build folder named *build-sly3* is game dir "sly3" (-DPS5_GAME_DIR="sly3"); PS5_EMBED_EBOOT=1 then reads
    ~/sly3/infamous2/vfs/PS3_GAME/USRDIR/EBOOT.elf (off by default, as in infamous-ps5)

ps5_app.c (single-game app: everything in /app0 = /data/homebrew/PPSA95473)
  - PS5_GAME_DIR "sly3" -> game "sly3": log logs/sly3.log, and NONE of the inFAMOUS-only defaults (G_IF1 /
    G_IF2FAM engine hacks, GPU light/SSAO addresses, audio tweaks, DLC unlock files) apply; only the generic
    runtime defaults (paths, Vulkan guest programs, shader cache, FSR/SMAA from launcher.ini defaults, ...)
  - PS3_TITLE default "Sly 3: Honor Among Thieves"
  - PS3_VK_STENCIL=1 (+ TEXMASK 0) by default for sly3: the stencil-volume shadows (see work/SLY1_LIFT.md 2026-12-12 ghost boxes)
  - the community-missions server switch is never turned on for sly3
  - the start banner names the Sly build
"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]) / "tools" / "ps5", Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)


def edit(name, s, old, new):
    n = s.count(old)
    if n != 1:
        sys.exit(f"{name}: anchor found {n} times, expected 1: {old[:70]!r}")
    return s.replace(old, new, 1)


# --- ps5link.sh
name = "ps5link.sh"
s = (src / name).read_text().replace("\r\n", "\n")
s = edit(name, s, "set -euo pipefail\n",
         "set -euo pipefail\n# Sly 3 (scripts/sly3_patch_ps5.py): ps5_app.c / ps5_shims.c come from this script's folder.\n"
         "glue=$(cd \"$(dirname \"${BASH_SOURCE[0]:-$0}\")\" && pwd)\n")
s = edit(name, s, "$HOME/if2/ps5/ps5_shims.c", "$glue/ps5_shims.c")
s = edit(name, s, "$HOME/if2/ps5/ps5_app.c", "$glue/ps5_app.c")
s = edit(name, s, "    *build-fob*) gdir=fob ;;\n", "    *build-sly3*) gdir=sly3 ;;\n    *build-fob*) gdir=fob ;;\n")
(out / name).write_text(s)
(out / name).chmod(0o755)

# --- ps5_shims.c (unchanged)
(out / "ps5_shims.c").write_text((src / "ps5_shims.c").read_text())

# --- ps5_app.c
name = "ps5_app.c"
s = (src / name).read_text()
s = edit(name, s, "/* inFamous 2 on the PS5:",
         "/* Sly 3 build (scripts/sly3_patch_ps5.py, from infamous-ps5's ps5_app.c): PS5_GAME_DIR \"sly3\" = game \"sly3\",\n"
         " * log logs/sly3.log, no inFAMOUS-only defaults. Same app folder layout as below, in /app0.\n */\n"
         "/* inFamous 2 on the PS5:")
s = edit(name, s, 'const char* game = !strcmp(PS5_GAME_DIR, "if1") ? "infamous"',
         'const char* game = !strcmp(PS5_GAME_DIR, "sly3") ? "sly3" : !strcmp(PS5_GAME_DIR, "if1") ? "infamous"')
s = edit(name, s, 'env_default("PS3_TITLE", "inFAMOUS 2");',
         'env_default("PS3_TITLE", !strcmp(game, "sly3") ? "Sly 3: Honor Among Thieves" : "inFAMOUS 2");\n'
         '    /* sly3:stencil -- Sly blob/volume shadows are stencil volumes (StencilShadow.fpo); without a stencil plane the cover quad\n'
         '     * darkened its whole box (ghost boxes). TEXMASK 0: its stencil is never read through a texture, so a stencil write\n'
         '     * must not re-make the depth copy. */\n'
         '    if (!strcmp(game, "sly3")) { env_default("PS3_VK_STENCIL", "1"); env_default("PS3_VK_STENCIL_TEXMASK", "0");\n'
         '        /* sly3:rpmerge -- with render-pass merging the pause-menu text never drew on the PS5 GPU (tested on console\n'
         '         * 2026-12-12: RPMERGE=0 alone fixes it at 47-60 fps). */\n'
         '        env_default("PS3RECOMP_VK_RPMERGE", "0");\n'
         '        /* sly3:vmxnj -- the PS3 runs VMX with VSCR[NJ]=1 (denormals flush to zero); the hub-door camera sqrt idiom\n'
         '         * (x*rsqrte(x) + NaN mask) overflows to -inf on a denormal otherwise and the camera goes NaN (black world). */\n'
         '        env_default("PS3RECOMP_VMX_NJ", "1");\n'
         '        /* vkscale -- higher internal render resolution (sly_vkscale.py): 1.5 = 1920x1080 targets, 1 = the old 1280x720,\n'
         '         * 2 = 2560x1440. PS3RECOMP_VK_SCALE=<1..3> in env.txt overrides it (no rebuild). */\n'
         '        env_default("PS3RECOMP_VK_SCALE", "1.5"); }')
s = edit(name, s, 'const int ugc_game = strcmp(PS5_GAME_DIR, "if1") != 0;',
         'const int ugc_game = strcmp(PS5_GAME_DIR, "if1") != 0 && strcmp(PS5_GAME_DIR, "sly3") != 0;')
s = edit(name, s, 'printf("=== %s: inFAMOUS PS5 port, built %s %s ===\\n"',
         'printf("=== %s: Sly Collection PS5 port (ps3recomp, infamous-ps5 glue), built %s %s ===\\n"')
(out / name).write_text(s)
print(f"sly3_patch_ps5: wrote {out}/ps5link.sh, ps5_app.c, ps5_shims.c")
