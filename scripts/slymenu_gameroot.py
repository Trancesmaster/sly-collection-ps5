#!/usr/bin/env python3
"""slymenu_gameroot.py <glue ps5_app.c>: let a Sly game's PS5 program run from the collection menu's app (tag slymenu:root).

The collection menu (PPSA95474) starts a game with sceSystemServiceLoadExec("/app0/sly<N>.bin"): the loaded program still sees the MENU's /app0,
but the game's data, logs, env.txt and caches stay in the game's own app folder (PPSA95470 / 95472 / 95473, on USB or /data). The menu writes that
folder to /app0/logs/slymenu_root.txt before the exec; this edit makes ps5_app_setup use it as s_root (like the inFAMOUS ReCharged sub-folder
layout, where s_root is not /app0). No file = standalone app = nothing changes. Idempotent; stops when the anchor is missing.
Run by sly1/2/3_ps5_build.sh right after their sly<N>_patch_ps5.py (it patches the generated glue copy only, never the shared fork).
"""
import sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text()
TAG = "slymenu:root"
if TAG in s:
    print("slymenu_gameroot: already there"); sys.exit(0)
ANCHOR = '    mkdir(rootp("/logs"), 0777);\n    /* The log is named after the game'
if s.count(ANCHOR) != 1:
    sys.exit("slymenu_gameroot: anchor found %d times" % s.count(ANCHOR))
NEW = r'''    /* ''' + TAG + r''' -- started from the Sly Collection menu: its app folder for this game is named in /app0/logs/slymenu_root.txt (see scripts/slymenu_gameroot.py) */
    {   FILE* rf = fopen(APP "/logs/slymenu_root.txt", "r");
        if (rf) {
            char r[64] = "";
            if (fgets(r, sizeof r, rf)) {
                size_t n = strlen(r);
                while (n && (r[n - 1] == '\n' || r[n - 1] == '\r' || r[n - 1] == ' ')) r[--n] = 0;
                struct stat st2; char g[160];
                snprintf(g, sizeof g, "%s/game/PS3_GAME", r);
                if (r[0] == '/' && n > 1 && stat(g, &st2) == 0) snprintf(s_root, sizeof s_root, "%s", r);
            }
            fclose(rf);
        }
    }
'''
p.write_text(s.replace(ANCHOR, NEW + ANCHOR, 1))
print("slymenu_gameroot: applied")
