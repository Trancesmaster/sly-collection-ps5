# Sly 3: Honor Among Thieves: lift and Linux host run (2026-12-13)

Result: Sly3.elf lifts, compiles (222/222 objects, 0 errors, 0 FAILED) and runs on the PC (Linux x86-64, WSL, llvmpipe) to the title
screen and beyond. Same recipe as Sly 2 with Sly 3's numbers; NO shared-fork edit was made or needed (all toolkit scripts report 0 edits).
PS5 build (PPSA95473) NOT done on purpose (later task).

## Commands (run as root in WSL, `wsl -d Ubuntu-24.04 -u root --exec bash <script>`; from Git Bash prefix MSYS_NO_PATHCONV=1)
```
scripts/sly3_map.sh                 derive the numbers into /root/sly3/map
scripts/sly3_build.sh               lift + compile -> /root/sly3/infamous2-lle/build/Infamous2Recomp   (FORCE=1, --only <step> as Sly 2)
scripts/sly3_run.sh 60              headless silent run (PS3_AUDIO_MUTE=1), log /root/SlyPS5/logs/sly3_run.log
scripts/sly3_run_dbg.sh 150 PAD_AUTOPRESS=1   same plus thread dumps and frame dumps /root/sly3/run/frames/f.NNN.ppm (every 5th flip-dump);
                                              scripts/ppm2png.py converts them
```
New files (generated from the Sly 2 scripts by substitution): sly3_map.sh, sly3_patch_port.py, sly3_build.sh, sly3_run.sh, sly3_run_dbg.sh.
Reused unchanged: decrypt_sly.sh (Sly3.elf was already in /root/SlyPS5/games/sly/elf/), sly_ro_mount.sh, sly1_patch_toolkit.py,
sly2_vmx_nj.py, sly2_prxfix.py (called by sly3_build.sh; the fork already has them, second run = 0 edits; verified on a copy of the
fork first, so the shared fork was never written), ppm2png.py. Work dir: /root/sly3 (src = `git clone /root/sly1/src`, commit e187792).
Logs: /root/SlyPS5/logs/sly3_*.log. Frames kept as PNG: D:\SlyPS5\Sly3work\f1 (150 s), f2 (330 s).

## Sly 3 numbers (Sly3.elf, sha256 0db7ef9c30da21a3700cee2c9ae9dff1567c6a44a99e5e0c4189f7ce8b666850, 4,744,792 B)
| What | Sly 3 | Sly 2 |
|---|---|---|
| `--code-end` | **0x362da8** (142 import stubs 0x361be8..0x362d88, +0x20) | 0x2dc588 |
| Functions | 11,885 found by the loader | 10,104 |
| SPU ELFs (4, entry 0x4080, same sizes as Sly 1/2) | file 0x37FB80 (76,588), 0x392700 (142,800), 0x3B5500 (78,616), 0x3C8880 (32,256); guest = file + 0x10000 | 0x2F6080... |
| Wws_Job policy module | **file 0x3D0680 (guest 0x3E0680), 12,032 B, LS 0xA00, handler 0xA2C, image 5**; byte-identical to Sly 1's (full 12,032 B compared; it sits right after the last SPU ELF: 0x3C8880+0x7E00) | file 0x346B80 |
| C0DEC0DE / DA7ABA5E | 4 / 0 (data modules step WARNs and is skipped, as Sly 1/2) | same |
| HLE NIDs | the same two as Sly 1/2 (0xFAA275A4 cellVideoOutGetScreenSize, 0xE7FA820B cellSaveDataEnableOverlay); 0 unresolved NIDs in the runs | same |
| TITLE_ID / APP_VER | BCUS98246 / 01.00 | same |

The policy module was located by searching Sly3.elf for Sly 1's blob (not by waiting for a hang). Run log confirms it:
`[spu-ovl] ... GET ea=0x003E0680 -> LS 0x00A00 size=12032` and `[spu-int] TAKEN ... vector->0x00A2C`. sly3_build.sh checks the policy module
got image id 5 in spu_workloads.c (it did). Lift timings: port 2 s, firmware 9 s, ppu 27 s, spu 31 s, jobs 34 s, compile ~560 s (-j6, shared with another
builder), binary Infamous2Recomp 66.3 MB.
Game data: USRDIR/Sly3/SLY3.WAL (+ Image.zip, System/Shaders.Zip, System/Sly3/icon0.png) via the read-only mount; Sly3.self is the program.
VMX NJ: sly3_run.sh defaults PS3RECOMP_VMX_NJ=1 (closer to PS3 hardware; env override to 0).

## Run results (PC, llvmpipe, headless, silent, PS3RECOMP_VMX_NJ=1, PS3_VK_STENCIL=1, GUEST_PROGRAMS=1)
- 90 s: 56,652 log lines; 150 s (autopress): 81,366 lines; 330 s: 189,402; 560 s (scripted pad): 299,941 lines. No crash, no hang, 0 unresolved NIDs,
  no segv/abort/unimplemented. Files opened: Image.zip, System/Shaders.Zip, Sly3/SLY3.WAL, System/Sly3/icon0.png, System/SlyCollection/icon0.png;
  ANAGLYPH.YES not found (expected, optional 3D file).
- Frames (PNG 640x360; D:\SlyPS5\Sly3work, f1 = 150 s, f2 = 330 s, f3 = 560 s): f1/f.003 "A Sucker Punch Production" logo, f1/f.010 "Kaine Island, the South Pacific
  1:15 AM" card, f1/f.016-.028 title screen (Sly 3 logo, Sly with cane, rain, torches, "Press START / Press SELECT for Menu"), f2/f.028-.063 first binocucom briefing
  (Bentley/Murray HUD, dialogue text, rain), f3/f.062 gameplay: Sly on the Kaine Island fortress roof, HUD Sly icon, rain/fog, correct geometry and shadows.
- The PAD_AUTOPRESS alone did not leave the title within 150 s; a PAD_SCRIPT (START at 105/125/145 s, then CROSS every 5 s) did
  (PAD_SCRIPT="105:0x0008:1,...,165:0x4000:1,170:0x4000:1,..."; the frame dump stops at 64 frames).
- Not verified: Bink movies, audio (muted), save data, the SELECT menu, play beyond the first rooftop (no movement input tested), PS5. The scene has a green
  fog tint (looks like the level's weather, not compared with a real PS3 frame). PS3RECOMP_VMX_NJ=0 was NOT compared (NJ=1 kept, as for Sly 2).
- Sly 2's PRX out-of-image fix is in the shared fork and applied (sly2_prxfix.py 0 edits); no stub-overwrite symptom (no cutscene freeze) was seen in the first
  briefing, but later cutscenes were not exercised.

## Intro border artifact investigation (PC, 2026-12-14) -- not fixed
PC runs (sly3_run_dbg.sh, PS3RECOMP_VK_DUMP_EVERY=0.0005..0.05, DUMP_FULL=1, VK_SCALE 1 and 1.5; frames kept only in the WSL run folder / session scratchpad).
Seen on the PC, every run: (1) first 2 frames of the SCEA "Presents" screen: text zoomed and rotated, clipped to x 160..1119 (a 960 px wide 4:3-style window);
(2) the Sucker Punch book logo plays in a 960x541 box (x 160..1119, y 83..624), i.e. the 640x480 HUD space = 4:3 centred in 16:9 (authentic or not: unverified);
(3) rain scene (the user's PS5 photo): picture x 0..1277 y 109..610; the last 2 columns are black and in alternate frames 3 rows (717..719) show scene colour under the bottom bar
(1 px at 1.5x scale). These are 2-3 px, not the ~1% strips of the photo. Tried: y-axis twin of sly3_barfix (skip k when |y'| >= 240) -- no change, removed.
The photo's slanted edges match the camera tilt (the monitor bezel slants the same). Cause of the 2-3 px strips: not found.
