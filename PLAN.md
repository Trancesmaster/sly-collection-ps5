# Sly Collection PS5 — static recompilation plan

Goal: run The Sly Collection (PS3, USA disc **BCUS98246**) natively on a jailbroken PS5 (etaHEN),
following the approach of ChaosTheory1075/infamous-ps5. No game files or recompiled game code
are ever committed or shared — everything is generated from the owner's own disc dump.

## Reference projects
- infamous-ps5 (ChaosTheory1075) — PS5 homebrew app + launcher, Vulkan RSX via Mesa RADV, GPL-3.0
- ps3recomp (sp00nznet, NoahBPeterson fork + patch pinned in toolkit/BASE_COMMIT.txt)
- infamous2-recomp (erikomis) — per-game port templates
- PS5 Payload SDK (ps5-payload-dev/sdk), PS5_Mesa (mihawk-99), ps5-plume-triangle

## Build machine
- Windows PC, WSL2 Ubuntu 24.04, clang 18, run as root (per infamous-ps5 scripts)
- Work dir: D:\SlyPS5 (Linux: /mnt/d/SlyPS5) — 2.7 TB free

## Milestones
1. Toolchain: Ubuntu 24.04 in WSL2, clone infamous-ps5 + ps3recomp fork, apply patch,
   build the PS5 SDK + Mesa RADV, confirm the inFAMOUS build scripts run (no game needed for toolchain).
2. Dump + inspect: dump BCUS98246, decrypt EBOOT(s), find how the collection splits Sly 1/2/3
   (one EBOOT with menu, or separate ELFs per game).
3. Lift: run ps3recomp on the Sly EBOOT(s), get the generated C++ to compile for x86-64 Linux/Windows first
   (faster debug loop than the console).
4. PS5 port: adapt infamous-ps5's tools/ps5 build + launcher for Sly (title ID, folder, entry points).
5. Per-game fixes: stubs, SPU jobs, RSX/shader issues, timing — Sly 1, then 2, then 3.
6. Polish: launcher, saves, trophies, settings.

## Status
- [x] Reference repos reviewed
- [x] Owner confirmed: USA disc, PS5 with etaHEN, WSL2 build
- [x] Ubuntu 24.04.5 installed in WSL2 (no user account; run builds with `wsl -d Ubuntu-24.04 -u root`)
  — 8 cores, 15 GB RAM visible, /mnt/d has 2.7 TB free
- [x] Toolchain built and verified 2026-12-10 (scripts/verify_toolchain.sh: all OK)
  - Lives inside WSL (fast Linux disk), layout matches infamous-ps5's hard-coded paths:
    /root/SlyPS5/infamous-ps5 (= ~/inFamous), ps3recomp-fork patched (= ~/if2/ps3recomp-fork),
    ~/mp3build/tri (plume-triangle: PS5 Payload SDK v0.42, PacBrew v0.40.2, Mesa RADV, ps5-native-tool),
    ~/if2/ps5 (ps5cc, ps5.cmake, PS5 glslang), ~/cdbuild/fw-clean (gta4-ps5 helpers)
  - Rebuild from scratch: scripts/setup_ps3recomp.sh, build_tri.sh, setup_layout.sh, verify_toolchain.sh
    (run with: wsl -d Ubuntu-24.04 -u root --exec bash "/mnt/i/Ps3/scripts/<name>.sh")
  - Meson 1.4+ comes from /opt/meson-venv (Ubuntu's 1.3.2 is too old for PS5_Mesa)
- [x] Triangle test app runs on the owner's PS5 (2026-12-10): SDK, RADV Vulkan, signing and homebrew launch all confirmed
  (D:\SlyPS5\test-triangle\PPSA95471 -> /data/homebrew/PPSA95471)
  - Title IDs: PPSA99901 is taken by another project on the owner's PS5. Test app = PPSA95471
    (scripts/retitle_triangle.sh). Proposed for the Sly port itself: PPSA95470.
- [x] Complete game folder (24.4 GB, checked 2026-12-10):
  F:\PS3\PS3\GAMES\Sly Collection, The (USA) (En,Fr,Es)\Sly Collection, The (USA) (En,Fr,Es)
  PARAM.SFO TITLE_ID **BCUS98246**, v01.00. EBOOT.BIN, Sly1/2/3.self all encrypted SELF.
  Data: Sly1 5.7 GB, Sly2 7.2 GB, Sly3 10.4 GB (mostly .bik movies; one .WAL archive per game, 6.3 GB total).
- [x] Decrypted 2026-12-10 with official RPCS3 v0.0.44-20699 Linux AppImage (/opt/rpcs3, sha256 verified),
  scripts/decrypt_sly.sh (one `--decrypt` per file: extra paths are silently ignored). No firmware or klic needed;
  all four are plain disc APP SELFs (key_rev 7, no NPD block). ELFs live only in WSL: /root/SlyPS5/games/sly/elf/
- Survey (scripts/elfsurvey.py):
  | ELF | code | SPU ELFs | system libraries |
  |---|---|---|---|
  | EBOOT.elf (menu) | 6.9 MB | 21 | 32: GCM, SPURS, Fs, Audio, Np/Trophy, NetCtl, Camera, Mic, Sysutil... |
  | Sly1.elf | 3.2 MB | 4 | 11: GCM, SPURS, Fs, Audio, Game, Sysutil, Trophy, io |
  | Sly2.elf | 3.5 MB | 4 | same 11 |
  | Sly3.elf | 4.0 MB | 4 | same 11 |
  The three games are small and use a narrow, shared set of libraries (all of which ps3recomp + infamous-ps5
  already cover for inFAMOUS), so Sly 1 is a good first target; Sly 2/3 should reuse most of its fixes.
  Movies are Bink (.bik) — needs a Bink decoder path (inFAMOUS didn't use Bink).
- [x] First ps3recomp lift of Sly1.elf on the Linux host (2026-12-10): all rebuild.py stages pass and the build produces
  /root/sly1/infamous2-lle/build/Infamous2Recomp. A 60 s headless run boots, reads SLY.WAL and draws via RSX, then waits on
  SPU events. Details: work/SLY1_LIFT.md (scripts/sly1_build.sh, sly1_patch_port.py, sly1_run.sh)
  - Reviewed and rerun: build up to date, 48.7 MB x86-64 PIE, test run reproduces (4,046 log lines).
  - Game folders are now links into a READ-ONLY bind mount /mnt/sly_ro/PS3_GAME (scripts/sly_ro_mount.sh, sourced
    by sly1_build.sh and sly1_run.sh); writes there fail with EROFS, so F: can't be modified.
  - Port template: infamous2-recomp e187792 (infamous-ps5's pinned a69a052 was lost in an upstream history rewrite).
  - Host build uses -march=x86-64-v3 (toolkit spu_helpers.h needs SSSE3+; the PS5 build uses znver2 anyway).
  - Open at runtime: 5-6 SPU threads wait on channel 0 (LS 0x13F4, event mask 0x400), PPU loops on semaphore 35;
    missing HLE NIDs cellSysutilAvconfExt 0xFAA275A4, cellSysutil 0xE7FA820B; glslang dev libs missing on host
    (guest shaders stubbed on Linux).
- [x] 2026-12-11 Sly 1 SPU hang fixed. Cause: Sly 1's own Wws_Job SPURS policy module (guest 0x317D00, 12032 B,
  LS 0xA00, irq handler 0xA2C; no "wwsjob" string so the first lift missed it) ran in the SPU interpreter, which never
  takes its stall-and-notify interrupt, so the job manager spun forever. Now carved + lifted like inFAMOUS 2's (image 5).
  The LS 0x13F4 waits were just idle SPURS kernels; sem 35 was the Bink sound thread. NIDs added: 0xFAA275A4 =
  cellVideoOutGetScreenSize (RPCS3 behaviour), 0xE7FA820B = cellSaveDataEnableOverlay. Verified: clean forced
  rebuild, 60 s run 44k log lines, ~19k SPURS job events (was 2), music (paris_*.xvag) streams, 0 unresolved NIDs.
- Game source is now I:\[PS3]\Sly Collection, The (USA) (En,Fr,Es) (F: is the fallback), still mounted read-only.
- [x] 2026-12-11 Host glslang installed (Ubuntu glslang-dev 15.1.0; added to build_tri.sh). Rebuilt with guest
  shaders; sly1_run.sh now sets PS3RECOMP_VK_GUEST_PROGRAMS=1. 90 s run: the opening cutscene renders in 3D
  ("Paris, France 4:20 am" rooftops, Cooper mask logo). Colours look off (rainbow tint, some black geometry).
- [x] 2026-12-11 PS5 build of Sly 1: scripts/sly1_ps5_build.sh -> D:\SlyPS5\PPSA95470 (signed eboot.bin 77 MB,
  libc.prx, param.json, icon0.png; no game data). Copy steps: work/PS5_INSTALL.md. Details: work/SLY1_LIFT.md.
- [x] 2026-12-11 Colours fixed: Sly's vertex-colour arrays (main memory) were resolved into VRAM by
  cellGcmResolveLocated's local-page shortcut; now the IO table is asked first, like RPCS3 (scripts/sly1_patch_toolkit.py,
  tag sly1:main-io, shared runtime). Verified: correct night palette, title screen, game proceeds into the
  opening binocucom view (90 s autopress). PS5 app rebuilt (eboot.bin 77,309,059 B, integrity valid).
  Still off: a flat light-grey plane over part of the title screen (suspect constant blend factors 0x8001-0x8004
  mapped to ONE in the Vulkan backend, or the glow pass). inFAMOUS not re-tested against the shared change.
- [x] 2026-12-12 Grey shape fixed: the vertex-program translator never took BRB/CLB branches, so Sly's static
  meshes ran the 4-bone skinning block with stale weights and stretched into huge planes. BRB/CLB now test
  NV4097_SET_TRANSFORM_BRANCH_BITS (0x1FF8), passed in vp_posscale.w/vp_posoffset.w (sly1_patch_toolkit.py
  sly1:brb1-5, draw-engine path only). Verified: clean title screen, 100 s autopress run reaches gameplay
  (Sly on the rooftops). PS5 app rebuilt (eboot.bin 77,312,579 B, integrity valid). inFAMOUS not re-tested.
- [x] 2026-12-12 First PS5 run (user photos, logs read over FTP at /mnt/usb2/homebrew/PPSA95470): game runs at ~60 fps,
  opening, title and level 1 play. Pause-menu text was missing on PS5 only: fixed by PS3RECOMP_VK_RPMERGE=0 alone
  (tested on console: 47-60 fps; all three switches gave 24 fps). Now defaulted in the sly1 ps5_app.c (sly1_patch_ps5.py).
- [x] 2026-12-12 Ghost boxes: Sly's blob shadows are stencil volumes; Vulkan depth target had no stencil plane, so the
  cover quad darkened its whole box. PS3_VK_STENCIL=1 (+TEXMASK=0) now default in sly1_run.sh and the PS5 app.
  PC verified (clean title/cutscene frames). Not yet seen on console. Rebuilt PS5 app: eboot.bin 77,313,027 B, valid.
- [x] 2026-12-12 Deploy lesson: push ONLY the signed D:\SlyPS5\PPSA95470\eboot.bin (starts 4F153D1D). The raw build-dir
  Infamous2Recomp.eboot.elf has the SIE note filled by the sign step and the PS5 refuses it ("Can't start the game or app",
  klog: sceSblACMgrGetFsSandboxType(...eboot.bin) failed 0x80020008). The PS5 FTP serves the signed file back as a 78.76 MB ELF.
  PS5 reachable at 192.168.4.47: FTP 2121 (anonymous), klog 3232 (read-only), web file manager 8888; 9021 is the ELF loader
  (never send to it). USB drive number changes after restarts (was usb2, then usb1): app at /mnt/usbN/homebrew/PPSA95470.
- [x] 2026-12-12 Console-verified: new signed build (stencil + RPMERGE=0) launches, ghost shadow boxes fixed (user), 55-60 fps.
- [ ] Open: black strands on Sly (narrowed to fp 79831d3f / vp 0b888509, alpha-tested double pass; not fixed);
  blocky rock texture (low mip?) in the jungle level; faint vertical lines on rooftop floor (maybe the same stencil fix).
- [ ] Next: user tests the new eboot.bin; then Sly 2, Sly 3, collection menu (title IDs proposed PPSA95472/95473).
- [ ] Next: first console run of PPSA95470 (logs/sly1.log); rendering fixes (colours/lighting) on PS5 and Linux.
  Note: the SPU interpreter still never delivers SPU interrupts.
- Game structure (from the partial copy): USRDIR/EBOOT.BIN = collection menu (SELF, encrypted),
  Sly1.self + Sly1/ (SLY.WAL 1.4 GB data archive, .bik movies, music), Sly2.self + Sly2/, Sly3(.self) + Sly3/,
  System/ save folders per game. So: 4 separate programs to lift (menu + 3 games), Sly 1 first.

- [ ] 2026-12-12 Queued (user said yes): higher internal render resolution in the Vulkan renderer for sharper logo/text (PS3_RES_SCALE is Metal-only; PS3_ANISO already 16). Do AFTER the strands/rock-texture builder finishes (same renderer files). HD texture replacement = separate later project (assets stay off I:\).
- [ ] Then: Sly 2.

## Sly 2: Band of Thieves (PPSA95472), started 2026-12-12
Notes: work/SLY2_LIFT.md. Copy steps: work/PS5_INSTALL_SLY2.md. Scripts: scripts/sly2_*.sh / sly2_*.py (Sly 1's recipe, separate dirs /root/sly2).
- [x] 2026-12-12 Stage 1 (PC): Sly2.elf (sha256 a87b9af5..., already decrypted by decrypt_sly.sh) lifted + compiled first try
  (code-end 0x2dc588, same 4 SPU ELFs, Wws_Job policy module byte-identical to Sly 1's at file 0x346B80 / guest 0x356B80, image 5).
  No new runtime edits. 240 s PC run (llvmpipe, autopress): title screen and gameplay (museum hub) render correctly, 0 unresolved NIDs,
  no hang/crash. Frames: D:\SlyPS5\Sly2work\f1 (90 s) and f2 (240 s). Movies/audio/saves not exercised.
- [x] 2026-12-12 Stage 2: scripts/sly2_ps5_build.sh -> D:\SlyPS5\PPSA95472 (eboot.bin 79,201,651 B, starts 4F153D1D, integrity valid;
  param.json PPSA95472 / UP9000-PPSA95472_00-SLY2RECOMPPS5000; icon0.png from the game's Sly2 icon) and the decrypted program
  D:\SlyPS5\Sly2\EBOOT.elf. PS5 defaults in ps5_app.c: PS3_VK_STENCIL=1, STENCIL_TEXMASK=0, RPMERGE=0. Not run on a console yet.
- [ ] Next: user deploys PPSA95472 per work/PS5_INSTALL_SLY2.md and tests (logs/sly2.log); then Sly 3 (PPSA95473).
- Heads-up: another job's sly1:lodbias edits in sly1_patch_toolkit.py were applied to the shared fork by sly2_build.sh (Sly 1's existing binary not rebuilt).

### Sly 2 hub-door black screen (2026-12-12, investigation, NO fix yet)
- Reproduced on the PC (llvmpipe) with a closed-loop route (PAD_FILE): title START -> dialogue -> CROSS x12 -> hold D-pad UP up the stairs to the big door.
  Sly reaches the door, the 3D scene vanishes instantly (frames D:\SlyPS5\Sly2work\g3\f.104-f.108 = last good, g4\f.150/f.199 = black with only the HUD Sly icon top-left).
  It never recovers (5+ min), and walking back (D-pad DOWN) does not bring the world back.
- Evidence: after the door the game still runs (main thread 100% busy in game logic incl. a deep tree/BSP recursion func_00190584; flips ~36/s; audio streams fd 6/7 keep reading
  = music continues), but NO new file open/read of level data, no new brb requests (event data 3/4 stop), SPUs all idle (LS 0x13F4), only ~21 guest draws/frame (HUD) = "light" frames.
  PS3_SCTRACE=fail: only benign ETIMEDOUT/EBUSY, no unresolved/unimplemented HLE, no Bink movie opened (only splash.bik at boot). So it is NOT a Bink/movie or syscall-error hang.
- PS5 log differs from the PC: on the PS5 the 'light' (HUD-only) window lasts ~25 s, then 'world' frames return with a constant ~1092 draws/frame (all black) -> the PS5 got
  past the load and draws something that comes out black (render side), while the PC stays in the HUD-only state. Root cause NOT found.
- No runtime change made (Sly 1 untouched, eboot.bin of PPSA95472 unchanged). Diagnostic route scripts: D:\SlyPS5\Sly2work\tmp\{launch,route,h,spam}.sh.
- Next test on the PS5: env.txt lines in the game folder (see work/SLY2_LIFT.md "Door black screen"): diagnostics=1 in launcher.ini for logs/shot.NNN.ppm screenshots every 10 s,
  plus PS3_THREAD_DUMP=10 PS3_TDUMP_REGS=1 PS3RECOMP_ENG_FPSLOG=1 (already on) to see whether the stuck state is HUD-only or world-drawn-black.
- 2026-12-12 follow-up (main thread, tid=1): func_00190584 is a recursive collision/BSP-tree query (node with children at +0/+4, plane via +8), called from ~11 sites
  (object update, e.g. 0xB7848 <- 0x1AD6C <- 0x11F44C <- 0x16FDD0). It is NOT a runaway: every thread-dump sample has the game frame loop (func_000B398C, loop at 0xB3A74:
  update func_0016FBB4 then render func_000570E0) as root, flips continue at ~36/s, the leaf differs each sample. Main is 100% busy only because the update step costs ~28 ms/frame and
  the vsync-wait path (0x20B4B4 usleep) is no longer reached in the sampled frames.
- The transition starts as a GRADUAL fade to black (PC frames g4\p.113-p.126: scene darkens over ~13 dumped frames, then HUD-only black). In the 2nd route Sly was not at the door, so the
  trigger is a level-exit region, not a button. After the fade the game requests nothing: the only event-port senders are brbDriver (tid 8) / brbClient replies (PS3_SCTRACE, filtered log
  /root/sly2/sc.log, 27 MB), main sends no port events; no savedata call, no thr_AutoLoad thread, no file open/read of level data, no sceNp/sysutil callback. So the game state machine
  is waiting on something internal after the fade (not an HLE error). Not solved; needs per-function call counting (hub window vs black window) which requires an instrumented re-lift.
- 2026-12-12 function counters (scripts/sly2_fcount.py, tagged "sly2:fcount", idempotent, run once on /root/sly2/infamous2-lle then ninja; reporter only with SLY2_FCOUNT=1; it also
  lands in the next Sly 2 PS5 build as 20 plain increments, harmless). PC hub vs black, per frame: hub = 1x func_0003CE14 -> 1x func_000B60F4 (collision sweep) -> ~60 tree nodes
  (func_00190584); black = still 1x update/1x object loop/1x render but 3CE14 calls B60F4 ~34x per frame and func_00190584 runs ~130,000x per frame (4.5M/s), func_000B5528 ~310x/frame.
  Frame loop, update and render each still run once per frame in both states (flip rate 5/s -> 36/s because the work is no longer GPU bound). So the game logic is alive but in a
  collision-resolve loop that hits its iteration cap every frame (character/camera stuck in a collision world that is empty/invalid after the level unload) and the game never starts the
  next load. brb: after the fade queues are idle (pending=0), only brbDriver self-events; no request is outstanding, so a lost brb completion is NOT supported by the evidence.

## Sly 2 hub-door black screen: camera NaN findings (latest)
- Swept object in func_000B60F4 is the CAMERA (rays from func_0016A6FC). In the black state camera pos/state holds NaN, so the collision-tree recursion (func_00190584) never converges.
- NaN source: actor 0x454CF5F0 (vtable 0x365160, method code 0x11A980) returns (NaN,NaN,NaN,0) from call #1006; its fields +0xEC/+0xFC/+0x168/+0x188.. hold 7FC00000.
- gdb watch: actor NaN at +0x188 written by func_00142FDC (from func_000913E4, state [+18A8]=12, called with f1 = NaN, lr 0x917F0 / 0xA2024); that f1 = target[+0x18] - angle, target (0x46709DA0) already has NaN at +0x18/+0x20/+0x24 written by func_000D86B0 (from func_000D8800, heading/sincos helper using func_00197840/func_00197AB0/func_002470C0 atan2-like).
- Not yet resolved: first NaN producer inside func_000D86B0 chain, recompiler-vs-game cause; fade starter / load-next-level call not located. No runtime fix, eboot.bin not rebuilt, Sly 1 untouched.
- Tools: scripts/sly2_fcount.py, scripts/sly2_camdbg.py (probes cd/cd2/cd3/cd4, env SLY2_CAMDBG=1, off by default; idempotent). Last PC run with probes did not reach the black state (timing varies).

## Sly 2 hub-door black screen: ROOT CAUSE found (VSCR[NJ] / denormal in the sqrt idiom)
- First NaN producer: func_0002EDFC (camera spring/clamp). It takes the length of the actor-method vector (vcall 0x11A980, actor 0x454CF5F0) with the VMX idiom sqrt(x) = x*vrsqrtefp(x) (+ Newton refinement, then vcmpeqfp/vand to turn a NaN into 0). Near the door the vector is (4e-20, 2e-28, 8e-32): the squared length 1.7e-39 is DENORMAL. The PS3 runs with VSCR[NJ]=1 (denormals flush to zero): rsqrte(0)=inf, 0*inf=NaN, masked to 0, length 0. The recompiled VSCR starts at 0 (NJ off): exact 1/sqrt(1.7e-39)=2.4e19, the refinement overflows, the length becomes -inf (probe [cd9]: L=(-inf,0,0,0)), clamp(f0=NaN) is not caught, camera state +0x34 = NaN*100 = NaN, then NaN spreads camera angles -> 3D4DC/3D40C/19969C -> camera pos/target -> 3F2E8/19B044 -> camera matrix 0x428B90 -> 1952F0 -> D86B0 -> actor 0x454CF5F0 -> 0x11A980 -> camera. NaN rays make the collision tree (func_00190584) spin forever; the world fades to HUD-only.
- Fix: optional forced NJ in the VMX helpers of the shared fork (scripts/sly2_vmx_nj.py, tagged /* sly2:vmxnj */, idempotent, off unless env PS3RECOMP_VMX_NJ=1). Sly 2 turns it on: scripts/sly2_run.sh (PC) and ps5_app.c via sly2_patch_ps5.py (env_default). Sly 1 / inFAMOUS unchanged (default off).
- PC verification: same route with PS3RECOMP_VMX_NJ=1 and SLY2_CAMDBG=1: zero NaN probe lines ([cd6]/[cd8]/[cd9]), frames D:\SlyPS5\Sly2work\nj_f135.png / nj_f150.png / nj_f199.png show the world with Sly at the door area (no black).
- PS5 package rebuilt 2026-12-13 (SKIP_LIFT=1, lifted tree with env-gated SLY2_* probes, all off): D:\SlyPS5\PPSA95472\eboot.bin, 80348707 B, sha256 fe1ae7c98fc951e48ff019e02cad106fb1590794e0a2d30955357008fd0ebb32, starts 4F 15 3D 1D, integrity valid. ps5_app.c sets PS3RECOMP_VMX_NJ=1 by default for Sly 2. NOT yet tested on the console. Sly 1 Linux re-check after the shared header change: build ok, 60 s run, 0 unresolved NIDs.

## 2026-12-13 Sly 2 door: console-verified fix
Cause: VSCR[NJ] (denormal flush) in the camera's VMX sqrt idiom (func_0002EDFC) -> NaN camera -> collision loop -> HUD-only black. Fix: PS3RECOMP_VMX_NJ=1 (default on for Sly 2 only; sly2_vmx_nj.py edits ppu_vmx.h, default off elsewhere).
Signed eboot.bin pushed to /mnt/usb1/homebrew/PPSA95472 (sha256 fe1ae7c9...0ebb32); debug env.txt removed. User confirmed on the PS5: "It work now" (door passes).
Next: Sly 1 strands/rock textures, higher render resolution, Sly 3 (PPSA95473), collection menu, Bink movies.

## 2026-12-13 Sly 2 security-switch cutscene freeze: console-verified fix
Cause: LLE PRX tables (libsysmodule/liblv2/libsre) registered via prx_place_module held bogus entries with addresses outside the PRX image; two collided with real main-program functions (0x8456C, 0x5E544) and ppu_register_function overwrote the game's functions. func_0008456C (starts the child entity 6A4) was a stub, so 6A4 never posted 0x24BDD back to 6A3 and the scene's type-4 wait never resolved.
Fix: scripts/sly2_prxfix.py (tag sly2:prxfix, idempotent) patches runtime/prx/prx_loader.c in the shared fork: skip table entries outside [base, base+image_size). Signed eboot sha256 2fa8c7f4...13058 pushed to PPSA95472; debug env.txt removed. User confirmed on the PS5: "It working".
Open: Sly 1 PS5 package not rebuilt with this fix (it may also have been hit by the same collisions; retest the black strands/rock textures after a rebuild); inFAMOUS not retested; for Sly 3 check PRX collisions first.

## Sly 3: Honor Among Thieves (PPSA95473 later), started 2026-12-13
Notes: work/SLY3_LIFT.md. Scripts: scripts/sly3_map.sh, sly3_patch_port.py, sly3_build.sh, sly3_run.sh, sly3_run_dbg.sh (Sly 2's recipe, work dir /root/sly3).
- [x] 2026-12-13 Stage 1 (PC only, NO PS5 build/deploy): Sly3.elf (sha256 0db7ef9c..., already decrypted by decrypt_sly.sh) lifted + compiled first try
  (code-end 0x362da8, 4 SPU ELFs at file 0x37FB80/0x392700/0x3B5500/0x3C8880, Wws_Job policy module byte-identical to Sly 1/2's at file 0x3D0680 /
  guest 0x3E0680, image 5; the same 2 HLE NIDs; 0 failed objects, 0 unresolved NIDs). No shared-fork edit (sly1_patch_toolkit/sly2_vmx_nj/sly2_prxfix all report 0 edits).
  Runs: opening logo, "Kaine Island" card, title screen ("Sly 3: Honor Among Thieves", attract-mode 3D) and the first binocucom briefing render correctly.
  Frames: D:\SlyPS5\Sly3work.
- [ ] Next: PS5 build PPSA95473 (copy sly2_ps5_build.sh / sly2_patch_ps5.py), a later task.

## 2026-12-13 Sly 3 on the PS5 (PPSA95473) + letterbox bar fix
Sly 3 package built (scripts/sly3_ps5_build.sh, sly3_patch_ps5.py), game data (10.35 GB Sly3 folder + small files + decrypted EBOOT.elf) copied to /mnt/usb1/homebrew/PPSA95473, sizes verified against the disc copy. User: runs, intro and cutscenes fine.
Letterbox bars were 4.3% too short: the game's own 2D batch func_001E4DC0 shrinks every 2D quad by the 0.95 HD safe-area factor, so bars authored slightly wider than the screen ended up narrower. Fix: scripts/sly3_barfix.py (Sly 3 only, SLY3_BARFIX=0 disables) skips the factor for vertices that already reach the screen edge. Signed eboot sha256 d65afd63...efc41 pushed. User confirmed on PS5: "It fixed the box bar". Backup of the previous build: D:\SlyPS5\Sly3\eboot.bin.prebarfix.
Open: motion ghosting / slanted bar edge seen once in a Sly 3 cutscene photo (not reproduced on PC); Sly 1 rebuilt with the PRX fix pushed (rocks/strands result not reported); higher render resolution; collection menu EBOOT; Bink movies; inFAMOUS retest.

## 2026-12-13 Higher render resolution (PS3RECOMP_VK_SCALE), console-verified
PS5 output is 3840x2160 (VK_KHR_display); all three games render 1280x720 and were upscaled by FXAA + FSR1. New shared-fork toolkit script scripts/sly_vkscale.py (tag "vk scale", 42 edits, 2nd run 0) adds PS3RECOMP_VK_SCALE (1..3 in quarter steps, default 1 = unchanged, so inFAMOUS unaffected): colour/depth targets at scaled size; viewport/scissor, snapshots, readbacks (point-sampled back down), occlusion counts, WPOS scale handled. scripts/sly{1,2,3}_patch_ps5.py set env_default PS3RECOMP_VK_SCALE=1.5 (override in env.txt, e.g. 2 or 1).
Pushed to PS5: Sly 1 sha 2891a96e..., Sly 2 bf33abe6..., Sly 3 6c622046... Backups: D:\SlyPS5\PPSA95470\eboot.bin.prescale, PPSA95472\eboot.bin.prescale, Sly3\eboot.bin.prescale.
User confirmed: logos and text clearly sharper in all three, "All 3 gameplay is smooth".
Open: texture detail itself is unchanged (HD texture replacement = separate project); Sly 2 title-screen bars/panel are also inset (same safe-area shrink, only Sly 3 has the barfix; apply to Sly 2 if wanted); collection menu EBOOT; Bink movies; Sly 3 cutscene motion ghosting seen once; inFAMOUS retest with shared changes.

## The Sly Collection menu (PPSA95474), 2026-12-13
Notes: work/SLYMENU_LIFT.md. Install: work/PS5_INSTALL_SLYMENU.md. Scripts: slymenu_{map,build,run,run_dbg,ps5_build}.sh, slymenu_{patch_port,exitfix,patch_ps5}.py (work dir /root/slymenu).
- [x] The disc's EBOOT.BIN is the MCGames front end (not Sanzaru; 21 SPU ELFs, code-end 0x5ac400, no policy module). Lifts + runs on the PC; shows the real menu.
  It starts a game with sys_game_process_exitspawn2(path='/dev_bdvd/PS3_GAME/USRDIR/Sly<N>.self', no argv/envp/data, prio 1001, flags 0x4000000000000010); hooked in the generated import stub (no shared-fork edit).
- [x] PS5 package D:\SlyPS5\PPSA95474\eboot.bin (102,384,995 B, sha256 58ce1a7f...13a3, signed, integrity valid). Launch = sceSystemServiceLaunchApp(PPSA95470/95472/95473), notification fallback. Data about 247 MB (menu only).
- [x] Console run 1: LaunchApp refused (0x8094000F). Now: LoadExec of sly<N>.bin inside PPSA95474, game folder found at runtime (work/SLYMENU_LIFT.md "Run 2"). [ ] Console test of that.
