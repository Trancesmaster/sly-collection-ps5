# The Sly Collection menu on the PS5: copying the app and its data (PPSA95474)

The collection menu (the disc's own USRDIR/EBOOT.BIN, lifted) as its own app. It draws the real Sly Collection menu; choosing Sly 1, 2 or 3 starts
the game's own app (PPSA95470 / PPSA95472 / PPSA95473, which must be installed as before, each with its own data). Build: `scripts/slymenu_ps5_build.sh`
makes `D:\SlyPS5\PPSA95474` and the decrypted program `D:\SlyPS5\SlyMenu\EBOOT.elf`. Neither holds game data.
Title IDs on your PS5: Sly 1 = PPSA95470, triangle test = PPSA95471, Sly 2 = PPSA95472, Sly 3 = PPSA95473, **menu = PPSA95474**, inFAMOUS launcher
PPSA95463, PPSA99901 is another project (never used). The build script refuses all of those except 95474.

## 1. The app
FTP the folder `D:\SlyPS5\PPSA95474` to the PS5 as **`/data/homebrew/PPSA95474`** (same way as the others).
**The only program file is the signed `eboot.bin`** (first bytes `4F 15 3D 1D`). Never push a raw build ELF.
Contents: `eboot.bin`, `sce_module/libc.prx`, `sce_sys/param.json` (titleId PPSA95474, contentId `UP9000-PPSA95474_00-SLYMENURECOMPPS5`),
`sce_sys/icon0.png` (the collection's icon), `README.txt`, empty `logs/` and `cache/`. Previous eboot.bin files are kept in `D:\SlyPS5\PPSA95474_backup\`.

## 2. The menu's data (your own copy; not included; the three games' data is NOT copied again)
Source: `I:\[PS3]\Sly Collection, The (USA) (En,Fr,Es)\PS3_GAME` (disc BCUS98246).
Destination: **`/data/homebrew/PPSA95474/game/PS3_GAME/`**. Keep the folder names exactly (case matters on the PS5).

| From `PS3_GAME\` | To `.../game/PS3_GAME/` | Size | Needed? |
|---|---|---|---|
| `PARAM.SFO`, `ICON0.PNG`, `PIC1.PNG`, `ICON1.PAM`, `PS3LOGO.DAT` | same names | 5 MB | yes |
| `LICDIR\`, `TROPDIR\` | `LICDIR/`, `TROPDIR/` | 6 MB | yes |
| `USRDIR\Image.zip` | `USRDIR/Image.zip` | 38 MB | yes (menu UI art, opened at start) |
| `USRDIR\System\` (whole folder: `shaders_mcgames.zip`, `Shaders.Zip`, `SlyCollection/`, `Sly1-3/` icons) | `USRDIR/System/` | 1.5 MB | yes |
| `USRDIR\Audio\` (Kraze*.fsb/.fev, SlyAudio*.fsb + .seq) | `USRDIR/Audio/` | 196 MB | yes (menu sounds and music were opened in the PC runs) |
| `USRDIR\Movie\` (`teaser.bik` 31 MB, `credits_*.bik` about 195 MB each, one per language) | `USRDIR/Movie/` | 31 MB (teaser) up to 820 MB | optional (credits / teaser only; not opened in the PC runs) |
| `USRDIR\Sly1\`, `Sly2\`, `Sly3\`, `*.self`, `EBOOT.BIN` | - | - | no |

Required total: about 247 MB (about 280 MB with the teaser movie, about 1 GB with all credits movies).

**The decrypted program:** copy `D:\SlyPS5\SlyMenu\EBOOT.elf` to `/data/homebrew/PPSA95474/game/PS3_GAME/USRDIR/EBOOT.elf`.
It must be exactly the file the build was lifted from: the collection's EBOOT.elf, 7,182,768 bytes,
sha256 `ebb5b40ca6482f53a38abf2bf20aaf80a71fee41628b429eaeaf067239530071` (the build prints it). A different file crashes the app.

Finished layout:
```
/data/homebrew/PPSA95474/
  eboot.bin  README.txt  sce_module/libc.prx  sce_sys/param.json  sce_sys/icon0.png
  game/PS3_GAME/PARAM.SFO ICON0.PNG PIC1.PNG ICON1.PAM PS3LOGO.DAT LICDIR/ TROPDIR/
  game/PS3_GAME/USRDIR/EBOOT.elf  Image.zip  System/  Audio/  (Movie/ optional)
  logs/  cache/                         (the app fills these)
  env.txt                               (optional: VAR=value per line)
```

## 3. How a game is started (since 2026-12-13, run 2)
Console run 1 showed that `sceSystemServiceLaunchApp("PPSA95470")` is refused (0x8094000F: the homebrew apps are not registered titles). So the menu now
works like the infamous-ps5 launcher (one app, several programs):
- `PPSA95474` carries the three games' signed programs as `sly1.bin`, `sly2.bin`, `sly3.bin` (copies of D:\SlyPS5\PPSA95470|72|73\eboot.bin made with
  the menu-aware glue, scripts/slymenu_gameroot.py) next to its own `eboot.bin`. Choosing a game calls `sceSystemServiceLoadExec("/app0/sly<N>.bin")`, which
  replaces the menu by the game inside the same title.
- The game's data, logs, env.txt and caches stay in **its own app folder** (`PPSA95470` / `95472` / `95473`; nothing is copied again). The menu finds that folder
  by looking for `<folder>/game/PS3_GAME/USRDIR/EBOOT.elf` in `/data/homebrew/<id>` and then `/mnt/*/homebrew/<id>` (the USB number may change), writes it to
  `/app0/logs/slymenu_root.txt`, and the game's ps5_app.c uses it as its root. Without that file (the game started standalone from its own icon) nothing changes.
- So the three game apps must still be installed with their data exactly as before; only their `eboot.bin` was rebuilt (see 4.).
- Logs: the menu: `PPSA95474/logs/slymenu.log` (lines `[slymenu] probe ...`, `game folder ...`, `sceSystemServiceLoadExec(...)`); the game: its own `PPSA9547x/logs/sly<N>.log`
  (it prints `this game's files are in <folder>` when it was started by the menu).
- If something fails the menu shows a PS5 notification ("... missing / app folder not found / could not start Sly N (0x...)") and exits to the home screen; start the game
  from its own icon as before. env.txt options (menu): `SLYMENU_ROOT_1/2/3=<folder>` (force a game folder), `SLYMENU_TITLE_1/2/3`, `SLYMENU_LAUNCH=0` (log only),
  `SLYMENU_LAUNCH=app` (the old LaunchApp way).

## 4. What to copy now (all four signed programs changed)
| Folder on D: | Copy to the PS5 | Size |
|---|---|---|
| `D:\SlyPS5\PPSA95474` (eboot.bin + sly1.bin + sly2.bin + sly3.bin + sce_module, sce_sys, README) | `/data/homebrew/PPSA95474` (the menu's data from step 2 stays) | about 350 MB in total |
| `D:\SlyPS5\PPSA95470\eboot.bin`, `PPSA95472\eboot.bin`, `PPSA95473\eboot.bin` | replace only the `eboot.bin` of each game app (optional: the standalone apps work as before with the old ones, but the menu's copies must match what you want to run) | 78 / 81 / 86 MB |
The previous (pre-menu) game programs are kept in `D:\SlyPS5\premenu\PPSAxxxxx\eboot.bin.premenu`. Hashes: see work/SLYMENU_LIFT.md.
Update later: copy only the new `eboot.bin` / `sly<N>.bin`.

## 5. The way back to the menu (run 3, 2026-12-13)
Research: the three games import no `sys_game_process_exitspawn*` and contain no "collection"/"quit to menu" strings; their only exit is `sys_process_exit`.
So the way back is built into each game's PS5 glue (scripts/slymenu_back.py, tag `slymenu:back`), armed ONLY when the menu started the game (marker `/app0/logs/slymenu_root.txt`):
- **Hotkey: hold SELECT (touchpad click) + OPTIONS + L1 + R1 + L2 + R2 together for 1.5 s.** The game deletes the marker and calls `sceSystemServiceLoadExec("/app0/eboot.bin")` (the menu).
- If the game ends its own process (`sys_process_exit`, e.g. a fatal error), it also goes back to the menu instead of quitting.
- The PS button keeps its normal PS5 home behaviour. Standalone game apps (no marker) are unchanged.
- Log lines: game log `[slymenu] started from the Sly Collection menu: hold ...` and `[slymenu] back to the collection menu (...)`; on failure `[slymenu] sceSystemServiceLoadExec(/app0/eboot.bin) failed: 0x...` and the game keeps running.
Copy: same as section 4 (PPSA95474 folder: eboot.bin + sly1/2/3.bin; and the three game apps' eboot.bin). Previous signed programs: `D:\SlyPS5\premenu2\PPSA9547x\eboot.bin.premenu2`.
sha256: PPSA95470 2497bef75043250d9d988eeb38614696095a8307e4b93ebccc00ae18d76d938a; PPSA95472 8399abc0de4ebb3d455f748439cc514484d1b385171d5ea9209cf53198aef066;
PPSA95473 093b92022f9ac0d37ca3e1f0e3c6cee3fac66a0a21d4a07948485665620cbff6; PPSA95474 dc04f29e73cce25a939e58f17110f7ec4a388ba311b300b5a5cd91b53fd57857
(sly1/2/3.bin in PPSA95474 are byte-identical to the three game ebootss).

## 6. Merging: one icon only (run 4, 2026-12-14)
Goal: the PS5 home screen shows only **The Sly Collection (PPSA95474)**; the three standalone apps can be removed. The games' data moves INTO the menu app as sub-folders:
```
PPSA95474/                      (the menu app; /app0 for the menu AND for the loaded games)
  eboot.bin sly1.bin sly2.bin sly3.bin sce_module/ sce_sys/ ...   (menu data as before: game/ Image.zip System/ ... logs/ cache/)
  PPSA95470/  game/PS3_GAME/USRDIR/EBOOT.elf ...   env.txt  logs/  cache/   (Sly 1: the old standalone folder's contents)
  PPSA95472/  (Sly 2)      PPSA95473/  (Sly 3)
```
What changed: only the **menu** (`PPSA95474/eboot.bin`). Its game-folder search is now `/app0/<id>` first, then the old `/data/homebrew/<id>` and `/mnt/*/homebrew/<id>`, so nothing breaks
before the data is moved (and the old standalone apps keep working while their folders still exist). **The three games need no rebuild**: their glue accepts any folder named in the marker that
contains `game/PS3_GAME` (the path `/app0/PPSA95470` fits its 64-byte root buffer), and everything else is built from that root: logs, env.txt, cache, cache/shaders, radv-shader-cache, game/dev_hdd0,
game/gamedata, mods. The only paths still tied to /app0 (the menu app's folder): the quick-menu ini (`/app0/launcher_sly<N>.ini`, `/app0/launcher.ini`), the marker `/app0/logs/slymenu_root.txt`, `/app0/sly<N>.bin`.
The menu's own data folders (game, logs, cache, Image.zip, System, Audio) do not collide with the sub-folder names `PPSA95470/72/73`.

### Steps (nothing here was run on the console)
1. Push the new menu program: replace `PPSA95474/eboot.bin` with `D:\SlyPS5\PPSA95474\eboot.bin` (sly1/2/3.bin are unchanged). Test one game first: it still starts from the old folders.
2. Move each standalone folder's contents into `PPSA95474/<id>/`. Only these go in (per game): `game/`, `logs/` (optional), `cache/` (optional, keeps the shader cache so the first run is not slow), `env.txt`, `radv-shader-cache/` and `mods/` if present.
   Not needed: `eboot.bin`, `sce_module/`, `sce_sys/` (icon, param.json), `README.txt`, `launcher*.ini` (the menu's /app0 copies are used) -- these belong to the standalone app.
   - Same drive (menu and the standalone app both under /data/homebrew, or both under the same /mnt/usbN/homebrew): a rename/move is instant and needs no extra space. FTP: `RNFR /data/homebrew/PPSA95470/game` then `RNTO /data/homebrew/PPSA95474/PPSA95470/game` (create `PPSA95474/PPSA95470` first with `MKD`). Rename support in this FTP server is NOT verified (see below); if the server answers 502/550, use the web file manager (port 8888) move, or copy.
   - Different drives (e.g. menu on /data, standalone on /mnt/usb2): no move possible; copy (STOR/RETR as for the first install; Sly 1 about 5 GB? check the folder size first; the game data is large) and delete the old folder afterwards.
3. Start each game from the menu; the menu log (`PPSA95474/logs/slymenu.log`) shows `probe /app0/PPSA95470/game/PS3_GAME/USRDIR/EBOOT.elf -> found` and `game folder for Sly N: /app0/PPSA9547x`; the game log is then `PPSA95474/PPSA9547x/logs/sly<N>.log`.
4. After all three work, delete the standalone apps (home screen: Options > Delete, or remove the folders `/data/homebrew/PPSA95470|72|73` / `/mnt/usb*/homebrew/PPSA95470|72|73` over FTP). If the standalone folders are deleted before the data is moved, the menu shows "its app folder ... was not found".
Home-screen icons: etaHEN lists the homebrew apps it finds in the homebrew folders; the removed apps' icons disappear after the folders are gone (a rescan or restart of etaHEN's homebrew list may be needed), PPSA95474 stays with its icon0.png. Sly 1/2/3 are then reachable only through the menu.
FTP facts known from this project: the PS5 FTP server (port 2121, anonymous) serves STOR (upload), RETR (download), LIST/CWD and shows the signed eboot as an ELF; rename (RNFR/RNTO), MKD, DELE, RMD were not used so far and are unverified here.
Backups before this merge: `D:\SlyPS5\premerge\PPSA9547x\eboot.bin.premerge` (+ the three sly<N>.bin in `premerge\PPSA95474`).
sha256: menu `PPSA95474/eboot.bin` 5257d7d125f3ff396794d25f0c365be726b0f2ba291537dfc11be7f356c0c936 (102,387,043 B); unchanged: PPSA95470 2497bef7..., 95472 8399abc0..., 95473 093b9202... (see section 5).

## 7. Sly 3 trace build for the intro border (run 5, 2026-12-14)
Only Sly 3 and the menu (which embeds sly3.bin) changed; nothing changes unless env.txt asks for it.
Push: replace `PPSA95474/eboot.bin` and `PPSA95474/sly3.bin` (D:\SlyPS5\PPSA95474\) -- and, only if you still run Sly 3 standalone, `PPSA95473/eboot.bin` (same file as sly3.bin).
Backups of the previous signed files: `D:\SlyPS5\pretrace\PPSA95473\eboot.bin.pretrace`, `pretrace\PPSA95474\eboot.bin.pretrace` and `sly3.bin.pretrace`.
sha256: sly3.bin = PPSA95473 eboot.bin e09eb4a941ac44802efb53610a5e5ff57fc3716009faa322ac206b9adf31a6d2; menu eboot.bin 7adf12a0bbb121a379c12300fcb96797b3935e93ba33c2ba9aca1102d7ee0497
(Sly 1 / Sly 2 programs are unchanged: 2497bef7..., 8399abc0...).
**env.txt** for Sly 3 (merged layout: `PPSA95474/PPSA95473/env.txt`, one VAR=value per line):
```
SLY3_TRACE=1            # turn the trace on (off when absent)
SLY3_TRACE_SECS=60      # optional: length of the window after the first frame, default 45 s (the rain intro starts about 25-35 s in on the PC)
SLY3_SCISSOR_FULL=1     # optional A/B test, separate from the trace: treat a guest scissor within 4 px of the full surface as the full surface
```
Run: start Sly 3 from the menu, watch the intro (the rain scene) for a minute, then exit/return to the menu and fetch `PPSA95474/PPSA95473/logs/sly3.log` (the previous run is sly3.prev.log).
**How to read it** (lines starting `[sly3trace]`):
- `present src=WxH swap=WxH fsr=1`: render size (1280x720 x render scale) and the swapchain the console presents to; the final blit/upscale always covers the whole swapchain (no border is added at present).
- `| d surf=WxH sc=(x,y,w,h) reg=hhhhwwww,vvvvhhhh vp=... xf=(tx,ty,sx,sy) xN`: each distinct draw state in that frame, N draws. `sc` is the scissor the engine uses, `reg` the game's raw scissor registers (width in the high half: 04FE0000 = 1278, 02CD0000 = 717), `vp` the raw viewport registers, `xf` the viewport translate/scale. Look for `sc` smaller than `surf`.
- `| clear mask=.. surf=.. rect=..`: clears (the engine always clears the whole target).
- `quad x|y p=.. dim=.. k=.. scr=.. before=.. after=..`: 2D-batch vertices within 40 px of a screen edge. p = coordinate in the HUD space, k = safe-area factor (0.95), before = where the game puts it, after = with sly3_barfix (x only). Values below 0 or above scr are off-screen (fine).
A line is printed only when the frame's content changed (else every 60th frame), at most 4000 lines + 3000 quad lines.
**PC result (same trace, 1280x720 and 1.5x runs):** no border at present; viewport always full; from t=25 s (the rain scene, frame ~1409) 6 draws per frame use scissor `sc=(0,0,1278,717)` (regs 04FE0000,02CD0000: the game's own state) while 229+ draws use the full 1280x720. On the PC that leaves 3 rows under the bottom bar showing scene colour (2.5 rows on average over the rain frames). With `SLY3_SCISSOR_FULL=1` the 1278x717 scissor is widened to the full surface and the strip is gone (0 rows). Expect something similar on the PS5; its trace shows the real numbers (at 1.5x the scissor is not scaled in the trace, which prints the guest values; compare `surf=` and `swap=`).
