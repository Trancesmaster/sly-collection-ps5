# Sly 3: Honor Among Thieves on the PS5: copying the app and your game data (PPSA95473)

Same layout as Sly 2 (work/PS5_INSTALL_SLY2.md); only the names change. The build (`scripts/sly3_ps5_build.sh`) makes the app in
`D:\SlyPS5\PPSA95473` and the decrypted program in `D:\SlyPS5\Sly3\EBOOT.elf`. Neither holds game data.
Title IDs on your PS5: Sly 1 = PPSA95470, triangle test = PPSA95471, Sly 2 = PPSA95472, **Sly 3 = PPSA95473**, PPSA99901 is another project (never used).

## 1. The app
FTP the whole folder `D:\SlyPS5\PPSA95473` to the PS5 as **`/data/homebrew/PPSA95473`** (same way as Sly 2).
**The only program file is the signed `eboot.bin`** (its first bytes are `4F 15 3D 1D`). Never push a raw build ELF.
Contents: `eboot.bin`, `sce_module/libc.prx`, `sce_sys/param.json` (titleId PPSA95473, contentId `UP9000-PPSA95473_00-SLY3RECOMPPS5000`),
`sce_sys/icon0.png`, `README.txt`, empty `logs/` and `cache/`.

## 2. The game data (your own copy; not included)
Source: `I:\[PS3]\Sly Collection, The (USA) (En,Fr,Es)\PS3_GAME` (disc BCUS98246).
Destination: **`/data/homebrew/PPSA95473/game/PS3_GAME/`** (the app's virtual `/dev_bdvd/PS3_GAME`).
Keep the folder names exactly (case matters on the PS5).

| From `PS3_GAME\` | To `/data/homebrew/PPSA95473/game/PS3_GAME/` | Size | Needed? |
|---|---|---|---|
| `PARAM.SFO`, `ICON0.PNG`, `PIC1.PNG`, `ICON1.PAM`, `PS3LOGO.DAT` | same names | 5 MB | yes |
| `LICDIR\`, `TROPDIR\` | `LICDIR/`, `TROPDIR/` | 6.2 MB | yes |
| `USRDIR\Image.zip` | `USRDIR/Image.zip` | 39.4 MB | yes (opened at start) |
| `USRDIR\System\` (whole folder) | `USRDIR/System/` | 1.5 MB | yes (`Shaders.Zip`, `Sly3/icon0.png`, `SlyCollection/icon0.png`) |
| `USRDIR\Sly3\` (whole folder) | `USRDIR/Sly3/` | **10,353,744,760 B = 10.35 GB (9.64 GiB)** | yes (`SLY3.WAL` 3.13 GB, the .bik movies, ...) |
| `USRDIR\Audio\`, `USRDIR\Movie\` | `USRDIR/Audio/`, `USRDIR/Movie/` | 1.03 GB | probably not (never opened in the Linux runs) |
| `USRDIR\Sly1\`, `USRDIR\Sly2\`, `*.self`, `USRDIR\EBOOT.BIN` | - | - | no |

Total to copy for Sly 3 (everything marked "yes"): about **10.41 GB (9.69 GiB), 10,405,970,172 B**; with the optional Audio and Movie folders about 11.43 GB.
Keep roughly 11.5 GB free on the USB drive and on the PS5 `/data` partition for the data, plus about 80 MB for the app.

**The decrypted program:** copy `D:\SlyPS5\Sly3\EBOOT.elf` to
`/data/homebrew/PPSA95473/game/PS3_GAME/USRDIR/EBOOT.elf`.
It must be exactly the file the build was lifted from: Sly3.elf, 4,744,792 bytes,
sha256 `0db7ef9c30da21a3700cee2c9ae9dff1567c6a44a99e5e0c4189f7ce8b666850` (the build prints it). A different file crashes the app.

Finished layout:
```
/data/homebrew/PPSA95473/
  eboot.bin  README.txt  sce_module/libc.prx  sce_sys/param.json  sce_sys/icon0.png
  game/PS3_GAME/PARAM.SFO ICON0.PNG PIC1.PNG ICON1.PAM PS3LOGO.DAT LICDIR/ TROPDIR/
  game/PS3_GAME/USRDIR/EBOOT.elf  Image.zip  System/  Sly3/
  logs/  cache/                         (the app fills these)
  env.txt                               (optional: VAR=value per line)
```
No firmware to copy (liblv2/libsysmodule/libsre are linked in).

## 3. First start
Start "Sly 3: Honor Among Thieves" from the home screen. Log: `/data/homebrew/PPSA95473/logs/sly3.log`.
The PS5 app defaults PS3_VK_STENCIL=1, PS3_VK_STENCIL_TEXMASK=0, PS3RECOMP_VK_RPMERGE=0 and PS3RECOMP_VMX_NJ=1 (as Sly 2). Override in `env.txt`.
Sly 3 has only been run on the PC (Linux, llvmpipe; see work/SLY3_LIFT.md) up to the first rooftop; it has never run on a console.
Update later: copy only the new `eboot.bin`.
