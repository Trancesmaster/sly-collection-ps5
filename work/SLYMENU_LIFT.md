# The Sly Collection menu (USRDIR/EBOOT.BIN): lift, Linux host run and PS5 build (2026-12-13)

Result: the collection's own menu program lifts, compiles and runs on the PC (Linux x86-64, WSL, llvmpipe) and shows the real
collection menu. Choosing a game ends in sys_game_process_exitspawn2 with the game's .self path; the port hooks it.
PS5 package PPSA95474: see the end ("PS5 build") and work/PS5_INSTALL_SLYMENU.md. Not run on a PS5 yet.

## Commands (root in WSL; from Git Bash prefix MSYS_NO_PATHCONV=1)
```
scripts/slymenu_map.sh            numbers into /root/slymenu/map
scripts/slymenu_build.sh          lift + compile -> /root/slymenu/infamous2-lle/build/Infamous2Recomp (FORCE=1, --only <step>)
scripts/slymenu_run.sh 60         silent headless run, log /root/SlyPS5/logs/slymenu_run.log
scripts/slymenu_run_dbg.sh 100 PAD_AUTOPRESS=1     plus thread dumps and frames /root/slymenu/run/frames/f.NNN.ppm (scripts/ppm2png.py)
scripts/slymenu_ps5_build.sh      PS5 build + package -> D:\SlyPS5\PPSA95474 (+ D:\SlyPS5\SlyMenu\EBOOT.elf)
```
Files: slymenu_map.sh, slymenu_patch_port.py (port numbers + HLE + exitspawn handler in stubs.cpp), slymenu_exitfix.py (generated import stub),
slymenu_build.sh, slymenu_run.sh, slymenu_run_dbg.sh, slymenu_patch_ps5.py, slymenu_ps5_build.sh. No shared-fork edit: the existing toolkit scripts
(sly1_patch_toolkit.py, sly2_vmx_nj.py, sly2_prxfix.py, sly_vkscale.py) report 0 edits. Work dir /root/slymenu; logs /root/SlyPS5/logs/slymenu_*.log.

## The program (EBOOT.elf, sha256 ebb5b40ca6482f53a38abf2bf20aaf80a71fee41628b429eaeaf067239530071, 7,182,768 B)
NOT the Sanzaru engine: the "MCGames" front end (MCGamesApp / Ape / Agl, KrazeAudio, Move minigames). 16,424 functions, 226 imports in 17 libraries
(sysPrxForUser, cellGcmSys, cellSpurs, libgem, cellSysutil, sys_fs, sys_net, cellCamera, sys_io, sceNpTrophy, cellAudio, cellMic, AvconfExt,
cellGame, cellSysmodule, cellNetCtl, sceNp). OPD entry 0x6acfc8.
| What | Value |
|---|---|
| `--code-end` | **0x5ac400** (stubs 0x5aa7c0..0x5ac3e0, +0x20) |
| SPU ELFs | 21 (file 0x641080 77,684 B ... 0x686100 8,680 B; entries 0xC8, one 0x2C40), found by extract_spu_images.py |
| Wws_Job policy module | none (no "Wws" string, no C0DEC0DE, no DA7ABA5E); relocatable job modules exist (relocmod_*, lifted by the jobs step) |
| HLE | 0xFAA275A4 cellVideoOutGetScreenSize, 0xE7FA820B cellSaveDataEnableOverlay (the menu imports both); unresolved at shutdown only: libgem 0x49609306 (4x) |
Lift timings: port 0 s, firmware 5 s, ppu 17 s, spu 5 s, jobs 5 s, compile about 12 min at -j6 (243 objects); Infamous2Recomp 83 MB.

## How the menu starts a game
Log line "Start launching /dev_bdvd/PS3_GAME/USRDIR/Sly<N>.self", then Agl::Flush, MCGamesApp shutdown, Ape::Shutdown, "Calling PS3 _Exitspawn()", then
the sysPrxForUser import sys_game_process_exitspawn2 (NID 0x67F9FEDB; import stub func_005AC1A0; callers func_0049E950 / func_0049EA00, which first
issue syscall 0x3DC). Arguments (logged on the PC for all three games, carousel RIGHT x0/1/2 then CROSS):
`exitspawn2(path='/dev_bdvd/PS3_GAME/USRDIR/Sly1.self' | Sly2.self | Sly3.self, argv=NULL, envp=NULL, data=NULL, size=0, priority=1001, flags=0x4000000000000010)`.
ps3_hle_register_ctx on that NID has no effect: ps3_hle_call prefers the lifted liblv2 export, which ends in lv2 syscall 26 (unimplemented: returns 0 and the
process spins after "_Exitspawn"). So slymenu_exitfix.py (tag `slymenu:exitspawn2`, idempotent, generated tree only, run by slymenu_build.sh before the compile
and by slymenu_ps5_build.sh) makes the stub call `slymenu_exitspawn2()` (stubs.cpp): it logs the arguments, writes the path to $SLYMENU_LAUNCH_FILE if set,
calls the weak `slymenu_launch_hook(path)` if the build defines one, then `_exit(0)`. Linux host: exits (that is the "exit" half of exitspawn).
PS5: slymenu_launch_hook (ps5_app.c via slymenu_patch_ps5.py): path -> title ID (Sly1 PPSA95470, Sly2 PPSA95472, Sly3 PPSA95473; env.txt SLYMENU_TITLE_1/2/3 override),
writes /app0/logs/next_game.txt, `sceUserServiceInitialize` + `sceUserServiceGetForegroundUser` + `sceSystemServiceLaunchApp(titleId, {NULL}, &ctx)` (as
tools/controllers/launch.c of the PS5 homebrew toolchain). If it fails: a notification ("open it from the home screen") and exit, so the user starts the game from
the home screen. SLYMENU_LAUNCH=0 only logs. UNVERIFIED on a console: whether an installed title may call sceSystemServiceLaunchApp.
Plan B if refused: infamous-ps5's launcher way, sceSystemServiceLoadExec("/app0/sly<N>.bin") with the three signed game ebootbins inside PPSA95474 (about 240 MB) and the
data root taken from launcher.ini/argv (needs a ps5_app.c change in the three game builds); not built.

## Linux host evidence
Runs (PAD_AUTOPRESS or PAD_SCRIPT; menu ready after about 30 s on llvmpipe): window "The Sly Collection" title card, then the carousel (Sly 1 / Sly 2 / Sly 3 pages with
arrows, van, snow) with menu sounds loaded. Files opened: Image.zip, System/shaders_mcgames.zip, Audio/KrazeAudio.fev + Kraze*.fsb, SlyAudio_Music.fsb (flashMP3.pic
from dev_flash). Missing (benign so far): System/SAVEICONMC.PNG, GUI/Cursor_*.tga. Frames: D:\SlyPS5\SlyMenuwork\f1.
Not verified: the other menu pages (trophies, saves, minigames, extras), audio (muted), Move/camera paths, credits movies, a real pad.

## PS5 build (PPSA95474), 2026-12-13
`scripts/slymenu_ps5_build.sh`: lift (up to date), exitfix, glue (`slymenu_patch_ps5.py` -> /root/slymenu/ps5: ps5_app.c with `slymenu_launch_hook`, game dir "slymenu",
defaults PS3RECOMP_VK_RPMERGE=0 and PS3RECOMP_VK_SCALE=1.5), build in /root/slymenu/ps5/build-slymenu (289 s, 0 failed objects, eboot.elf 104,104,004 B), package:
`ps5-native-tool self --sign --magic 0x1D3D154F` -> `D:\SlyPS5\PPSA95474\eboot.bin` 102,384,995 B, sha256
58ce1a7fdb405ef49fe0548d2d6ceffefd555ebabe85f3f969f51c2c3f0213a3, starts 4F 15 3D 1D, `integrity: valid`. param.json titleId PPSA95474,
contentId UP9000-PPSA95474_00-SLYMENURECOMPPS5, titleName "The Sly Collection". Decrypted program: `D:\SlyPS5\SlyMenu\EBOOT.elf` (sha256 equals EBOOT.elf above).
Backup of the signed eboot: `D:\SlyPS5\PPSA95474_backup\eboot.20261213_first.bin` (later builds add a timestamped copy before replacing). Copy steps: work/PS5_INSTALL_SLYMENU.md.
Idempotency lesson: slymenu_patch_port.py must find its HLE block by a marker (the exitspawn block sits between it and ps3_load_prx_modules); fixed, three runs apply 4 edits then 0.
NOT run on a console. Open on the console: does sceSystemServiceLaunchApp work from an installed title (else notification + home screen, or Plan B LoadExec).

## Run 2 (2026-12-13 evening): LoadExec (Plan B), after console run 1
Console run 1 (work/ps5logs/slymenu_run1.log): the menu works; sceSystemServiceLaunchApp("PPSA95470") -> 0x8094000F (the homebrew apps are not registered titles), process then exited.
Change: the menu now starts a game with sceSystemServiceLoadExec("/app0/sly<N>.bin") (infamous-ps5 launcher pattern: its if1.bin/if2.bin/fob.bin are signed with the same
`ps5-native-tool self --sign --magic 0x1D3D154F` as eboot.bin). The game keeps its data/logs/env.txt/cache in its own app folder: the menu finds it (/data/homebrew/<id>, then every
/mnt/*/homebrew/<id>, checking game/PS3_GAME/USRDIR/EBOOT.elf; probes are logged), writes it to /app0/logs/slymenu_root.txt; the game's ps5_app.c (new tagged edit
scripts/slymenu_gameroot.py, run by sly1/2/3_ps5_build.sh after their glue step) uses it as s_root (the existing "files are in a sub-folder" layout). Without the file nothing changes.
Failure (no sly<N>.bin, folder not found, LoadExec error): notification + exit (the menu has already shut down in exitspawn, so it cannot return to the menu).
Signed programs (D:\SlyPS5), all with the root edit:
 PPSA95470/eboot.bin = PPSA95474/sly1.bin 78,415,779 B e7f6e4bb434b6771fb36eb0b57d93f1000d25cb528f2a7ff95508444af116603
 PPSA95472/eboot.bin = PPSA95474/sly2.bin 80,523,955 B c8cd72edd3d9ed977974285ce3f77431bc146074ec4419bf1b0c12b84ad074b6
 PPSA95473/eboot.bin = PPSA95474/sly3.bin 86,079,395 B 02af8a1375add682eb81e98c974a908f41ea813c035b5f9fa5ae1bc910a71c2d
 PPSA95474/eboot.bin (menu)              102,386,979 B 585c3e1041959ac69e6214415d51ab1591ae5eeeb099738c2392911d1e02bfb8
Backups of the pre-menu game programs: D:\SlyPS5\premenu\PPSAxxxxx\eboot.bin.premenu; menu backups D:\SlyPS5\PPSA95474_backup\.
Build notes: Sly 1/3 were rebuilt through their normal scripts (the sizes grew only by 256-320 B). Sly 2's lifted tree carries the other builder's env-gated probes (sly2_fcount/fall/camdbg);
the lift's port step resets their stubs.cpp part, so Sly 2 must be rebuilt as: re-run sly2_fcount.py, sly2_fall.py, sly2_camdbg.py on /root/sly2/infamous2-lle, then `SKIP_LIFT=1 sly2_ps5_build.sh`
(a normal run fails at the link with "undefined symbol sly2_fa").
