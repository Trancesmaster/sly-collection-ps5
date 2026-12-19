# Sly 1 on the PS5: copying the app and your game data (PPSA95470)

The build (`scripts/sly1_ps5_build.sh`) makes **only the app**, in `D:\SlyPS5\PPSA95470`. It holds no game files.
You copy the game data from your own copy of The Sly Collection yourself. The layout is the one infamous-ps5 uses
for its single-game apps (PPSA95460-62, `tools/ps5/ps5_app.c`): everything lives inside the app's own folder,
which is `/app0` to the program.

## 1. The app
FTP `D:\SlyPS5\PPSA95470` (the whole folder) to the PS5 as **`/data/homebrew/PPSA95470`**, in the same way as the
triangle test app (PPSA95471). It contains:

| File | What it is |
|---|---|
| `eboot.bin` | the signed program: Sly 1's recompiled PPU/SPU code, the lifted firmware (liblv2, libsysmodule, libsre), the runtime and Mesa RADV (Vulkan) are all linked in |
| `sce_module/libc.prx` | the C runtime the app loads (the same file as the triangle app's) |
| `sce_sys/param.json`, `sce_sys/icon0.png` | the title (PPSA95470, "Sly Cooper and the Thievius Raccoonus") and its home-screen icon |
| `README.txt` | infamous-ps5's app README (controls, `env.txt` settings), filled in for Sly 1 |
| `logs/`, `cache/` | empty; the app writes its log and shader cache there |

## 2. The game data (from your own copy, not included)
Source: your folder `I:\[PS3]\Sly Collection, The (USA) (En,Fr,Es)\PS3_GAME` (disc BCUS98246).
Destination on the PS5: **`/data/homebrew/PPSA95470/game/PS3_GAME/`**. The app's virtual `/dev_bdvd/PS3_GAME`
is that folder (`PS3_VFS_ROOT` = `/app0/game`).

Copy these, keeping the folder names exactly as they are (case matters on the PS5):

| From `PS3_GAME\` | To `/data/homebrew/PPSA95470/game/PS3_GAME/` | Size | Needed? |
|---|---|---|---|
| `PARAM.SFO`, `ICON0.PNG`, `PIC1.PNG`, `ICON1.PAM`, `PS3LOGO.DAT` | same names | 5 MB | yes (`PARAM.SFO` gives the title ID BCUS98246) |
| `LICDIR\`, `TROPDIR\` | `LICDIR/`, `TROPDIR/` | small | yes (trophies) |
| `USRDIR\Image.zip` | `USRDIR/Image.zip` | 39 MB | yes (opened at start) |
| `USRDIR\System\` (whole folder) | `USRDIR/System/` | 1.5 MB | yes (`Shaders.Zip`, icons) |
| `USRDIR\Sly1\` (whole folder, with `music\`) | `USRDIR/Sly1/` | 5.4 GB | yes (`SLY.WAL`, `SLY.WAC`, movies, music) |
| `USRDIR\Audio\`, `USRDIR\Movie\` | `USRDIR/Audio/`, `USRDIR/Movie/` | 1 GB | probably not (the Linux runs never opened them; they look like the collection menu's), but copy them if space allows |
| `USRDIR\Sly2\`, `USRDIR\Sly3\`, `Sly2.self`, `Sly3.self` | - | 17.6 GB | no (Sly 2 and 3 are not built yet) |
| `USRDIR\EBOOT.BIN`, `USRDIR\Sly1.self` | - | | no (encrypted; the decrypted program goes in below) |

**The decrypted program:** the app loads `game/PS3_GAME/USRDIR/EBOOT.elf` (in infamous-ps5 the launcher's
installer decrypts it there; this build has no installer). Copy your decrypted `Sly1.elf` there **under the name
`EBOOT.elf`**:

- Source (inside WSL, open it in Explorer as `\\wsl$\Ubuntu-24.04\root\SlyPS5\games\sly\elf\Sly1.elf`).
  It was made by `scripts/decrypt_sly.sh`.
- Destination: `/data/homebrew/PPSA95470/game/PS3_GAME/USRDIR/EBOOT.elf`
- It must be exactly the file the build was lifted from (sha256 `efaa11e8727134c5cb5574da0f5801d4ec72713b7d32f9087127080dd7cb9142`,
  3,591,528 bytes). A different file crashes the app.

(Alternative: `PS5_EMBED_EBOOT=1 sly1_ps5_build.sh` builds the ELF into `eboot.bin` and the app writes
`EBOOT.elf` itself on first start, as infamous-ps5 used to. It is off by default, so that no game code from the disc
ends up in the app folder beyond the recompiled code.)

The finished layout on the PS5:
```
/data/homebrew/PPSA95470/
  eboot.bin  README.txt  sce_module/libc.prx  sce_sys/param.json  sce_sys/icon0.png
  game/PS3_GAME/PARAM.SFO  ICON0.PNG  PIC1.PNG  ICON1.PAM  PS3LOGO.DAT  LICDIR/  TROPDIR/
  game/PS3_GAME/USRDIR/EBOOT.elf  Image.zip  System/  Sly1/  (Audio/  Movie/)
  logs/  cache/                        (the app fills these)
  game/dev_hdd0/  game/gamedata/       (the app makes these: saves and the game's HDD data)
  env.txt                              (optional, your settings: one VAR=value per line, see README.txt)
```

## 3. Firmware modules
**None to copy.** liblv2, libsysmodule and libsre (firmware 4.93) are lifted and linked into `eboot.bin`, and
the runtime registers them as built-in modules (`runtime/syscalls/lv2_prx.c`). Every other system module Sly 1
loads is answered by the runtime's HLE libraries. In the Linux test runs the game read no `/dev_flash` file.
infamous-ps5's staging scripts also copy RPCS3's `dev_flash/sys/external` to `game/dev_flash/sys/external/`. If a
PS5 log ever shows a failed `/dev_flash/...` open, copy the PS3 firmware's `dev_flash/sys/external` folder (from
your own RPCS3 install, `~/.config/rpcs3/dev_flash/sys/external` in WSL) to
`/data/homebrew/PPSA95470/game/dev_flash/sys/external/`. The app already points `PS3_DEV_FLASH` at
`/app0/game/dev_flash`. Never put firmware into `I:\`.

## 4. First start and the log
- Start "Sly Cooper and the Thievius Raccoonus" from the home screen (etaHEN running, as for the triangle app).
- The log is `/data/homebrew/PPSA95470/logs/sly1.log` (the run before: `sly1.prev.log`). It has a status line
  every 15 s and a crash report if the app crashes. Fetch it over FTP after a test.
- The first time each effect appears, its shader is translated, which causes a short stutter. Translations are
  kept in `cache/shaders/`.
- Settings go in `/data/homebrew/PPSA95470/env.txt`, one per line, e.g. `PS3_LANG=fr` or `PS5_LOG_LINEBUF=1`
  (for a log that survives a crash up to its last line).
- Updating the app later: copy only the new `eboot.bin` (and `README.txt`) over the old one. `game/`, `cache/`,
  saves and `env.txt` stay.
