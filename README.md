# Sly Trilogy PS5 recomp

Scripts and notes for statically recompiling The Sly Collection (PS3, USA, BCUS98246) to run natively on a jailbroken PS5 (etaHEN). Sly 1, 2 and 3 run, plus a collection menu that starts each game and returns to it.

Approach follows [ChaosTheory1075/infamous-ps5](https://github.com/ChaosTheory1075/infamous-ps5): the ps3recomp fork lifts the PPU and SPU code to C++, built with the PS5 Payload SDK and Mesa RADV Vulkan.

# Install guide

This repo has **scripts and notes only**. You build the PS5 apps yourself from **your own copy of the game**. No game files, decrypted programs, firmware, signed programs or lifted game code are in this repo or will ever be, so do not ask for them.

Status: Sly 1, Sly 2, Sly 3 and the collection menu run on the author's PS5 (etaHEN) at 1280x720 rendered, upscaled to 4K. It has been tested on one console only.

Not working or not done: Bink movies are not decoded in any game, textures are the original ones (no HD pack), and the collection menu's credits movies are not used.

## What you need
- A PS5 with etaHEN and ShadowMountPlus (or any loader that lists apps from a `homebrew` folder), and FTP access to its drive.
- A Windows PC with WSL2 and **Ubuntu 24.04** (the scripts run as root inside it), plenty of free disk space (tens of GB for the toolchain, game copies and builds) and several CPU cores. The first build takes hours.
- Your own dump of **The Sly Collection (PS3, USA, BCUS98246)** as a game folder with `PS3_GAME` inside. About 24 GB.
- Basic comfort with a shell, FTP and editing a few paths in the scripts.

## 0. Edit the paths first
The scripts were written for one setup. Before running anything, search them for these and change them to yours:
- `D:\SlyPS5` / `/mnt/d/SlyPS5`: work and output folder.
- `I:\[PS3]` / `F:\PS3\PS3\GAMES\...`: where your game folder is.
- `192.168.4.47`: your PS5's address (FTP port 2121 on etaHEN, klog on 3232).
- `<repo>\scripts`: where you put this repo's `scripts/`.

The scripts only ever **read** your game folder (they use a read-only bind mount), so your original dump is not modified.

## 1. Build the toolchain (once)
Run in WSL as root, in this order (see `scripts/` and `PLAN.md`):
```
wsl -d Ubuntu-24.04 -u root --exec bash <path>/scripts/setup_ps3recomp.sh
wsl -d Ubuntu-24.04 -u root --exec bash <path>/scripts/build_tri.sh
wsl -d Ubuntu-24.04 -u root --exec bash <path>/scripts/setup_layout.sh
wsl -d Ubuntu-24.04 -u root --exec bash <path>/scripts/verify_toolchain.sh
```
`verify_toolchain.sh` must report everything OK. This clones [infamous-ps5](https://github.com/ChaosTheory1075/infamous-ps5), the ps3recomp fork, the PS5 Payload SDK and Mesa RADV, and builds them. It is the same base as infamous-ps5, which you should read first.

Optional, to try a build on the PC before the console: it needs a Vulkan driver in WSL. The `slyN_run.sh` scripts do the PC test runs.

## 2. Decrypt the game programs
```
bash scripts/get_rpcs3.sh        # fetches the official RPCS3 AppImage (checksum verified)
bash scripts/decrypt_sly.sh      # decrypts EBOOT.BIN, Sly1.self, Sly2.self, Sly3.self
```
The decrypted ELFs stay inside WSL (`/root/SlyPS5/games/sly/elf/`). They are your own decrypted copies; never publish them. No firmware or keys are needed for the USA disc.

## 3. Build the three games, then the menu
Each script lifts the game to C++, patches it for the PS5, builds it and writes a signed app folder under `D:\SlyPS5`. Run them in this order, each in WSL as root:
```
bash scripts/sly1_ps5_build.sh        # -> D:\SlyPS5\PPSA95470
bash scripts/sly2_ps5_build.sh        # -> D:\SlyPS5\PPSA95472
bash scripts/sly3_ps5_build.sh        # -> D:\SlyPS5\PPSA95473
bash scripts/slymenu_ps5_build.sh     # -> D:\SlyPS5\PPSA95474  (needs the three above first)
```
- The menu build embeds the three game programs as `sly1.bin`, `sly2.bin`, `sly3.bin` and refuses unsigned or invalid ones.
- Title IDs used: Sly 1 = PPSA95470, Sly 2 = PPSA95472, Sly 3 = PPSA95473, menu = PPSA95474. Change them if they clash with something on your console. The scripts refuse a few IDs that belonged to other apps of the author.
- Sly 2 note: if its link step fails with `undefined symbol sly2_fa`, run `sly2_fcount.py`, `sly2_fall.py` and `sly2_camdbg.py` on the lifted tree and build with `SKIP_LIFT=1 bash scripts/sly2_ps5_build.sh`.
- Each step logs to `/root/SlyPS5/logs/`. The notes in `work/SLY1_LIFT.md`, `SLY2_LIFT.md`, `SLY3_LIFT.md` and `SLYMENU_LIFT.md` explain what each patch fixes and why.

## 4. Put it on the PS5
Everything lives in **one app folder**, the menu `PPSA95474`, so the home screen shows only "The Sly Collection". The three games are sub-folders inside it.

Final layout on the PS5 (the folder is under `homebrew` on your drive, for example `/data/homebrew/` or `/mnt/usb1/homebrew/`):
```
PPSA95474/
  eboot.bin  sly1.bin  sly2.bin  sly3.bin        (signed programs from the build)
  sce_module/  sce_sys/  README.txt
  game/PS3_GAME/                                  (the menu's own data, from your disc)
    PARAM.SFO ICON0.PNG PIC1.PNG ICON1.PAM PS3LOGO.DAT  LICDIR/  TROPDIR/
    USRDIR/EBOOT.elf  Image.zip  System/  Audio/
  PPSA95470/  game/PS3_GAME/...   logs/  cache/  env.txt     (Sly 1 data)
  PPSA95472/  game/PS3_GAME/...                               (Sly 2 data)
  PPSA95473/  game/PS3_GAME/...                               (Sly 3 data)
  logs/  cache/                                   (the apps fill these)
```
Steps:
1. **Upload the app.** Copy `D:\SlyPS5\PPSA95474` (signed `eboot.bin`, `sly1/2/3.bin`, `sce_module`, `sce_sys`) to the PS5. Only the **signed** programs work (a signed program starts with the bytes `4F 15 3D 1D`). The PS5 reports them slightly larger than your local copy; that is normal. `scripts/ps5_ftp_push.ps1` does a resumable FTP upload.
2. **Menu data.** From your disc's `PS3_GAME`: `PARAM.SFO`, `ICON0.PNG`, `PIC1.PNG`, `ICON1.PAM`, `PS3LOGO.DAT`, `LICDIR`, `TROPDIR`, `USRDIR/Image.zip`, `USRDIR/System`, `USRDIR/Audio` go to `PPSA95474/game/PS3_GAME/` (about 250 MB). Keep folder names exactly, case matters.
3. **Game data.** For each game copy its disc folder into its own sub-folder, for example Sly 1: `PS3_GAME/USRDIR/Sly1/` -> `PPSA95474/PPSA95470/game/PS3_GAME/USRDIR/Sly1/`, plus the same small files as in step 2 (`PARAM.SFO`, icons, `LICDIR`, `TROPDIR`, `Image.zip`, `System`). Sly 2 and Sly 3 are the same with `Sly2` and `Sly3`. Sizes: Sly 1 about 5.7 GB, Sly 2 7.2 GB, Sly 3 10.4 GB.
4. **Decrypted programs.** Copy each decrypted ELF from WSL to its game folder, renamed:
   - menu: `.../PPSA95474/game/PS3_GAME/USRDIR/EBOOT.elf` (from the collection's `EBOOT.elf`)
   - Sly 1: `.../PPSA95474/PPSA95470/game/PS3_GAME/USRDIR/EBOOT.elf` (from `Sly1.elf`)
   - Sly 2 and Sly 3 likewise (`Sly2.elf`, `Sly3.elf`).

   It must be exactly the file the build was lifted from. A different file crashes the app.
5. **Start it.** After a rescan, "The Sly Collection" appears on the home screen. Start it and pick a game.

First start of each game is slow while the shader cache fills. Logs go to the app folder's `logs/` (`slymenu.log`, and `PPSA9547x/logs/sly<N>.log`). Read them over FTP while the game is closed, not while it is writing.

## 5. Controls and settings
- Pick a game in the menu with the controller.
- **Back to the menu from inside a game:** hold **touchpad click + OPTIONS + L1 + R1 + L2 + R2** together for 1.5 seconds. The PS button keeps its normal PS5 home behaviour.
- Per-game settings go in an `env.txt` inside that game's sub-folder, one `NAME=value` per line:
  - `PS3RECOMP_VK_SCALE=1.5` render scale (1 to 3 in quarter steps). 1.5 is the default in these builds; 2 is sharper but heavier, 1 is fastest.
  - `SLY3_SCISSOR_FULL=1` (Sly 3) removes thin dark strips at the screen edges during the intro rain scene.
  - `PS3RECOMP_VMX_NJ` is on by default for Sly 2 and Sly 3 (needed for Sly 2's camera). Do not turn it off.

## 6. If something goes wrong
- **Home screen notice "app folder not found" / "could not start Sly N":** the game's sub-folder is missing `game/PS3_GAME/USRDIR/EBOOT.elf`, or its name does not match the title ID. Check `PPSA95474/logs/slymenu.log`, which lists each folder it probed.
- **Black screen or crash at start:** the ELF is not the one the build was lifted from, or a data folder is missing. Check the game's log.
- **PS5 refuses a program:** it is not signed, or it is the raw build ELF. Only the signed `eboot.bin` is deployable.
- **Wrong or missing icon:** check `sce_sys/param.json` and `icon0.png` in the app folder.
- Notes explaining the problems already solved are in `PLAN.md` and `work/`: Sly 2 hub-door black screen, Sly 2 security-switch freeze, Sly 3 letterbox bars, render scale, and the menu launch method.

## Credits
Based on [infamous-ps5](https://github.com/ChaosTheory1075/infamous-ps5) by ChaosTheory1075 and the ps3recomp tooling it builds on. This is an unofficial fan project and is not affiliated with or endorsed by Sony or Sucker Punch. You are responsible for owning a legal copy of the game and for using this only on your own console.

---

## What is here
- `scripts/` - lift, patch, build, sign and deploy scripts (WSL2 Ubuntu 24.04 build host, FTP push to the PS5). Edits to the shared runtime are idempotent, tagged and anchor-checked.
- `PLAN.md`, `work/*.md` - status, root causes found (VSCR NJ denormal flush, PRX table collisions, safe-area shrink, render scale) and install steps.

## What is NOT here
No game files, decrypted programs, firmware, signed `eboot.bin`/`.bin` files or generated/lifted game code. You need your own copy of the game. Nothing in this repo is endorsed by Sony or Sucker Punch.

Network addresses in the scripts (for example the PS5 FTP address) are examples from the author's setup; change them.
