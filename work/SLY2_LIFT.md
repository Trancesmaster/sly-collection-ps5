# Sly 2: Band of Thieves: lift, Linux host run and PS5 build (2026-12-12)

Result: Sly2.elf lifts, compiles and runs on the PC (Linux x86-64, WSL) to the title screen and into gameplay with correct
rendering, and the PS5 build (`D:\SlyPS5\PPSA95472\eboot.bin`) is signed and passes the integrity check.
Everything is the Sly 1 recipe with Sly 2's numbers; no new runtime (toolkit) edits were needed for Sly 2.
**Not run on a PS5 yet** (the user deploys).

## Commands (run as root in WSL, `wsl -d Ubuntu-24.04 -u root --exec bash <script>`)
```
scripts/sly2_map.sh                 derive the numbers into /root/sly2/map (Sly 2 copy of sly1_map.sh)
scripts/sly2_build.sh               lift + compile -> /root/sly2/infamous2-lle/build/Infamous2Recomp   (FORCE=1, --only <step> as Sly 1)
scripts/sly2_run.sh 60              headless run, log /root/SlyPS5/logs/sly2_run.log
scripts/sly2_run_dbg.sh 90 PAD_AUTOPRESS=1   same plus thread dumps, flip counters, frame dumps /root/sly2/run/frames/f.NNN.ppm
scripts/sly2_ps5_build.sh           PS5 build + package -> D:\SlyPS5\PPSA95472 and D:\SlyPS5\Sly2\EBOOT.elf
```
New files (all generated from the Sly 1 scripts by substitution, then edited): `sly2_patch_port.py`, `sly2_build.sh`, `sly2_run.sh`,
`sly2_run_dbg.sh`, `sly2_map.sh`, `sly2_patch_ps5.py`, `sly2_ps5_build.sh`. Reused unchanged: `decrypt_sly.sh` (it already decrypts
Sly2.self; Sly2.elf was already in /root/SlyPS5/games/sly/elf/), `sly_ro_mount.sh`, `sly1_patch_toolkit.py` (called by sly2_build.sh; shared
fork, a second run reports 0 edits), `sly1_make_icon.py`, `nid_lookup.py`, `ppm2png.py`. Work dirs: /root/sly2 (all of it: src clone, lifted
tree, build, run, ps5 glue); the Sly 1 dirs were not touched. Logs: /root/SlyPS5/logs/sly2_*.log.
The src checkout is a `git clone /root/sly1/src` (committed state of infamous2-recomp e187792), so no network is needed.

## Sly 2 numbers (Sly2.elf, sha256 a87b9af5e47c3720071c1a5aa906fcb4e8d78b591d76095da2fc159cabe665bf, 4,042,344 B)
| What | Sly 2 | Sly 1 |
|---|---|---|
| `--code-end` | **0x2dc588** (142 import stubs 0x2db3c8..0x2dc568, +0x20) | 0x299a30 |
| PPU entry | OPD 0x0036D7D0, 2 PT_LOAD, TLS 0x38A074 | OPD 0x322EF0 |
| Functions | 10,104 found by the loader | 7,959 |
| SPU ELFs | 4, entry 0x4080, same sizes as Sly 1: file 0x2F6080 (76,588), 0x308C00 (142,800), 0x32BA00 (78,616), 0x33ED80 (32,256) | 0x2B7200 ... |
| Wws_Job policy module | **file 0x346B80 (guest 0x356B80), 12,032 B, LS 0xA00, handler 0xA2C, image 5**; byte-identical to Sly 1's (full 12,032 B compared) | file 0x307D00 |
| C0DEC0DE / DA7ABA5E | 4 / 0 (same as Sly 1; data modules step WARNs and is skipped) | same |
| TITLE_ID / APP_VER | BCUS98246 / 01.00 (same disc) | same |

Guest = file + 0x10000 as in Sly 1. The policy module was located by searching Sly2.elf for Sly 1's blob (it sits right after the
last SPU ELF, as in Sly 1) instead of waiting for the hang: the run log confirms it ("GET ea=0x00356B80 -> LS 0x00A00 size=12032", 3x) and
the stall-and-notify interrupts are taken (`[spu-int] TAKEN ... vector->0x00A2C`).
Edits (sly2_patch_port.py, same tags as Sly 1): rebuild.py numbers, policy-module carve (`wwsjob_pm_at_00356B80`, lifted with
`--extra-funcs wwsjob_pm_at_00356B80=0xA2C`, `--title sly2`), optional jobs sub-steps; stubs.cpp WWSJOB_PM_* (EA 0x00356B80, size 12032, image 5),
the two HLE NIDs from Sly 1 (0xFAA275A4 cellVideoOutGetScreenSize, 0xE7FA820B cellSaveDataEnableOverlay), empty gpu_light/gpu_ssao, run.sh
title. sly2_build.sh checks that spu_workloads.c gave the module image id 5 (it did).

## Stage 1 results (PC, llvmpipe)
- First lift and compile: every step passed first try (port 1 s, firmware 2 s, ppu 9 s, spu 8 s, jobs 10 s, compile 218 s at -j 6; 0 errors),
  Infamous2Recomp 60.1 MB. 0 unresolved NIDs in the runs (the Sly 1 NID handlers were enough).
- Runs (`sly2_run_dbg.sh`, PAD_AUTOPRESS=1; defaults PS3_VK_STENCIL=1, STENCIL_TEXMASK=0, PS3RECOMP_VK_GUEST_PROGRAMS=1):
  90 s: 52,914 log lines, 640 flips; 240 s: 140,659 lines, 1,330 flips (about 5.5 fps on llvmpipe, as Sly 1). No crash, no hang.
  Files opened: Image.zip, System/Shaders.Zip, Sly2/SLY2.WAL, System/Sly2/icon0.png, System/SlyCollection/icon0.png.
- Frame evidence (PNG, 640x360, one every 5 s / 10 s):
  - `D:\SlyPS5\Sly2work\f1\f.000-016.png` (90 s run). f.003 opening pan (pyramid, dusk palette correct), f.008 and f.012 title screen
    ("Sly 2: Band of Thieves" logo, Sly with cane, "Press START button for New Game"), f.016 gameplay (Sly in the museum hub, HUD icon).
  - `D:\SlyPS5\Sly2work\f2\f.000-023.png` (240 s run): same, longer gameplay (Sly walking the museum lobby).
- Colours, vertex colours (main-io fix), BRB/CLB static meshes and stencil shadows all behave: the Sly 1 runtime fixes carried over unchanged
  (no grey planes, no rainbow tint, no ghost boxes seen).
- Issues / not verified on the PC: no input beyond autopress START, so movies (.bik cutscenes), the Bink path, audio (SDL has no device
  in the headless run; no music file was opened within 240 s), save data and the "Press SELECT for menu" path are untested. The dark rounded
  bar behind the "Press START" text looks intended (translucent UI panel) but was not compared with a real PS3 frame. Sly 1's open items
  (black strands, blocky rock texture) are rendering issues of Sly 1's assets and were not looked for here.

## PS5 build (PPSA95472)
`sly2_ps5_build.sh`: lift (all up to date), glue (`sly2_patch_ps5.py` writes /root/sly2/ps5/ps5_app.c, ps5_shims.c, ps5link.sh; game dir "sly2",
log logs/sly2.log, env defaults PS3_VK_STENCIL=1, PS3_VK_STENCIL_TEXMASK=0, PS3RECOMP_VK_RPMERGE=0, PS3_TITLE), build in /root/sly2/ps5/build-sly2
(195 s, 0 failed objects, eboot.elf 80,750,300 B), package: `ps5-native-tool self --sign --magic 0x1D3D154F` -> eboot.bin 79,201,651 B,
sha256 dfaf37c2fd736259f51443a79ecba75e4a7e8f54ab80e14808d4e1d105168e6e, `integrity: valid`, first bytes 4F 15 3D 1D.
param.json: titleId PPSA95472, contentId UP9000-PPSA95472_00-SLY2RECOMPPS5000, conceptId 95472, titleName "Sly 2: Band of Thieves".
icon0.png: 512x512 from the game's USRDIR/System/Sly2/icon0.png. sce_module/libc.prx, README.txt, empty logs/ and cache/.
The script refuses PPSA99901, PPSA95470 and PPSA95471. The decrypted program is copied to `D:\SlyPS5\Sly2\EBOOT.elf` (sha256 equals Sly2.elf's).
Copy steps: work/PS5_INSTALL_SLY2.md.

## Notes
- While this was built, another job added 4 `sly1:lodbias*` edits to scripts/sly1_patch_toolkit.py; sly2_build.sh applied them to the shared fork
  (rsx_draw_engine.h/.c, rsx_vulkan_backend.c) on its first run, so the Sly 2 binaries include that change. The existing Sly 1 binary
  (/root/sly1/..., built 15:27) was not rebuilt; its next rebuild picks the same edits up. The Sly 2 PC run and the PS5 build both worked with them.
- inFAMOUS defaults, `postlift.sh` performance steps and gameplay patches are not used (as in Sly 1).

## Door black screen (2026-12-12)
See PLAN.md "Sly 2 hub-door black screen". PC repro route: D:\SlyPS5\Sly2work\tmp\launch.sh <sec> (needs route.sh, PAD_FILE). Result: reproduced; PC state = HUD-only frames,
game logic alive, no level file reads, SPUs idle; PS5 state = world frames (~1092 draws/frame) but black. Cause not identified.
Stuck-detector: the runtime already has PS3_THREAD_DUMP=<sec> (+PS3_TDUMP_REGS=1) which prints every PPU thread's blocked syscall and the SPU states; no new code added.
env.txt for the next PS5 test: PS3_THREAD_DUMP=10 / PS3_TDUMP_REGS=1 / PS3RECOMP_VK_DUMP=/app0/sly2/logs/shot (verify path against the log's [ps5] env.txt line) / PS3RECOMP_VK_DUMP_EVERY=3 / PS3_SCTRACE=fail.
The screenshots show whether the black frame has world geometry (black lit) or nothing.

See PLAN.md 2026-12-12 function counters: scripts/sly2_fcount.py (SLY2_FCOUNT=1 gives [fc] t=<s> name=+delta lines per second).

## Camera NaN trace (hub door black screen)
See PLAN.md section "camera NaN findings". Chain: func_000D8800 -> func_000D86B0 writes NaN into target 0x46709DA0 (+0x18/+0x20/+0x24) -> func_000913E4 (state 12) -> func_00142FDC stores NaN into actor 0x454CF5F0 +0x188..0x1BC -> actor method 0x11A980 returns NaN -> camera NaN -> collision recursion loop.
Next step: gdb watch target+0x18 writes with NaN condition in func_000D86B0; check func_00197AB0/func_00197840/func_002470C0 (fmod/sincos/atan2 helpers) float semantics.

## Door black screen: cause = VSCR[NJ] (see PLAN.md)
Fix: scripts/sly2_vmx_nj.py (fork ppu_vmx.h, env PS3RECOMP_VMX_NJ, default off) + defaults in sly2_run.sh / sly2_patch_ps5.py (on for Sly 2). Probes: scripts/sly2_camdbg.py probes cd..cd9 (SLY2_CAMDBG=1, off by default).
