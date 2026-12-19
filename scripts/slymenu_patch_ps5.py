"""The Sly Collection menu's PS5 glue, made from infamous-ps5's tools/ps5 files (the Sly version of what build_if2.sh copies into
~/if2/ps5). Every output file is regenerated from the unmodified infamous-ps5 original on each run, so this is
idempotent; each edit stops with an error if its anchor is not found exactly once.

  usage: slymenu_patch_ps5.py <infamous-ps5 dir> <out dir (e.g. /root/slymenu/ps5)>

Writes <out>/ps5_app.c, <out>/ps5_shims.c (copied unchanged) and <out>/ps5link.sh.

ps5link.sh
  - compiles ps5_app.c / ps5_shims.c from its own folder (<out>), not from ~/if2/ps5 (so an inFAMOUS build in
    the same toolchain folder never mixes with Sly's)
  - a build folder named *build-slymenu* is game dir "slymenu" (-DPS5_GAME_DIR="slymenu"); PS5_EMBED_EBOOT=1 then reads
    ~/slymenu/infamous2/vfs/PS3_GAME/USRDIR/EBOOT.elf (off by default, as in infamous-ps5)

ps5_app.c (single-game app: everything in /app0 = /data/homebrew/PPSA95473)
  - PS5_GAME_DIR "slymenu" -> game "slymenu": log logs/slymenu.log, and NONE of the inFAMOUS-only defaults (G_IF1 /
    G_IF2FAM engine hacks, GPU light/SSAO addresses, audio tweaks, DLC unlock files) apply; only the generic
    runtime defaults (paths, Vulkan guest programs, shader cache, FSR/SMAA from launcher.ini defaults, ...)
  - PS3_TITLE default "The Sly Collection"
  - PS3RECOMP_VK_RPMERGE=0 and PS3RECOMP_VK_SCALE=1.5 by default for slymenu (no stencil/NJ: the menu does not need them)
  - the community-missions server switch is never turned on for slymenu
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
         "set -euo pipefail\n# The Sly Collection menu (scripts/slymenu_patch_ps5.py): ps5_app.c / ps5_shims.c come from this script's folder.\n"
         "glue=$(cd \"$(dirname \"${BASH_SOURCE[0]:-$0}\")\" && pwd)\n")
s = edit(name, s, "$HOME/if2/ps5/ps5_shims.c", "$glue/ps5_shims.c")
s = edit(name, s, "$HOME/if2/ps5/ps5_app.c", "$glue/ps5_app.c")
s = edit(name, s, "    *build-fob*) gdir=fob ;;\n", "    *build-slymenu*) gdir=slymenu ;;\n    *build-fob*) gdir=fob ;;\n")
(out / name).write_text(s)
(out / name).chmod(0o755)

# --- ps5_shims.c (unchanged)
(out / "ps5_shims.c").write_text((src / "ps5_shims.c").read_text())

# --- ps5_app.c
name = "ps5_app.c"
s = (src / name).read_text()
s = edit(name, s, "/* inFamous 2 on the PS5:",
         "/* The Sly Collection menu build (scripts/slymenu_patch_ps5.py, from infamous-ps5's ps5_app.c): PS5_GAME_DIR \"slymenu\" = game \"slymenu\",\n"
         " * log logs/slymenu.log, no inFAMOUS-only defaults. Same app folder layout as below, in /app0.\n */\n"
         "/* inFamous 2 on the PS5:")
s = edit(name, s, 'const char* game = !strcmp(PS5_GAME_DIR, "if1") ? "infamous"',
         'const char* game = !strcmp(PS5_GAME_DIR, "slymenu") ? "slymenu" : !strcmp(PS5_GAME_DIR, "if1") ? "infamous"')
s = edit(name, s, 'env_default("PS3_TITLE", "inFAMOUS 2");',
         'env_default("PS3_TITLE", !strcmp(game, "slymenu") ? "The Sly Collection" : "inFAMOUS 2");\n'
         '    if (!strcmp(game, "slymenu")) {\n'
         '        /* slymenu:rpmerge -- as the Sly games: render-pass merging dropped the pause-menu text on the PS5 GPU. */\n'
         '        env_default("PS3RECOMP_VK_RPMERGE", "0");\n'
         '        /* vkscale -- 1.5 = 1920x1080 targets (sly_vkscale.py); PS3RECOMP_VK_SCALE in env.txt overrides it. */\n'
         '        env_default("PS3RECOMP_VK_SCALE", "1.5"); }')
s = edit(name, s, 'const int ugc_game = strcmp(PS5_GAME_DIR, "if1") != 0;',
         'const int ugc_game = strcmp(PS5_GAME_DIR, "if1") != 0 && strcmp(PS5_GAME_DIR, "slymenu") != 0;')
# --- slymenu:launch -- what "Start launching Sly<N>.self" (sys_game_process_exitspawn2) does on the PS5
HOOK_C = r"""#define APP "/app0"
/* slymenu:launch -- the collection menu's exitspawn2 (stubs.cpp slymenu_exitspawn2, scripts/slymenu_exitfix.py) calls this with the .self path the menu
 * chose ("/dev_bdvd/PS3_GAME/USRDIR/Sly<N>.self"). sceSystemServiceLaunchApp by title ID is refused on the console (0x8094000F: these apps are not
 * registered titles), so the game is started the infamous-ps5 launcher's way: sceSystemServiceLoadExec("/app0/sly<N>.bin") replaces this program by the
 * game's signed program (packed in this app by slymenu_ps5_build.sh), still inside this title. The game's data, logs and env.txt stay in its own app folder
 * (PPSA95470 / 95472 / 95473): this finds it (/data/homebrew, /mnt/usb*, /mnt/ext*) and writes it to /app0/logs/slymenu_root.txt, which the game's
 * ps5_app.c reads (scripts/slymenu_gameroot.py). Failure: a notification and a normal exit (the menu has already shut down).
 * env.txt: SLYMENU_ROOT_1/2/3=<folder> forces a game folder; SLYMENU_LAUNCH=0 only logs; SLYMENU_LAUNCH=app tries sceSystemServiceLaunchApp instead. */
#include <dirent.h>
typedef struct { int type, req_id, priority, msg_id, target_id, user_id, unk1, unk2, app_id, error_num, unk3;
                 char use_icon_image_uri; char message[1024]; char icon_image_uri[1024]; char unk[1024]; } slymenu_notify_t;
typedef struct { uint32_t size, user_id, options; uint64_t crash_report; uint32_t flags; } slymenu_launch_ctx_t;
int sceUserServiceInitialize(void* params);
int sceUserServiceGetForegroundUser(uint32_t* user_id);
int sceSystemServiceLaunchApp(const char* title_id, char** args, slymenu_launch_ctx_t* ctx);
int sceSystemServiceLoadExec(const char* path, char* const argv[]);
int sceKernelSendNotificationRequest(int dev, void* req, size_t size, int blocking);
static void slymenu_notify(const char* fmt, ...)
{
    slymenu_notify_t* q = (slymenu_notify_t*)calloc(1, sizeof *q);
    if (!q) return;
    va_list ap; va_start(ap, fmt); vsnprintf(q->message, sizeof q->message, fmt, ap); va_end(ap);
    q->type = 0; q->target_id = -1;
    int rc = sceKernelSendNotificationRequest(0, q, sizeof *q, 0);
    printf("[slymenu] notification '%s' -> 0x%08X\n", q->message, (unsigned)rc); fflush(stdout);
    free(q);
    usleep(2500000);
}
static int slymenu_has_game(const char* d)
{
    char p[220]; struct stat st;
    snprintf(p, sizeof p, "%s/game/PS3_GAME/USRDIR/EBOOT.elf", d);
    const int ok = stat(p, &st) == 0;
    printf("[slymenu]   probe %s -> %s (errno %d)\n", p, ok ? "found" : "no", ok ? 0 : errno);
    return ok;
}
/* the game's folder: SLYMENU_ROOT_<n>, /app0/<id> (merged), the old standalone app /data/homebrew/<id>, then every /mnt/<name>/homebrew */
static int slymenu_find_root(int g, const char* tid, char* out, size_t n)
{
    char key[24]; snprintf(key, sizeof key, "SLYMENU_ROOT_%d", g);
    if (getenv(key) && *getenv(key)) { snprintf(out, n, "%s", getenv(key)); return slymenu_has_game(out); }
    snprintf(out, n, APP "/%s", tid);          /* merged layout: the game's files are a sub-folder of this app (/app0/PPSA95470 ...) */
    if (slymenu_has_game(out)) return 1;
    snprintf(out, n, "/data/homebrew/%s", tid);
    if (slymenu_has_game(out)) return 1;
    DIR* d = opendir("/mnt");
    if (!d) { printf("[slymenu]   opendir(/mnt) failed (errno %d)\n", errno); return 0; }
    struct dirent* e;
    while ((e = readdir(d)) != NULL) {
        if (e->d_name[0] == '.') continue;
        snprintf(out, n, "/mnt/%s/homebrew/%s", e->d_name, tid);
        if (slymenu_has_game(out)) { closedir(d); return 1; }
    }
    closedir(d);
    return 0;
}
int slymenu_launch_hook(const char* path)
{
    const char* n = path ? strstr(path, "Sly") : NULL;
    int g = (n && n[3] >= '1' && n[3] <= '3') ? n[3] - '0' : 0;
    static const char* const def[4] = { "", "PPSA95470", "PPSA95472", "PPSA95473" };
    char key[24]; snprintf(key, sizeof key, "SLYMENU_TITLE_%d", g);
    const char* tid = g ? (getenv(key) && *getenv(key) ? getenv(key) : def[g]) : NULL;
    printf("[slymenu] launch '%s' -> game %d title %s\n", path ? path : "(null)", g, tid ? tid : "(none)"); fflush(stdout);
    if (!tid) return -1;
    const char* mode = getenv("SLYMENU_LAUNCH");
    if (mode && !strcmp(mode, "0")) return 0;
    if (mode && !strcmp(mode, "app")) {   /* the old way (refused with 0x8094000F on the console) */
        slymenu_launch_ctx_t ctx; memset(&ctx, 0, sizeof ctx); char* args[] = { NULL };
        int rc = sceUserServiceInitialize(0);
        rc = sceUserServiceGetForegroundUser(&ctx.user_id);
        if (rc == 0) rc = sceSystemServiceLaunchApp(tid, args, &ctx);
        printf("[slymenu] sceSystemServiceLaunchApp(%s) -> 0x%08X\n", tid, (unsigned)rc); fflush(stdout);
        return rc;
    }
    char bin[64]; snprintf(bin, sizeof bin, APP "/sly%d.bin", g);
    struct stat st;
    if (stat(bin, &st) != 0) {
        printf("[slymenu] %s is missing (errno %d)\n", bin, errno);
        slymenu_notify("Sly %d: %s is missing in the Sly Collection app. Copy the new app folder.", g, bin);
        return -1;
    }
    char root[160];
    if (!slymenu_find_root(g, tid, root, sizeof root)) {
        slymenu_notify("Sly %d: its app folder %s with game data was not found (checked /app0, /data/homebrew and /mnt/*/homebrew).", g, tid);
        return -1;
    }
    printf("[slymenu] game folder for Sly %d: %s\n", g, root);
    { FILE* f = fopen(APP "/logs/slymenu_root.txt", "w");
      if (!f) { printf("[slymenu] cannot write " APP "/logs/slymenu_root.txt (errno %d)\n", errno); slymenu_notify("Sly %d: cannot write the start file (errno %d).", g, errno); return -1; }
      fprintf(f, "%s\n", root); fclose(f); }
    printf("[slymenu] sceSystemServiceLoadExec(%s) (%lld bytes)\n", bin, (long long)st.st_size); fflush(stdout);
    fflush(stderr);
    char* args[] = { NULL };
    const int rc = sceSystemServiceLoadExec(bin, args);   /* does not return on success */
    printf("[slymenu] sceSystemServiceLoadExec(%s) failed: 0x%08X\n", bin, (unsigned)rc); fflush(stdout);
    unlink(APP "/logs/slymenu_root.txt");
    slymenu_notify("Could not start Sly %d (0x%08X). Open it from the home screen (%s).", g, (unsigned)rc, tid);
    return rc;
}
"""
s = edit(name, s, '#define APP "/app0"\n', HOOK_C)
s = edit(name, s, 'printf("=== %s: inFAMOUS PS5 port, built %s %s ===\\n"',
         'printf("=== %s: Sly Collection PS5 port (ps3recomp, infamous-ps5 glue), built %s %s ===\\n"')
(out / name).write_text(s)
print(f"slymenu_patch_ps5: wrote {out}/ps5link.sh, ps5_app.c, ps5_shims.c")
