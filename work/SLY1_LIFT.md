# Sly 1: first ps3recomp lift and Linux host build (2026-12-10)

Result: **Sly1.elf lifts and compiles into an x86-64 Linux executable**
(`/root/sly1/infamous2-lle/build/Infamous2Recomp`, 48.7 MB). All rebuild.py stages succeed: port, firmware, ppu, spu, jobs, compile and finish.
A 60 s headless test run boots the game: it loads its data archive, starts its SPU threads and issues RSX draws (details below).

## Commands
All run as root in WSL. Paths are on the Windows side (`/mnt/i/Ps3/scripts/`).

```
wsl -d Ubuntu-24.04 -u root --exec bash "/mnt/i/Ps3/scripts/sly1_build.sh"            # lift + compile
wsl -d Ubuntu-24.04 -u root --exec bash "/mnt/i/Ps3/scripts/sly1_build.sh" --only compile   # args go straight to rebuild.py
FORCE=1 ... sly1_build.sh            # rerun every lift step
wsl -d Ubuntu-24.04 -u root --exec bash "/mnt/i/Ps3/scripts/sly1_run.sh" 60          # headless test run
wsl -d Ubuntu-24.04 -u root --exec bash "/mnt/i/Ps3/scripts/sly1_map.sh"             # re-derive the numbers
```

Scripts:
- `scripts/sly1_build.sh` is the Sly 1 version of infamous-ps5's `tools/if1_build.sh`. It does these steps in order:
  1. Clones infamous2-recomp into `/root/sly1/src`.
  2. Runs infamous-ps5's `tools/if2_patch_rebuild.py`, then `sly1_patch_port.py`.
  3. Lays out the VFS.
  4. Runs `rebuild.py --only <step>` once per step, with `-j 6`.

  The firmware, ppu, spu and jobs steps are skipped when nothing they depend on has changed and their output is still there. Those inputs are the ELF, the firmware, the toolkit state and the patched rebuild.py. Logs go to `/root/SlyPS5/logs/sly1_<step>.log` and timings to `sly1_times.txt`.
- `scripts/sly1_patch_port.py` is the Sly 1 version of `tools/if1_patch_port.py`. It makes anchor-based, idempotent edits of `src/infamous2-lle`, and every number is documented in its docstring.
- `scripts/sly1_map.sh` derives the numbers from Sly1.elf into `/root/sly1/map`. It is the Sly 1 version of `tools/if1_map.sh`.
- `scripts/sly1_find_base.sh` is a one-off that picks the infamous2-recomp commit (see "Choices").
- `scripts/sly1_run.sh` does a headless run under `timeout` and writes the log to `/root/SlyPS5/logs/sly1_run.log`.

No toolkit change was needed, so there is no `sly1_patch_toolkit.py`.

## Sly-specific numbers (Sly1.elf, sha256 efaa11e8727134c5cb5574da0f5801d4ec72713b7d32f9087127080dd7cb9142, 3,591,528 B)

| What | Sly 1 | inFAMOUS 2 template | Source |
|---|---|---|---|
| TITLE_ID | BCUS98246 | NPUA80638 | PARAM.SFO |
| APP_VER | 01.00 | 01.03 | PARAM.SFO |
| `--code-end` | **0x299a30** | 0x742e18 | 142 import stubs from 0x298870 to 0x299a10. The value is the last stub plus 0x20, the same rule as if1. Source: ppu_loader.py `EBOOT.imports.json`. |
| PPU entry | OPD 0x00322EF0, 2 PT_LOAD segments, TLS 0x3395C0 | | ppu_loader / run log |
| Functions | 7,959 found by the loader, 8,228 lifted (with 4 mid-function tail wrappers), 5 chunks of about 150k lines | | ppu step |
| SPU ELFs | 4, all entry 0x4080: file 0x2B7200 (76,588 B), 0x2C9D80 (142,800 B), 0x2ECB80 (78,616 B), 0x2FFF00 (32,256 B). Guest address = file + 0x10000. | | extract_spu_images.py, find_spu_elfs.py |
| Wws_Job policy module | **file 0x307D00 (guest 0x317D00), 12032 B, LS 0xA00, handler 0xA2C, image 5** (the first lift wrongly said none; fixed 2026-12-11) | file 0x8D5B00, 11904 B | Run log: SPURS kernel GET ea=0x317D00 size=12032 to LS 0xA00 |
| SPU_IMAGE_EXTRA / JOBMOD_EXTRA | none | inFAMOUS 2's addresses | The SPU interpreter covers missing entries |
| C0DEC0DE job modules | 4, all lifted. They are the job bodies inside the 4 SPU ELFs (ELF+0x80), entry 0x80 | | extract_eboot_jobmods.py |
| Relocatable jobs | 4 lifted: file 0x2B1100, 0x2B2780, 0x2B3C80, 0x2B4C00 (images 300–303) | | lift_relocmods.py |
| DA7ABA5E data modules | none. The step is optional and gives a WARN | | |
| Firmware | the same 4.93 liblv2/libsysmodule/libsre as infamous-ps5. The sha256 values match rebuild.py's tested hashes, so the libsre `--body` offsets are unchanged | | |

Port-file edits:
- **stubs.cpp:** the `ps3_load_prx_modules` body is now empty.
- **gpu_light.c / gpu_ssao.c:** empty installers.
- **run.sh:** title set to Sly, and `PS3_LANG` defaults to `en` (was `pt`).
- **rebuild.py SPU step:** `--title sly1`.
- **jobs step:** each of its sub-steps is wrapped in a try/WARN.

## Stage results (second run: -j 6, clang 18.1.3)

| Stage | Result | Time |
|---|---|---|
| port | ok | 2 s |
| firmware (liblv2 436, libsysmodule 302 and libsre 940 functions, plus 5 libsre SPU bodies) | ok | 2 s |
| ppu | ok, 8,228 functions | 6 s |
| spu | ok, 4 images: 850, 1,650, 903 and 490 functions | 8 s |
| jobs | ok: 4 jobmods + 4 relocmods. WARN: no data modules | 9 s |
| compile | ok, 218 targets | 219 s (first attempt failed at 20 s, see below) |
| finish | ok, wrote `/root/sly1/install.json` | 0 s |

The lift itself is fast: Sly1 is about a fifth the size of inFAMOUS 2. Compile memory peaked at about 6 GB used with -j 6, so there is no OOM risk.

### Compile error fixed
The first attempt failed on `edge_watch.c` with 16 errors from the toolkit's `runtime/spu/spu_helpers.h:1961-1984`: `call to undeclared function 'spu_cbd_pos_ref'` (also `chd`/`cwd`/`cdd`).
- **Cause:** those `*_pos_ref` helpers are defined only inside `#if defined(SPU_BYTES_SSSE3)`, which needs `__SSSE3__`, but the header also uses them outside that block. Plain x86-64 (SSE2) never compiles that header.
- **Why infamous-ps5 never hits it:** its x86 builds target the PS5's `-march=znver2` (`tools/build_zen2.sh`).
- **Fix (in `sly1_build.sh` only, no toolkit edit):** `-march=x86-64-v3` for C and C++. It has the same feature level as znver2 (SSE4.1, AVX2, FMA, BMI2) but none of the AMD-only extensions, so it runs on this i3-14100. `SLY1_MARCH` overrides it.

Because rebuild.py splits `INFAMOUS2_CMAKE_ARGS` on spaces, `CMAKE_CXX_FLAGS` can hold only one flag. The CommonCrypto shim (`infamous-ps5/tools/compat`) is therefore passed as `CMAKE_CXX_STANDARD_INCLUDE_DIRECTORIES`.

### Remaining warnings
- **Compile:** 0 errors and 104 warnings, all in toolkit or port sources (the lifted code is built with `-w`): 53 `-Wmissing-field-initializers`, 15 `-Wunused-variable`, 9 `-Wcomment`, 8 `-Wunused-label`, 6 `-Wunused-function`, 4 `-Wmisleading-indentation`, 4 `-Wformat`, 3 `-Wsign-compare`, and 2 others.
- **Configure:** "glslang not found; guest programs unavailable". Only `glslang-tools` is installed, not the glslang dev CMake package, so Vulkan guest shaders are stubbed. To fix it, install `glslang-dev`, or point `glslang_DIR` at a host glslang build as `build_zen2.sh` does.
- **rebuild.py checks:** WARN `toolkit ... patch not detected`. This is expected: infamous-ps5's fork patch differs from erikomis's patch file.
- **SPU lift:** each image has "unsupported .word" counts (data inside .text: 549, 1,067, 596 and 338). They are not a problem.

## Test run (60 s, headless, `scripts/sly1_run.sh`)
The game booted and ran until the timeout killed it (rc 137). The log has 4,046 lines.

What worked:
- liblv2 was lifted and running, and the HLE modules loaded.
- `cellGame` read the title ID BCUS98246 from PARAM.SFO.
- The Vulkan backend initialised, with vblank at 59.94 Hz.
- The game opened `Image.zip`, `System/Shaders.Zip`, `Sly1/SLY.WAC` and `Sly1/SLY.WAL`, `System/Sly1/icon0.png` and `Sly1/music/paris.bnk`.
- `cellGcmSys` SetFlipMode, tiles were set up, and RSX CLEAR_SURFACE, DRAW_ARRAYS and DRAW_INDEX_ARRAY commands ran.
- 6 SPU threads ran lifted images.

Still open:
- Two HLE NIDs are unresolved: **cellSysutilAvconfExt 0xFAA275A4** and **cellSysutil 0xE7FA820B**.
- At the end, the 5 to 6 SPU threads (ids 2000–2005) sit at LS pc 0x13F4 in a read of channel 0 (an event wait with evmask 0x400), and the PPU loops on `semaphore_wait(sem=35, timeout=5000)`.

Runtime bugs were out of scope for this job and were not investigated.

## Choices and notes
- **infamous2-recomp commit.** infamous-ps5 pins `a69a052`, but that hash no longer exists upstream: erikomis rewrote the history on 2026-11-14 (commit 61ad6ff). I used **e187792** (2026-11-06, "Merge branch 'perf/rsx-thread'"), for two reasons:
  - It is the newest commit whose `main.cpp`, after infamous-ps5's patchers, takes `tools/main_guard_counts.patch` with no line offset. Every newer commit needs an offset of 19 or more.
  - The fork lacks `PS3_TB_SCALE`, which arrives in the very next commit (0d872c2).

  `PORT_COMMIT=` overrides the choice.
- **The executable's name.** Sly1.elf is presented to rebuild.py as `infamous2/game/EBOOT.elf`. rebuild.py hard-codes that name, and the PPU step's file names (`out/EBOOT.*.json`) follow from it. In the VFS, `USRDIR/Sly1.elf` sits beside `Sly1.self`, and `USRDIR/EBOOT.elf` is a symlink to it. The game's argv[0] is `/dev_bdvd/PS3_GAME/USRDIR/EBOOT.BIN`.
- **VFS layout.**
  - Nothing is copied from F: except the PS3_GAME top-level files (about 5 MB).
  - LICDIR and TROPDIR are symlinks into the owner's folder, and so is every USRDIR entry.
  - `dev_hdd0`, the saves and `dev_hdd1` are real folders under `/root/sly1`.
  - **Caveat:** drvfs makes `/mnt/f` writable for root, so a guest write to `/dev_bdvd` would reach the owner's drive. Games normally never write to the disc and none did in the test run. For a hard guarantee, remount F: read-only in WSL or copy USRDIR's small top-level files.
- **Toolkit.** `if2_patch_toolkit.py` was **not** run (`if1_build.sh` does not run it either). The fork's `.if2_patches_applied` tag file (470 tags) arrived with `toolkit/added` at setup, so it would be a no-op. Nothing in the infamous-ps5 repo or the fork was edited.
- **Kept on purpose:**
  - `edge_watch.c`: it is inert without `PS3_EDGE_WATCH`.
  - `game_patches.cpp`: `PS3_PATCHES` keys on this ELF's own PPU hash, and `PS3_ASPECT` is hash-checked against inFAMOUS 2's EBOOT.
  - The `infamous2_*` symbol and target names.
- `/root/if2/.venv` was created as a symlink to `/opt/ps3recomp-venv`.

## 2026-12-11: the "SPU hang" (Wws_Job policy module) and two missing NIDs

### What the hang really was
- **The two symptoms were not the blocker.**
  - The 5 SPUs at LS 0x13F4 (`rdch ch0`, evmask 0x400 = SPU_EVENT_LR) are the SPURS kernel idling with no ready workload. The toolkit re-polls the reserved line every 1 ms, so a missed LR raise would still be caught.
  - `semaphore_wait(sem=35, timeout=5000)` is the "Bink Snd" thread (sem 35 is created right before it) polling while `splash.bik` plays. Those waits stop at the video's `cellAudio PortClose`.
- **The real stall was the sixth SPU.** A guest-thread dump (`PS3_THREAD_DUMP=10`, new `scripts/sly1_run_dbg.sh`) showed SPU 0x2002 running at all times (status 0x1) at LS 0x2C2C..0x2C38, with evstat 0x402 and evmask 0x2 (stall-and-notify).
- The log showed the kernel loading a game-owned module, then running it in the interpreter:
  - `[spu-ovl] ... evicted by GET ea=0x00317D00 -> LS 0x00A00 size=12032`
  - `[spu-smc] microstep img=100 pc=0x02B84 ... handing to the interpreter`
  - `[mfc-list] STALL ... (SN raised, parked mask=0x1) loadJobState@12A0=00A00001`
- **The module is Sly 1's own copy of the Wws_Job SPURS policy module**, the same one inFAMOUS 2 has (inFAMOUS 2: file 0x8D5B00, 11904 B).
  - Disassembly (toolkit `spu_disasm.py`) shows the entry stores `br 0xA2C` at LS 0 (the interrupt vector) and sets the event mask to SN.
  - Its loop polls `g_WwsJob_loadJobState` at LS 0x12A0 (`ceqhi 2/3`). The runtime's wwsjob code names the same offsets (spu_drain.c, spu_channels.c).
  - It has no "wwsjob" string, so the first lift wrongly concluded Sly had none.
- **Why it hung:** run in the interpreter, the stall-and-notify interrupt is never taken. The handler at 0xA2C, entered through the lifted drain-loop hook, never runs, so loadJobState stays kReadCommands (1). The job manager then spins forever, and every job chain the game kicks (audio and the title's jobs) never completes.

### Fix (reproducible; `scripts/sly1_patch_port.py`, applied by `sly1_build.sh`)
- **rebuild.py SPU step:** carve file 0x307D00, 12032 B to `out/wwsjob_pm.bin` and wrap it as `spu/images/wwsjob_pm_at_00317D00.elf` (`--base 0xA00 --entry 0xA00`). Lift it with `--extra-funcs wwsjob_pm_at_00317D00=0xA2C`. This is the same recipe as inFAMOUS 2's, with Sly's numbers.
- **stubs.cpp:**
  - `WWSJOB_PM_EA 0x00317D00`, `WWSJOB_PM_SIZE 12032`, `WWSJOB_PM_IMAGE 5`.
  - `ps3_load_prx_modules()` registers the region again (`spu_overlay_register_region_at`).
- **sly1_build.sh:** after the spu step it checks that `spu_workloads.c` really gave `wwsjob_pm_at_00317D00` image id 5 (it did), and stops otherwise.
- **sly1_patch_port.py:** a new `edit_any()` helper lets the edits apply both to a fresh template and to a tree carrying the previous version's "no policy module" edit.

### The two NIDs (`scripts/nid_lookup.py`: sha1(name + NID suffix) over the toolkit's identifiers)
They are registered in stubs.cpp with `ps3_hle_register_ctx`, and behave as in RPCS3:
- **cellSysutilAvconfExt 0xFAA275A4 = `cellVideoOutGetScreenSize(videoOut, float*)`.**
  - It returns CELL_VIDEO_OUT_ERROR_VALUE_IS_NOT_SET (0x8002B228) and leaves `*screenSize` untouched (no 3D TV).
  - A NULL pointer returns 0x8002B222, and a non-primary output returns 0x8002B225.
  - Log line: `[cellAvconfExt] VideoOutGetScreenSize(out=0) -> 0x8002B228`.
- **cellSysutil 0xE7FA820B = `cellSaveDataEnableOverlay(int)`.** It returns 0 (void in RPCS3). Log line: `[cellSaveData] EnableOverlay(1)`.

### Before and after (60 s headless runs)
Logs are kept in `/root/SlyPS5/logs`:
- `sly1_run_before.log` and `sly1_run_before_dbg.log`: before the fix.
- `sly1_run.log` and `sly1_run_fix_dbg.log`: after it.
- `sly1_run_fix_autopress90.log`: 90 s with `PAD_AUTOPRESS=1`.

| | before | after |
|---|---|---|
| log lines | 4,046 | 46,260 |
| unresolved NIDs | 4 | 0 |
| `[ch-wait]` idle-SPU lines | 145 | 29 |
| SPURS event-port sends (job completions to the PPU) | 2 | 20,264 |
| SPU 0x2002 | spinning in the interpreted job manager for 45 s | jobs run; all SPUs idle normally between bursts |
| files opened | 10 (last: splash.bik) | 14: also `music/paris_Normal.xvag/.mid` and `paris_Start.xvag/.mid`, streamed and looped (fd 7) |
| reads of SLY.WAL (fd 5), large offsets of 87–88 MB | none | ongoing |
| audio driver (brbDriver/brbClient queues) | stuck, 4 events pending | flowing |
| flips (GCM_FLIPCOUNT, dbg runs) | 800 by 47 s; ~4/s after the video | 780 by 58 s; ~5/s after the video |

With PAD_AUTOPRESS, the title reacts to input: at about 40 s the paris music restarts (files reopened). No new level files were opened within 90 s.

### Next blocker
- **The screen stays black after the video** (frame dumps via `PS3RECOMP_VK_DUMP`). The likely cause is the compile log's `Vulkan: glslang not found; guest programs unavailable`: no RSX vertex or fragment program is translated, so draws produce nothing. The Bink frame itself is drawn, though wrongly. Until that is fixed, whether the game sits on the title screen or is stuck there cannot be told from pixels.
  - **Fix:** a host glslang (glslang-dev, or a glslang build that `glslang_DIR` points at, as in infamous-ps5's `build_zen2.sh`). This needs a package install or a git build, so it was not done here.
- **About 5 frames per second after the video** on llvmpipe. Not investigated.
- Only 40 `DRAW` lines are logged (the cap), so draw counts are not a useful metric. Use the `[flip]` counter (`scripts/sly1_run_dbg.sh`) instead.

New scripts:
- `scripts/sly1_run_dbg.sh`: a sly1_run.sh run plus thread dumps, flip counters, frame dumps and extra `VAR=value` settings.
- `scripts/ppm2png.py`: converts the frame dumps.
- `scripts/nid_lookup.py`: looks up NID names.

## Next
1. Find the SPU/PPU wait in the test run (done 2026-12-11, above): what posts semaphore 35, and which event the SPURS workers at LS 0x13F4 are waiting for (job-chain kick, `cellSpursJobChain` HLE vs the lifted libsre). Also implement or stub the two unresolved NIDs.
2. Build glslang for the host so guest shaders are translated on Linux.
3. Run the post-lift steps (`tools/postlift.sh` equivalents: spu_lsb/jtab/leaf, patch_port_cmake) once the game runs.
4. Then do Sly 2 and Sly 3 the same way, and the PS5 build after that (`tools/ps5/build_if2.sh` equivalent).

## 2026-12-11: PS5 build (PPSA95470)

Result: **`scripts/sly1_ps5_build.sh` builds Sly 1 for the PS5 end to end** (lift, configure, compile, link, sign and
package). The output is `D:\SlyPS5\PPSA95470`, a signed homebrew app laid out like infamous-ps5's single-game apps and
the triangle test app. Two clean runs: 0 failed objects, link on the first try, `ps5-native-tool self --inspect`:
`integrity: valid`. It has **not been run on a PS5** yet. Copying the app and the game data: `work/PS5_INSTALL.md`.

### Command
```
wsl -d Ubuntu-24.04 -u root --exec bash "/mnt/i/Ps3/scripts/sly1_ps5_build.sh"
```
Options: `RECONFIGURE=1`, `JOBS=n` (at most 6), `SKIP_LIFT=1`, and `PS5_EMBED_EBOOT=1` (builds the decrypted ELF into
eboot.bin; off by default). Logs: `/root/SlyPS5/logs/sly1_ps5_{build,lift,toolkit,cfg,compile,package}.log`.
Time: about 5 min when the lift is up to date (the compile is about 290 s at -j 6).

### The steps (infamous-ps5's recipe: tools/ps5/build_if2.sh + ps5link.sh + package_if2.sh)
1. **Lift:** `sly1_build.sh` with the new `SLY1_STEPS="port firmware ppu spu jobs"`. It is the same tree and the
   same up-to-date checks as the Linux build, so nothing is duplicated. With no `SLY1_STEPS`, sly1_build.sh does exactly what it did before.
2. **Glue:** these follow build_if2.sh:
   - ps5cc, ps5.cmake and compat/ps5_compat.h are copied into `/root/if2/ps5`.
   - `if2_patch_toolkit.py` runs. It made 0 new edits, so the fork is unchanged.
   - The new `scripts/sly1_patch_ps5.py` writes Sly's `ps5_app.c`, `ps5_shims.c` and `ps5link.sh` into `/root/sly1/ps5`. Each time it regenerates them from infamous-ps5's originals, with anchor-checked edits.
3. **Build:** build_if2.sh's CMake line, into `/root/sly1/ps5/build-sly1`. It uses:
   - the PS5 toolchain (ps5cc, prospero-clang 18, `-ffp-contract=off`, native TLS)
   - the PS5 glslang from `/root/if2/ps5/prefix`, so guest programs are available
   - PacBrew SDL2
   - `ps5link.sh` as the executable link: prospero-lld, RADV `libvulkan_radeon.ps5.a`, the SDK's system modules, then `ps5-native-tool link` to eboot.elf

   Result: `Infamous2Recomp.eboot.elf`, 78,760,620 B. The ELF needs only system modules: libkernel, libSceAgc, VideoOut, AudioOut, Pad, UserService, SystemService and similar.
4. **Package:** package_if2.sh's steps:
   - `ps5-native-tool self --sign --magic 0x1D3D154F` produces `eboot.bin` (77,306,755 B).
   - `sce_module/libc.prx` comes from the triangle runtime.
   - `sce_sys/param.json`: titleId PPSA95470, contentId `UP9000-PPSA95470_00-SLY1RECOMPPS5000`, conceptId 95470, titleName "Sly Cooper and the Thievius Raccoonus". The other fields are package_if2.sh's.
   - `sce_sys/icon0.png`, 512x512, from the game's ICON0.PNG.
   - `README.txt` comes from infamous-ps5's README-app.txt.
   - `logs/` and `cache/` are empty folders.

### Sly's ps5_app.c and ps5link.sh (scripts/sly1_patch_ps5.py)
- **Game dir.** `ps5link.sh` maps a `*build-sly1*` build folder to `-DPS5_GAME_DIR="sly1"`. It compiles ps5_app.c and ps5_shims.c from its own folder, so they never mix with an inFAMOUS build in `/root/if2/ps5`.
- **Game "sly1".** ps5_app.c treats `PS5_GAME_DIR "sly1"` as the game `sly1`, which means:
  - The log is `logs/sly1.log`.
  - `PS3_TITLE` is Sly's.
  - The community-missions switch is never on.
  - The start banner names the Sly build.
  - None of the inFAMOUS-only defaults apply: the G_IF1 / G_IF2FAM engine hacks, the GPU light/SSAO guest addresses, the audio queue tweaks and the DLC unlock files.
  - What is left is infamous-ps5's generic setup:
    - paths: `PS3_VFS_ROOT=/app0/game`, HDD0, dev_flash, gamedata
    - Vulkan guest programs, the SPIR-V and RADV shader caches, `PS3RECOMP_RSX_ENGINE=dispatch`
    - the launcher.ini defaults with no launcher.ini: FSR 1, SMAA, 16x aniso, frame generation off
    - the crash handler, the status thread, `env.txt`
    - the 4 GB guest map in direct memory
- **The ELF.** As in infamous-ps5, the program loads `/app0/game/PS3_GAME/USRDIR/EBOOT.elf`. The user copies the decrypted Sly1.elf there under that name.

### Differences from infamous-ps5's recipe, and why
- **No launcher or installer.** This is a single-game app, like infamous-ps5's own test apps PPSA95460-62, which have no launcher either. The user copies the game data and the decrypted ELF by hand, as described in PS5_INSTALL.md.
- **The decrypted ELF is not built in** (`PS5_EMBED_EBOOT` stays off, as in infamous-ps5 today). That keeps disc code out of the app folder; see PS5_INSTALL.md.
- **The CommonCrypto shim path.** It comes from `infamous-ps5/tools/compat` (`-I`), because build_if2.sh's `~/if2/compat` does not exist in this layout.
- **Dashboard art.** It is a small pure-Python PNG scaler (`scripts/sly1_make_icon.py`), because infamous-ps5 uses another project's `make_sce_art.py` (MP3_PS5_DIR, not available) and PIL is not installed. Only icon0.png is made (no pic0/pic1), like the triangle app.
- **postlift.sh was not run.** Its steps are performance work (SPU lsb/jtab/leaf/shufsame, PPU sp-fast, per-game CMake float modes) measured on inFAMOUS. The PS5 build does not need them, and they are left for later, once Sly runs on the console.
- **No gameplay patches** (`tools/gpatch`). They are inFAMOUS-only.
- **The build folder** is `/root/sly1/ps5/build-sly1`, not `~/if2/ps5/build-<game>`, so it is separate from any inFAMOUS build.
- **The "Bad substitution" warning.** ps5cc prints `ps5cc: 2: Bad substitution` on every compile: line 2 of infamous-ps5's /bin/sh script is bash-only. It is harmless, and infamous-ps5's own build does the same.

### Not verifiable without the PS5 (runtime risks)
- **Memory.** The guest's 4 GB block comes from direct memory, as in inFAMOUS, so the risk is the same as for inFAMOUS: proven there. Sly's code is smaller, so it should fit.
- **Bink.** The movies (splash.bik and the cutscenes) go through the runtime's Bink path. On Linux, `splash.bik` played (its frame was drawn wrongly), and the audio thread waits until the video ends. inFAMOUS never used Bink, so the PS5 Bink path is new.
- **Shaders.** Guest programs are translated with the PS5 glslang into `cache/shaders`, and RADV compiles them on the console. The Linux build shows wrong colours (a rainbow tint, black geometry), and the PS5 picture will likely show the same until that is fixed. Expect first-use stutter.
- **The SPU interpreter** still never delivers SPU interrupts. The Wws_Job policy module is lifted, which avoids the known hang, but any other interpreted SPU code that relies on interrupts would hang the same way.
- **inFAMOUS defaults.** The generic infamous-ps5 defaults (`RSX_ENGINE=dispatch`, `GCM_SEMA_ACQUIRE`, `PS3_EVQ_KICK_MS=150`, ...) were tuned on inFAMOUS and are untested with Sly. Any of them can be overridden in `env.txt`.
- **Timing.** The PS5 runs at 59.94 Hz vblank. Whether Sly holds its frame rate on the console is unknown (Linux with llvmpipe ran at about 5 fps).

### Files
- New:
  - `scripts/sly1_ps5_build.sh`
  - `scripts/sly1_patch_ps5.py`
  - `scripts/sly1_make_icon.py`
  - `work/PS5_INSTALL.md`
- Changed: `scripts/sly1_build.sh` (the `SLY1_STEPS` step selection; the default is unchanged).
- No packages were installed and nothing was cloned.

Linux check afterwards: `sly1_build.sh` (all steps up to date, compile incremental, rc 0) and `sly1_run.sh 60`
(killed by the timeout as usual, rc 137, 35,838 log lines, SLY.WAL and the paris music opened, 0 unresolved NIDs, no crash).

## 2026-12-11: wrong colours (rainbow tint, black geometry)

### Root cause: main-memory vertex colours were read from VRAM
- **How it was isolated:**
  - The textures were fine. `PS3RECOMP_ENG_TEXDUMP` showed 563 DXT5 (0x88) textures and 29 A8R8G8B8 ones. When decoded offline, they looked right (stone walls, plaster).
  - The vertex colours were the rainbow. `PS3RECOMP_ENG_FP_PATCH` made the six world fragment programs output only `saturate(input.col0)`. The whole scene turned rainbow, with flat black patches.
  - `PS3RECOMP_ENG_DRAWSTATS` showed the attribute formats: float3 position, float2 UV and three unorm8x4 colours (attributes 3, 4 and 9).
- **What the attribute log showed:** a new `PS3RECOMP_ENG_ATTRLOG` dump of those colour arrays found MAIN-located arrays (offset bit 31 set) resolving into VRAM. For example, `loc 1 off 0x03419080` resolved to `ea 0xC3419080`. The bytes there were zeros (black geometry) or unrelated data (the rainbow).
- **Why:** Sly calls `MapMainMemory(ea=0x40500000, size=0x4A00000)`, so 74 MB of IO offsets start at 0x100000. It also converts VRAM EAs whose offset pages overlap that range. The runtime's `cellGcmResolveLocated(local=0, ...)` went through `cellGcmResolveOffset`, whose "this page was once derived from a LOCAL EA" shortcut sends any such page to VRAM, even when the caller knows the offset is MAIN.
- **Hardware and RPCS3 behaviour:** a MAIN offset is always translated through the IO table (`rsx::get_address`, `CELL_GCM_LOCATION_MAIN`).

### Fix (scripts/sly1_patch_toolkit.py, run by sly1_build.sh, and so also by sly1_ps5_build.sh)
- **`sly1:main-io`** (libs/video/cellGcmSys.c): for a MAIN location, `cellGcmResolveLocated` asks the IO table first (`cellGcmResolveIO`). Only an offset the table does not map falls back to the old guess. LOCAL is unchanged.
  - This is generic: it is the documented intent of that function ("callers that KNOW the location must use this").
  - All draw-engine reads (vertex arrays, textures, indices) go through it.
  - After the fix, the same arrays resolve to 0x438xxxxx and hold PS2-style colours with alpha 0x80.
- **`sly1:attrlog2`** (rsx_draw_engine.c, diagnostic, off by default): `PS3RECOMP_ENG_ATTRLOG=<n>[:<from frame>]` prints the attributes of draws that have a unorm8 attribute: type, size, stride, location, offset, resolved EA and raw bytes.
- The script is anchor-based and idempotent (tagged edits; a second run makes 0 edits). It stops if an anchor is missing.

### Result (90 s runs, PAD_AUTOPRESS=1, frames every 5 s)
- **Before:** scratchpad `colours/before/f.000-017.png`. The rooftops are rainbow, Sly and the chimneys are black, and the run never reaches the title screen within 90 s.
- **After:** `colours/fix1/f.000-017.png`, contact sheet `colours/sheet_fix1.png`.
  - The opening cutscene ("Paris, France") has the right night-blue palette, warm lit windows and the moon.
  - Sly is drawn in his real colours (blue/grey), with black outlines.
  - The run now reaches the title ("Press START button for New Game") over the rooftops.

### Still off
- A large flat light-grey/white plane covers part of the title-screen view (left/top). Its likely source is translucent geometry, such as the searchlight beam, drawn opaque.
  - **Suspect 1:** `vk_gcm_blend_factor` (rsx_vulkan_backend.c) maps the constant blend factors to ONE, and the backend has no blend-constant state. The constant factors are CONSTANT_COLOR/ALPHA 0x8001-0x8004, with NV4097_SET_BLEND_COLOR 0x031C. PS2 ports use fixed-alpha blending a lot.
  - **Suspect 2:** the full-screen 10-tap glow pass (fp dd500afd44ff9d47).
  - Neither has been confirmed. Next step: log `sf/df` per pipeline, and if 0x8001-0x8004 appear, add `VK_DYNAMIC_STATE_BLEND_CONSTANTS`.
- The `RSX_FP_*` H/R register aliasing (fp16 halves of r registers) is not modelled. No Sly program seen needs it.

## 2026-12-12: the grey shape (BRB not modelled in vertex programs)

### Root cause: the world vertex program always ran its skinning block
- **Not blending.** A blend capture of the title screen (`sly1:capblend`) showed only two blend states in use: SRC_ALPHA/ONE_MINUS_SRC_ALPHA (0x302/0x303) and ZERO/ONE (0x0/0x1). No constant factors (0x8001-0x8004) and BLEND_COLOR is 0, so suspect 1 is ruled out. Suspect 2 (the glow pass) is also ruled out: the planes are opaque world draws (fp 9ea47393bddd35ad, blend off, depth write on).
- **Which draws.** A per-draw pixel diff of a whole frame (`PS3RECOMP_ENG_PASSLOG_DIFF`) named the same object in three grey frames: two draws with 84 and 44 unique vertices, part of a seven-draw group (84/83/44/68/67/66/28 verts, vp 239f8da4d0a91b3f, pipeline 14). Each one repainted 650k to 850k of the 921,600 pixels. The 68-vertex draw of the same group made the tan "spikes" near the Eiffel tower in the opening cutscene.
- **Why.** A vertex dump (`PS3RECOMP_ENG_CAPVTX=84`) shows sane object-space positions (|x| < 56). Attribute 1 (float4, stride 16, MAIN 0x021F0A00) holds valid bone weights for v0-v5 only, e.g. (0,1,0,0). From v6 on it is unrelated data (1056.86 3921.41 -2276.37, -nan, ...). The translated program (`PS3RECOMP_ENG_SHADER_DUMP`) starts with `BRB @1 -> 21`, emitted as `_pc = 2; /* TODO: BRB not modelled */`. Instructions 2-20 are 4-bone skinning (weights a1 x matrix rows c[32..43]). The game sets a TRANSFORM_BRANCH_BITS bit so that static meshes skip that block. Because BRB fell through, every draw was skinned, and a static mesh with a stale weight array was stretched into planes hundreds of units across.
- **RSX/RPCS3 semantics** (VertexProgramDecompiler::GetOptionalBranchCond):
  - D3[23:27] is a bit index into NV4097_SET_TRANSFORM_BRANCH_BITS (0x1FF8).
  - D3[28] set means the branch is taken when that bit is set; clear means it is taken when the bit is clear.
  - The target is the normal branch address. CLB is the call form.

### Fix (scripts/sly1_patch_toolkit.py, tags sly1:brb1..brb5)
- **rsx_vp_decompiler.c:** BRB and CLB now emit `_pc = ((_bb & bit) !=/== 0u) ? target : next`. CLB also pushes the call stack.
  - `_bb` is read from the two `.w` lanes of the viewport rows that follow the 512 constants, which nothing used before: `vp_posscale.w` = bits[0:15], `vp_posoffset.w` = bits[16:31]. Each half is exact as a float.
  - The bits are a draw-time register, so the shader text does not depend on them and no pipeline/program cache key changes.
  - This only happens when the caller turns it on (`rsx_vp_set_branch_bits_live`). The draw engine does; the other decompiler users (live draw, Metal, D3D12, the old Vulkan VP path) keep the old fall-through.
- **rsx_draw_engine.c:** turns the mode on around its decompile call and writes 0x1FF8 into `xf[3]`/`xf[7]` for every draw.
  - That transform tail goes up with the constants on every path (range, full, templates).
  - 0x1FF8 is not on the draw-fast-neutral register list, so a change to it is never replayed from a stale template.

### Diagnostics added (all off by default, same script)
- `capblend`: the draw capture (`PS3RECOMP_ENG_CAPTURE`, `PS3_SNAP_AT`) also prints each blended draw's factors, equations, BLEND_COLOR and BLEND_COLOR2.
- `drawshot1..3`: three pass-log options.
  - `PS3RECOMP_ENG_PASSLOG_EVERY=<n>` reads the target back after every n-th draw.
  - `PS3RECOMP_ENG_PASSLOG_MIN=<draws>` sets the size of the frame that ends the log (default 2500; Sly's frames are about 1500).
  - File names carry the frame and draw numbers.
- `drawdiff`: `PS3RECOMP_ENG_PASSLOG_DIFF=<pixels>` (with EVERY=1) prints `[drawdiff] d= fp= changed= box=` for each draw and writes the target only for draws that changed at least that many pixels. The logged frame is also draw-captured.
- `plrepeat`: `PS3RECOMP_ENG_PASSLOG_REPEAT=<sec>` logs another frame every <sec> seconds. This catches a glitch whose timing varies from run to run (it varies by 10-20 s here).
- `capvtx`/`capvtx2`: `PS3RECOMP_ENG_CAPVTX=<unique vertex count>` dumps the matching captured draws' arrays (type, stride, location, offset), every vertex's slots, and the index list. Use it with `PS3RECOMP_ENG_VCACHE=0` so the vertices are fetched.

### Result (100 s run, PAD_AUTOPRESS=1, frames every 5 s)
- **Before** (scratchpad `grey/before/f.000-016.png`, sheet `grey/sheet_before.png`): flat grey, tan and brown planes cover the title screen from f.010 to f.016. Tan spikes appear in the opening cutscene.
- **After** (`grey/after/f.000-019.png`, sheet `grey/sheet_after.png`): the title screen (f.008-f.017) shows the night rooftops, the water tower, lit windows and Sly with his cane, with no planes. The run then reaches the binocucom intro (f.018-f.019).
- Both builds pass: sly1_build.sh (Linux), and sly1_ps5_build.sh (see below). A second toolkit run makes 0 edits.

### Risk
- **inFAMOUS and other games:** any engine-path vertex program that uses BRB/CLB now really branches on the register instead of always falling through. That is the hardware behaviour.
  - A game that never sets 0x1FF8 reads 0. A BRB with D3[28]=0 ("taken when clear") is then taken where it used to fall through. This is correct, but the picture can change.
  - Check inFAMOUS once with a shader dump (`grep "BRB \*/"`).

## 2026-12-12 - ghost boxes fixed (stencil plane); black strands narrowed, not fixed

**Ghost boxes (B) - root cause and fix.** Sly's blob/volume shadows are stencil volumes (vp 3de62598 / fp a7f2b45a writes
stencil, a cover quad then darkens only where stencil == ref). The Vulkan engine only creates a stencil plane in its depth
target when `PS3_VK_STENCIL=1` (D32_SFLOAT_S8_UINT, `vk_stencil_on`). Without it the stencil test is a no-op, so the cover
quad darkened its whole box: faint dark translucent rectangles on pale walls and vertical bands on the rooftop floor.
With stencil on they are gone (PC, llvmpipe). Fix: `sly1_run.sh` exports `PS3_VK_STENCIL=1 PS3_VK_STENCIL_TEXMASK=0`;
`sly1_patch_ps5.py` makes ps5_app.c `env_default` the same two vars when game == "sly1" (tag `sly1:stencil`).
TEXMASK=0 because Sly never samples stencil through a texture, so a stencil write need not remake the depth copy.
Before = run with explicit `PS3_VK_STENCIL=0`; after = default.

**Strands (A) - findings.** Not the outline lines (vp d5e291a9/2e4fdd65 / fp 410d40f7: skipping them leaves strands).
`PS3RECOMP_ENG_SKIP_CYCLE=0:100000:<fp>` for a whole run: strands remain with fp 56ddcf96 / 24845201 skipped, vanish with
fp 79831d3f skipped. Those are vp 0b888509 draws (n = 13/34/32 verts, indexed, 3 slots stride 32, tex 16x16 DXT, fpk[0] a
dark blue, a3 alpha 0.5), each issued twice per frame (z-write 1 then 0, alpha test 0x206 then 0x201). Vertex plots show thin
torn triangle strips. Not yet decided whether the geometry itself is bad (attribute stride/offset, a0 location 1 off
0x00622300) or whether they are the intended fur/rim pass drawn wrongly (depth, alpha test, blend). Next step: compare the
alpha-tested pass (0x206) with PS3 semantics; try forcing a distinct depth func or dropping the 2nd pass.

**Diagnostics added** (`sly1_patch_toolkit.py`): `sly1:capvtx3` `PS3RECOMP_ENG_CAPVTX=9000+<prim>`; `sly1:capvtx4/5`
`PS3RECOMP_ENG_CAPVTX=7777 PS3RECOMP_ENG_CAPVTX_FP=<fp hash hex>` dumps every captured draw of one fragment program.

**C (pause menu has no text on PS5, fine on PC).** Not investigated in the engine; the PC build draws it, so it is most
likely PS5-side (Vulkan driver/format or the font atlas upload path). No change made.

**Risks.** Depth target becomes D32_SFLOAT_S8_UINT (more memory on 2 GB boxes; RADV format support); change is Sly-only
(run script and `game=="sly1"` branch), so inFAMOUS paths are untouched. Diagnostics are env-gated.
