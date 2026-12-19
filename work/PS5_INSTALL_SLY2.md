# Sly 2: Band of Thieves on the PS5: copying the app and your game data (PPSA95472)

Same layout as Sly 1 (work/PS5_INSTALL.md); only the names change. The build (`scripts/sly2_ps5_build.sh`) makes the app in
`D:\SlyPS5\PPSA95472` and the decrypted program in `D:\SlyPS5\Sly2\EBOOT.elf`. Neither holds game data.
Title IDs on your PS5: Sly 1 = PPSA95470, triangle test = PPSA95471, **Sly 2 = PPSA95472**, PPSA99901 is another project (never used).

## 1. The app
FTP the whole folder `D:\SlyPS5\PPSA95472` to the PS5 as **`/data/homebrew/PPSA95472`** (same way as Sly 1).
**The only program file is the signed `eboot.bin`** (its first bytes are `4F 15 3D 1D`). Never push a raw build ELF.
Contents: `eboot.bin`, `sce_module/libc.prx`, `sce_sys/param.json` (titleId PPSA95472, contentId `UP9000-PPSA95472_00-SLY2RECOMPPS5000`),
`sce_sys/icon0.png`, `README.txt`, empty `logs/` and `cache/`.

## 2. The game data (your own copy; not included)
Source: `I:\[PS3]\Sly Collection, The (USA) (En,Fr,Es)\PS3_GAME` (disc BCUS98246).
Destination: **`/data/homebrew/PPSA95472/game/PS3_GAME/`** (the app's virtual `/dev_bdvd/PS3_GAME`).
Keep the folder names exactly (case matters on the PS5).

| From `PS3_GAME\` | To `/data/homebrew/PPSA95472/game/PS3_GAME/` | Size | Needed? |
|---|---|---|---|
| `PARAM.SFO`, `ICON0.PNG`, `PIC1.PNG`, `ICON1.PAM`, `PS3LOGO.DAT` | same names | 5 MB | yes |
| `LICDIR\`, `TROPDIR\` | `LICDIR/`, `TROPDIR/` | small | yes |
| `USRDIR\Image.zip` | `USRDIR/Image.zip` | 39 MB | yes (opened at start) |
| `USRDIR\System\` (whole folder) | `USRDIR/System/` | 1.5 MB | yes (`Shaders.Zip`, `Sly2/icon0.png`, `SlyCollection/icon0.png`) |
| `USRDIR\Sly2\` (whole folder) | `USRDIR/Sly2/` | 6.8 GB | yes (`SLY2.WAL` 1.65 GB, the .bik movies, ...) |
| `USRDIR\Audio\`, `USRDIR\Movie\` | `USRDIR/Audio/`, `USRDIR/Movie/` | 1 GB | probably not (never opened in the Linux runs) |
| `USRDIR\Sly1\`, `USRDIR\Sly3\`, `*.self`, `USRDIR\EBOOT.BIN` | - | - | no (the Sly 1 game folder already has its own copy of what it needs) |

**The decrypted program:** copy `D:\SlyPS5\Sly2\EBOOT.elf` to
`/data/homebrew/PPSA95472/game/PS3_GAME/USRDIR/EBOOT.elf`.
It must be exactly the file the build was lifted from: Sly2.elf, 4,042,344 bytes,
sha256 `a87b9af5e47c3720071c1a5aa906fcb4e8d78b591d76095da2fc159cabe665bf` (the build prints it). A different file crashes the app.

Finished layout:
```
/data/homebrew/PPSA95472/
  eboot.bin  README.txt  sce_module/libc.prx  sce_sys/param.json  sce_sys/icon0.png
  game/PS3_GAME/PARAM.SFO ICON0.PNG PIC1.PNG ICON1.PAM PS3LOGO.DAT LICDIR/ TROPDIR/
  game/PS3_GAME/USRDIR/EBOOT.elf  Image.zip  System/  Sly2/
  logs/  cache/                         (the app fills these)
  env.txt                               (optional: VAR=value per line)
```
No firmware to copy (liblv2/libsysmodule/libsre are linked in).

## 3. First start
Start "Sly 2: Band of Thieves" from the home screen. Log: `/data/homebrew/PPSA95472/logs/sly2.log`.
The PS5 app defaults PS3_VK_STENCIL=1, PS3_VK_STENCIL_TEXMASK=0 and PS3RECOMP_VK_RPMERGE=0 (as Sly 1). Override in `env.txt`.
Update later: copy only the new `eboot.bin`.
