#!/bin/bash
# The Sly Collection menu for the PS5 (etaHEN homebrew app PPSA95474), the way infamous-ps5 builds its single-game test apps
# (PPSA95460-62): tools/ps5/build_if2.sh (configure + compile with ps5cc / ps5.cmake, link with ps5link.sh)
# then tools/ps5/package_if2.sh (sign eboot.bin, sce_module/libc.prx, sce_sys/param.json + icon0.png, README.txt).
#   1. lift     slymenu_build.sh with SLYMENU_STEPS="port firmware ppu spu jobs" (the same lifted tree as the Linux build;
#               steps whose inputs did not change are skipped)
#   2. glue     slymenu_patch_ps5.py: Sly's ps5_app.c / ps5link.sh / ps5_shims.c from infamous-ps5's, in /root/slymenu/ps5
#   3. build    CMake + Ninja into /root/slymenu/ps5/build-slymenu with the PS5 toolchain in /root/if2/ps5
#   4. package  /mnt/d/SlyPS5/PPSA95474 (D:\SlyPS5\PPSA95474). NO game data goes there: see work/PS5_INSTALL_SLYMENU.md
# Run as root in WSL:  wsl -d Ubuntu-24.04 -u root --exec bash "/mnt/i/Ps3/scripts/slymenu_ps5_build.sh"
#   RECONFIGURE=1   rerun CMake          JOBS=n (max 6)          SKIP_LIFT=1   use the lifted tree as it is
#   PS5_EMBED_EBOOT=1   build the decrypted EBOOT.elf into eboot.bin (infamous-ps5's old way; off: the user copies it)
# Logs: /root/SlyPS5/logs/slymenu_ps5_{build,lift,cfg,compile,package}.log
set -eo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)
IF=/root/SlyPS5/infamous-ps5                 # infamous-ps5 checkout (= ~/inFamous)
TK=/root/if2/ps3recomp-fork
P=/root/if2/ps5                              # PS5 toolchain glue: ps5cc, ps5.cmake, compat/, prefix/ (PS5 glslang)
TRI=/root/mp3build/tri                       # PS5 Payload SDK, PacBrew, RADV, ps5-native-tool, libc.prx
SLY=/root/slymenu
PORT=$SLY/infamous2-lle
GLUE=$SLY/ps5
B=$GLUE/build-slymenu                           # the name matters: ps5link.sh maps *build-slymenu* to game dir "slymenu"
TITLE_ID=PPSA95474
TITLE_NAME="The Sly Collection"
CONTENT_TAG=SLYMENURECOMPPS5                 # 16 characters
OUT=/mnt/d/SlyPS5/$TITLE_ID
LOGS=/root/SlyPS5/logs
JOBS=${JOBS:-6}; [ "$JOBS" -gt 6 ] && JOBS=6
case $TITLE_ID in PPSA99901|PPSA95463|PPSA95470|PPSA95471|PPSA95472|PPSA95473) echo "$TITLE_ID belongs to another app on the owner's PS5 (99901 other project, 95463 inFAMOUS launcher, 95470-95473 Sly 1/2/triangle/Sly 3)" >&2; exit 1;; esac
ELF_SRC=/root/SlyPS5/games/sly/elf/EBOOT.elf   # the decrypted program the lift was made from
mkdir -p $LOGS $GLUE
exec > >(tee $LOGS/slymenu_ps5_build.log) 2>&1
echo "== slymenu_ps5_build.sh $(date -Is) (-j $JOBS)"
t00=$(date +%s)

# 1. lift (slymenu_build.sh's steps, nothing duplicated here)
if [ -z "$SKIP_LIFT" ]; then
    echo "== lift ($(date +%T))"
    SLYMENU_STEPS="port firmware ppu spu jobs" JOBS=$JOBS bash "$HERE/slymenu_build.sh" > $LOGS/slymenu_ps5_lift.log 2>&1 \
        || { tail -30 $LOGS/slymenu_ps5_lift.log; echo "== lift FAILED: $LOGS/slymenu_ps5_lift.log"; exit 1; }
    grep -E '^== ' $LOGS/slymenu_ps5_lift.log | sed 's/^/   /'
fi
[ -f $PORT/recompiled/ppu_recomp.h ] && [ -f $PORT/spu/spu_workloads.c ] || { echo "no lifted tree in $PORT" >&2; exit 1; }

# slymenu:exitspawn2 -- the generated import stub calls slymenu_exitspawn2 -> slymenu_launch_hook (ps5_app.c); idempotent
python3 "$HERE/slymenu_exitfix.py" $PORT

# 2. toolchain files as build_if2.sh copies them, then Sly's glue
echo "== glue"
cp $IF/tools/ps5/ps5cc $P/ps5cc; chmod +x $P/ps5cc
cp $IF/tools/ps5/ps5.cmake $P/ps5.cmake
mkdir -p $P/compat && cp $IF/tools/compat/ps5/ps5_compat.h $P/compat/
python3 "$HERE/slymenu_patch_ps5.py" $IF $GLUE
# build_if2.sh runs the toolkit patcher too (tagged edits: a no-op when the fork already has them all)
python3 $IF/tools/if2_patch_toolkit.py $TK > $LOGS/slymenu_ps5_toolkit.log 2>&1 \
    || { cat $LOGS/slymenu_ps5_toolkit.log; exit 1; }
echo "   toolkit patcher: ok ($(grep -vc already $LOGS/slymenu_ps5_toolkit.log || true) new edits; none expected)"
python3 "$HERE/sly_vkscale.py" $TK        # PS3RECOMP_VK_SCALE render scale (shared fork; 0 edits when already applied)
# The Sly Collection menu: optional forced VSCR[NJ] in the VMX helpers (off unless PS3RECOMP_VMX_NJ=1; ps5_app.c defaults it on for The Sly Collection menu)
python3 "$HERE/sly2_vmx_nj.py" $TK
python3 "$HERE/sly2_prxfix.py" $TK        # PRX table entries outside the image (shared fork; 0 edits when already applied)
# (ps5cc is infamous-ps5's /bin/sh script; its line 2 is bash-only, so every compile prints a harmless
#  "ps5cc: 2: Bad substitution" -- the same happens in infamous-ps5's own build)

# 3. configure + compile (build_if2.sh's CMake line; the CommonCrypto shim is infamous-ps5's tools/compat, which
#    build_if2.sh expects at ~/if2/compat)
export PKG_CONFIG_LIBDIR=/nonexistent
if [ ! -f $B/build.ninja ] || [ -n "$RECONFIGURE" ]; then
    echo "== configure ($(date +%T))"
    cmake -S $PORT -B $B -G Ninja \
        -DCMAKE_TOOLCHAIN_FILE=$P/ps5.cmake -DCMAKE_BUILD_TYPE=Release \
        -DPS3RECOMP_DIR=$TK -DPython3_EXECUTABLE=/usr/bin/python3 \
        -DPS3RECOMP_RSX_VULKAN=ON -DPS3RECOMP_VULKAN_INCLUDE_DIR=$IF/deps/Vulkan-Headers/include \
        -Dglslang_DIR=$P/prefix/lib/cmake/glslang \
        -DSDL2_DIR=$TRI/.deps/pacbrew/v0.40.2/sysroot/user/homebrew/lib/cmake/SDL2 \
        "-DCMAKE_CXX_FLAGS=-I$IF/tools/compat $PS5_EXTRA_CFLAGS" "-DCMAKE_C_FLAGS=$PS5_EXTRA_CFLAGS" \
        "-DCMAKE_CXX_LINK_EXECUTABLE=$GLUE/ps5link.sh <TARGET> <OBJECTS> <LINK_LIBRARIES>" \
        > $LOGS/slymenu_ps5_cfg.log 2>&1 || { tail -40 $LOGS/slymenu_ps5_cfg.log; exit 1; }
fi
grep -E "SDL2|Vulkan|Shaders|glslang|backend" $LOGS/slymenu_ps5_cfg.log | head -10 | sed 's/^/   /' || true
# ps5_app.c / ps5_shims.c are compiled by ps5link.sh, which ninja does not track: always relink (relink_if2.sh does this)
rm -f $B/Infamous2Recomp $B/Infamous2Recomp.eboot.elf
echo "== compile + link ($(date +%T))"
t0=$(date +%s)
set +e
cmake --build $B -j $JOBS -- -k 0 > $LOGS/slymenu_ps5_compile.log 2>&1
rc=$?
set -e
echo "   compile rc=$rc, $(( $(date +%s) - t0 ))s, failed objects: $(grep -c '^FAILED' $LOGS/slymenu_ps5_compile.log || true)"
grep -h 'error:' $LOGS/slymenu_ps5_compile.log | sed -E 's/^[^ ]+ //' | sort | uniq -c | sort -rn | head -25 || true
grep -E '^FAILED|undefined symbol' $LOGS/slymenu_ps5_compile.log | head -15 || true
grep -E '^==> \[ps5 link\]' $LOGS/slymenu_ps5_compile.log | sed 's/^/   /' || true
ELF=$B/Infamous2Recomp.eboot.elf
[ $rc -eq 0 ] && [ -f $ELF ] || { echo "== build FAILED: $LOGS/slymenu_ps5_compile.log"; exit 1; }

# 4. package (package_if2.sh's steps)
echo "== package -> $OUT ($(date +%T))"
{
. "$HERE/sly_ro_mount.sh"          # the game's ICON0.PNG for the dashboard icon (read only)
tool=$TRI/build/host/ps5-native-tool
stage=$GLUE/pkg/$TITLE_ID
rm -rf "$stage"
mkdir -p "$stage/sce_sys" "$stage/sce_module" "$stage/logs" "$stage/cache"
"$tool" self --sign --in "$ELF" --out "$stage/eboot.bin" --magic 0x1D3D154F
cp $TRI/runtime/libc.prx "$stage/sce_module/libc.prx"
# the three games' signed programs (each game's own build: scripts/sly{1,2,3}_ps5_build.sh -> D:\SlyPS5\PPSA95470|72|73\eboot.bin), started by the
# menu with sceSystemServiceLoadExec("/app0/sly<N>.bin") (scripts/slymenu_patch_ps5.py, slymenu_gameroot.py). They must be builds made with
# slymenu_gameroot.py (the game finds its app folder through /app0/logs/slymenu_root.txt); checked by looking for the marker string.
for g in "1 PPSA95470" "2 PPSA95472" "3 PPSA95473"; do
    set -- $g
    src=/mnt/d/SlyPS5/$2/eboot.bin
    [ -f "$src" ] || { echo "no $src: build the game first (sly$1_ps5_build.sh)" >&2; exit 1; }
    [ "$(head -c 4 "$src" | xxd -p)" = 4f153d1d ] || { echo "$src is not a signed eboot.bin" >&2; exit 1; }
    "$tool" self --inspect --file "$src" | grep -q 'integrity: valid' || { echo "$src: integrity not valid" >&2; exit 1; }
    cp "$src" "$stage/sly$1.bin"
    echo "   sly$1.bin <- $src ($(stat -c %s "$src") B, sha256 $(sha256sum "$src" | cut -c1-64))"
done
cat > "$stage/sce_sys/param.json" <<EOF
{
  "ageLevel": { "default": 0 },
  "applicationCategoryType": 0,
  "applicationDrmType": "free",
  "attribute": 0,
  "attribute2": 0,
  "attribute3": 262208,
  "conceptId": "${TITLE_ID:4}",
  "contentBadgeType": 1,
  "contentId": "UP9000-${TITLE_ID}_00-${CONTENT_TAG}",
  "contentVersion": "01.000.000",
  "downloadDataSize": 256,
  "gameIntent": { "permittedIntents": [ { "intentType": "launchActivity" } ] },
  "localizedParameters": {
    "defaultLanguage": "en-US",
    "en-US": { "titleName": "${TITLE_NAME}" }
  },
  "masterVersion": "01.00",
  "pubtools": { "creationDate": "$(date -u +%Y-%m-%d) 00:00:00", "loudnessSnd0": "-28.00", "toolVersion": "2.00" },
  "requiredSystemSoftwareVersion": "0x0000000000000000",
  "sdkVersion": "0x0000000000000000",
  "titleId": "${TITLE_ID}",
  "versionFileUri": ""
}
EOF
python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$stage/sce_sys/param.json"
# The Sly Collection menu's own icon (USRDIR/System/SlyCollection/icon0.png) if the scaler can read it, else the disc's ICON0.PNG
python3 "$HERE/sly1_make_icon.py" "$DISC_RO/USRDIR/System/SlyCollection/icon0.png" "$stage/sce_sys/icon0.png" 512   || python3 "$HERE/sly1_make_icon.py" "$DISC_RO/ICON0.PNG" "$stage/sce_sys/icon0.png" 512
python3 - "$stage/README.txt" "$TITLE_NAME" "$TITLE_ID" "$IF/tools/ps5/README-app.txt" <<'PYEOF'
import sys
out, name, tid, tmpl = sys.argv[1:5]
t = open(tmpl).read()
t = t.replace("@TITLE@", name).replace("@TITLEID@", tid)
t = t.replace("@SOURCE@", "The Sly Collection, USA disc BCUS98246: copy it yourself, see below")
t = t.replace("@LOGPAD@", " " * (26 - len("slymenu"))).replace("@LOG@", "slymenu")
t = t.replace("@FIRSTRUN@",
    "  - game/ is NOT included: copy PS3_GAME (the menu's part: Image.zip, System/, Audio/) from your own copy to\n"
    "    game/PS3_GAME/, and your decrypted EBOOT.elf to game/PS3_GAME/USRDIR/EBOOT.elf\n"
    "    (work/PS5_INSTALL_SLYMENU.md in the build notes has the exact list).")
t = t.replace("@GAPS@", "  - The Sly Collection menu is a first PS5 build: never run on a console before. inFAMOUS-specific notes above\n"
              "    (lighting, ambient occlusion, frame generation tuning) do not apply to it.")
open(out, "w", newline="\r\n").write(t)
PYEOF
"$tool" self --inspect --file "$stage/eboot.bin" | tail -3
# The app folder holds only the app (no game/ data): replace the previous build's app files, keep anything the
# user added (game/, env.txt) if the folder is ever reused as a staging copy.
mkdir -p "$OUT"
# backup of the previous signed eboot.bin (D:\SlyPS5\PPSA95474_backup\eboot.<time>.bin) before it is replaced
if [ -f "$OUT/eboot.bin" ]; then mkdir -p /mnt/d/SlyPS5/PPSA95474_backup && cp -f "$OUT/eboot.bin" "/mnt/d/SlyPS5/PPSA95474_backup/eboot.$(date +%Y%m%d_%H%M%S).bin"; fi
rm -rf "$OUT/sce_sys" "$OUT/sce_module" "$OUT/eboot.bin" "$OUT/README.txt" "$OUT"/sly[123].bin
cp -r "$stage/." "$OUT/"
} 2>&1 | tee $LOGS/slymenu_ps5_package.log | sed 's/^/   /'   # set -e + pipefail: a failed step stops the build
# the decrypted program for the PS5's game folder (outside I:, not in the app folder): D:\SlyPS5\SlyMenu\EBOOT.elf
mkdir -p /mnt/d/SlyPS5/SlyMenu && cp -f $ELF_SRC /mnt/d/SlyPS5/SlyMenu/EBOOT.elf
echo "   decrypted EBOOT.elf -> D:\SlyPS5\SlyMenu\EBOOT.elf (sha256 $(sha256sum /mnt/d/SlyPS5/SlyMenu/EBOOT.elf | cut -c1-64))"
echo "== $OUT"
find "$OUT" -printf '   %10s  %P\n' | sort -k2
echo "== done in $(( $(date +%s) - t00 ))s: eboot.elf $(stat -c %s $ELF) B, eboot.bin $(stat -c %s $OUT/eboot.bin) B"
