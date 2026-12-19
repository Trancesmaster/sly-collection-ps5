#!/usr/bin/env python3
"""slymenu_back.py <glue ps5_app.c>: a way back from a Sly game to the Sly Collection menu (tag slymenu:back).

Only when the game was started by the collection menu (PPSA95474 wrote /app0/logs/slymenu_root.txt before its sceSystemServiceLoadExec),
two things are armed in ps5_app_setup:
  1. a hotkey thread: SELECT (touchpad click) + OPTIONS (START) + L1 + R1 + L2 + R2 held together for 1.5 s, read from the pad state the
     runtime already publishes (g_pad_overlay_nav, CELL_PAD bits, port 0);
  2. an atexit handler: when the game itself ends its process (sys_process_exit, g_sys_process_exit_called), it goes back to the menu
     instead of quitting.  (The three Sly games import no sys_game_process_exitspawn*; this is their only exit.)
Both delete the marker and call sceSystemServiceLoadExec("/app0/eboot.bin", {NULL}) -- /app0 is the menu app, as for the menu's own start of the
game. If LoadExec fails the marker is written back and the game keeps running. Standalone apps (no marker) are untouched. The PS button is not
used. Idempotent (both edits or none); patches the generated glue copy only, never the shared fork.
"""
import sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text()
TAG = "slymenu:back"
if TAG in s:
    print("slymenu_back: already there"); sys.exit(0)
A1 = '#define APP "/app0"\n'
A2 = '    mkdir(rootp("/logs"), 0777);\n    /* The log is named after the game'
if s.count(A1) != 1 or s.count(A2) != 1:
    sys.exit("slymenu_back: anchors found %d / %d times" % (s.count(A1), s.count(A2)))
H = r'''/* ''' + TAG + r''' -- the way back to the Sly Collection menu (scripts/slymenu_back.py): only armed when the menu started this game */
extern volatile uint32_t g_pad_overlay_nav;                              /* libs/input/cellPad.c: port 0 buttons (CELL_PAD bits) | sticks */
extern int g_sys_process_exit_called __attribute__((weak));              /* libs/system/sysPrxForUser.c */
int sceSystemServiceLoadExec(const char* path, char* const argv[]);
#define SLYMENU_MARK APP "/logs/slymenu_root.txt"
static void slymenu_back_exec(const char* why)
{
    static volatile int busy;
    if (__sync_lock_test_and_set(&busy, 1)) return;
    char keep[96] = "";
    FILE* f = fopen(SLYMENU_MARK, "r");
    if (f) { if (!fgets(keep, sizeof keep, f)) keep[0] = 0; fclose(f); }
    printf("[slymenu] back to the collection menu (%s)\n", why); fflush(stdout); fflush(stderr);
    unlink(SLYMENU_MARK);
    char* const args[] = { NULL };
    const int rc = sceSystemServiceLoadExec(APP "/eboot.bin", args);     /* does not return on success */
    printf("[slymenu] sceSystemServiceLoadExec(/app0/eboot.bin) failed: 0x%08X -- staying in the game\n", (unsigned)rc); fflush(stdout);
    if (keep[0]) { f = fopen(SLYMENU_MARK, "w"); if (f) { fputs(keep, f); fclose(f); } }
    __sync_lock_release(&busy);
}
static void slymenu_back_atexit(void)
{
    if (&g_sys_process_exit_called && g_sys_process_exit_called) slymenu_back_exec("the game ended its process");
}
static void* slymenu_back_thread(void* arg)
{
    (void)arg;
    const uint32_t mask = 0x0001u | 0x0008u | 0x0100u | 0x0200u | 0x0400u | 0x0800u;   /* SELECT START L2 R2 L1 R1 */
    int held = 0;
    usleep(5000000);   /* the log is open by now */
    printf("[slymenu] started from the Sly Collection menu: hold SELECT+START+L1+R1+L2+R2 for 1.5 s to go back\n"); fflush(stdout);
    for (;;) {
        usleep(50000);
        if ((g_pad_overlay_nav & mask) == mask) {
            held += 50;
            if (held >= 1500) { held = 0; slymenu_back_exec("hotkey SELECT+START+L1+R1+L2+R2"); usleep(1500000); }
        } else held = 0;
    }
    return NULL;
}
static void slymenu_back_init(void)
{
    struct stat st;
    if (stat(SLYMENU_MARK, &st) != 0) return;                            /* standalone app: nothing armed */
    atexit(slymenu_back_atexit);
    pthread_attr_t at; pthread_attr_init(&at); pthread_attr_setstacksize(&at, 128 * 1024);
    pthread_t t;
    const int rc = pthread_create(&t, &at, slymenu_back_thread, NULL);
    pthread_attr_destroy(&at);
    (void)rc;
}
'''
s = s.replace(A1, A1 + H, 1)
s = s.replace(A2, '    slymenu_back_init();   /* ' + TAG + ' */\n' + A2, 1)
p.write_text(s)
print("slymenu_back: applied")
