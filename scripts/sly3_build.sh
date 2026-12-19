#!/bin/bash
# Sly 3 (The Sly Collection, USA BCUS98246, USRDIR/Sly3.self) on the inFamous 2 LLE port template, built as an
# x86-64 Linux executable: the Sly equivalent of infamous-ps5's tools/if1_build.sh. See scripts/sly3_patch_port.py
# for the numbers.
#   sly3_build.sh                 lift + compile, each rebuild.py step on its own; a step whose inputs (ELF,
#                                 firmware, toolkit, patched rebuild.py) did not change since it last succeeded
#                                 and whose output is there is skipped (port, compile and finish always run:
#                                 they are incremental)
#   FORCE=1 sly3_build.sh         rerun every step
#   sly3_build.sh [rebuild.py args]   pass straight to rebuild.py (e.g. --only compile)
#   SLY3_STEPS="port firmware ppu spu jobs" sly3_build.sh   only these steps (the PS5 build uses this)
# Logs: /root/SlyPS5/logs/sly3_<step>.log, timings in /root/SlyPS5/logs/sly3_times.txt
set -e
IF=/root/SlyPS5/infamous-ps5                  # infamous-ps5 checkout (IF_ROOT)
TK=/root/if2/ps3recomp-fork                   # patched ps3recomp fork (shared with infamous-ps5)
VENV=/root/if2/.venv                          # -> /opt/ps3recomp-venv
HERE=$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)
OUT=/root/sly3
SRC=$OUT/src
G=$OUT/infamous2                              # rebuild.py's fixed name for game/, fw/, vfs/
ELF=/root/SlyPS5/games/sly/elf/Sly3.elf
FW=/root/SlyPS5/games/fw
. "$(dirname "${BASH_SOURCE[0]:-$0}")/sly_ro_mount.sh"   # read-only bind mount of the owner's F: copy
DISC=$DISC_RO
LOGS=/root/SlyPS5/logs
# infamous2-recomp: infamous-ps5 pins a69a052, which upstream's history rewrite (2026-11-14, 61ad6ff) removed.
# e187792 is the newest commit whose main.cpp, after infamous-ps5's patchers, matches the line numbers of
# infamous-ps5's tools/main_guard_counts.patch exactly (scripts/sly3_find_base.sh) and whose toolkit features
# match the fork (no PS3_TB_SCALE, added the next commit).
PORT_COMMIT=${PORT_COMMIT:-e187792}
JOBS=${JOBS:-6}
mkdir -p $OUT $LOGS

[ -e $VENV ] || ln -sfn /opt/ps3recomp-venv $VENV
if [ ! -d "$SRC/.git" ]; then
    # Sly 1's checkout (committed state only; its working tree edits are not cloned) is a faster, identical source
    git clone -q /root/sly1/src "$SRC" 2>/dev/null || git clone -q https://github.com/erikomis/infamous2-recomp.git "$SRC"
fi
if [ "$(git -C "$SRC" rev-parse --short=7 HEAD)" != "$PORT_COMMIT" ]; then
    git -C "$SRC" checkout -q -f "$PORT_COMMIT"
fi
python3 $IF/tools/if2_patch_rebuild.py "$SRC/infamous2-lle/tools/rebuild.py" "$SRC/infamous2-lle/main.cpp"
python3 $HERE/sly3_patch_port.py "$SRC/infamous2-lle"
# Sly 3's runtime edits (libs/video of the shared fork; generic RSX behaviour + off-by-default diagnostics)
python3 $HERE/sly1_patch_toolkit.py "$TK"
python3 $HERE/sly2_vmx_nj.py "$TK"   # optional forced VSCR[NJ] (Sly 2 camera denormal sqrt idiom); off unless PS3RECOMP_VMX_NJ=1
python3 $HERE/sly2_prxfix.py "$TK"   # PRX table entries outside the image (shared fork, already applied: 0 edits)

# The game as the VFS root's PS3_GAME, without copying the 24 GB disc: PS3_GAME's top-level files are copied
# (small), its folders are symlinks into the owner's read-only copy, and USRDIR is a real folder of symlinks so
# the decrypted executables can sit next to the encrypted ones (nothing is ever written under /mnt/f).
if [ ! -f "$G/game/EBOOT.elf" ] || ! cmp -s "$ELF" "$G/game/EBOOT.elf" \
   || [ "$(readlink "$G/vfs/PS3_GAME/USRDIR/Sly3")" != "$DISC/USRDIR/Sly3" ]; then   # (re)link to the ro mount
    mkdir -p "$G/game" "$G/fw" "$G/vfs/PS3_GAME/USRDIR" "$G/vfs/dev_hdd0/game" \
             "$G/vfs/dev_hdd0/home/00000001/savedata" "$G/vfs/dev_hdd1"
    for f in "$DISC"/*; do
        n=$(basename "$f")
        if [ -d "$f" ]; then
            [ "$n" = USRDIR ] || ln -sfn "$f" "$G/vfs/PS3_GAME/$n"
        else
            cp -u "$f" "$G/vfs/PS3_GAME/"
        fi
    done
    for f in "$DISC"/USRDIR/*; do ln -sfn "$f" "$G/vfs/PS3_GAME/USRDIR/$(basename "$f")"; done
    # rebuild.py lifts <G>/game/EBOOT.elf; Sly3.elf is presented under that name (its PPU step's
    # out/EBOOT.*.json names follow from it). The game itself runs USRDIR/Sly3.self: the decrypted copy
    # sits beside it as Sly3.elf (and EBOOT.elf, the name rebuild.py's install.json points at).
    cp "$ELF" "$G/game/EBOOT.elf"
    cp "$ELF" "$G/vfs/PS3_GAME/USRDIR/Sly3.elf"
    ln -sfn Sly3.elf "$G/vfs/PS3_GAME/USRDIR/EBOOT.elf"
    for m in liblv2 libsysmodule libsre; do cp "$FW/$m.sprx" "$FW/$m.prx" "$G/fw/"; done
fi
[ -e "$OUT/.venv" ] || ln -sfn $VENV "$OUT/.venv"

export INFAMOUS2_ANY_HOST=1 INFAMOUS2_PREPARED=1
# Vulkan headers from infamous-ps5's deps (no libvulkan-dev here: the backend dlopens libvulkan.so.1);
# tools/compat holds the CommonCrypto/CommonDigest.h shim game_patches.cpp includes (as a standard include
# directory: rebuild.py splits INFAMOUS2_CMAKE_ARGS on spaces, so CMAKE_CXX_FLAGS can carry one flag only).
# -march: the toolkit's spu_helpers.h only compiles with SSSE3 (its cbd/chd/cwd/cdd *_pos_ref helpers are defined
# inside #if SPU_BYTES_SSSE3, which needs __SSSE3__, but used outside it), and plain x86-64 has none. infamous-ps5
# builds for the PS5's znver2 (tools/build_zen2.sh); x86-64-v3 is the same feature level (SSE4.1, AVX2, FMA, BMI2)
# without AMD-only extensions, so it also runs on this Intel host. SLY3_MARCH=<arch> to change.
MARCH=${SLY3_MARCH:-x86-64-v3}
export INFAMOUS2_CMAKE_ARGS=${INFAMOUS2_CMAKE_ARGS:-"-DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_FLAGS=-march=$MARCH -DCMAKE_CXX_FLAGS=-march=$MARCH -DCMAKE_CXX_STANDARD_INCLUDE_DIRECTORIES=$IF/tools/compat -DPS3RECOMP_RSX_VULKAN=ON -DPS3RECOMP_VULKAN_INCLUDE_DIR=$IF/deps/Vulkan-Headers/include"}
RB=("$VENV/bin/python" "$SRC/infamous2-lle/tools/rebuild.py" --out "$OUT" --toolkit "$TK" --venv "$VENV"
    --firmware "$G/fw" -j "$JOBS")

if [ $# -gt 0 ]; then
    exec "${RB[@]}" "$@"
fi

# One rebuild.py run per step: its own --only forces the step, so the skip decision is made here.
P=$OUT/infamous2-lle
STAMPS=$OUT/.sly3_stamps
mkdir -p $STAMPS
TKSIG=$(git -C "$TK" rev-parse HEAD)-$(git -C "$TK" status --porcelain | sha256sum | cut -c1-16)-$(sha256sum "$TK/.if2_patches_applied" | cut -c1-16)
key() {   # what a step is built from
    local s=$1 extra=
    case $s in
        firmware) extra=$(cat "$G/fw"/*.prx | sha256sum) ;;
        ppu|spu)  extra=$(sha256sum < "$G/game/EBOOT.elf") ;;
        jobs)     extra=$(sha256sum < "$G/game/EBOOT.elf")$(cat "$STAMPS/spu" 2>/dev/null) ;;
    esac
    echo "$s $TKSIG $(sha256sum < "$SRC/infamous2-lle/tools/rebuild.py") $extra" | sha256sum | cut -c1-32
}
probe() {
    case $1 in
        firmware) echo "$P/lle/libsre" ;;
        ppu)      echo "$P/recompiled/ppu_recomp.h" ;;
        spu)      echo "$P/spu/spu_workloads.c" ;;
        jobs)     echo "$P/spu" ;;
    esac
}
# SLY3_STEPS: which steps to run (default all). sly3_ps5_build.sh runs only the lift ("port firmware ppu spu
# jobs") and then compiles the same lifted tree for the PS5.
STEPS=${SLY3_STEPS:-port firmware ppu spu jobs compile finish}
echo "# $(date -Is) sly3_build.sh ($STEPS)" >> $LOGS/sly3_times.txt
for s in $STEPS; do
    k=$(key $s)
    case $s in
        firmware|ppu|spu|jobs)
            if [ -z "$FORCE" ] && [ "$(cat $STAMPS/$s 2>/dev/null)" = "$k" ] && [ -e "$(probe $s)" ]; then
                echo "== $s: up to date (FORCE=1 to rerun)"; continue
            fi ;;
    esac
    # a lift that changed makes the next ones stale
    case $s in firmware|ppu|spu) rm -f $STAMPS/jobs ;; esac
    echo "== $s ($(date +%T))"
    # sly3:barfix -- tagged edit of the generated func_001E4DC0 (letterbox bars at full width); idempotent, redone after any re-lift
    [ $s = compile ] && python3 $HERE/sly3_barfix.py "$P"
    [ $s = compile ] && python3 $HERE/sly3_trace.py "$P" && python3 $HERE/sly3_trace_fork.py
    t0=$(date +%s)
    set +e
    "${RB[@]}" --only $s > $LOGS/sly3_$s.log 2>&1
    rc=$?
    set -e
    dt=$(( $(date +%s) - t0 ))
    echo "$s rc=$rc ${dt}s" >> $LOGS/sly3_times.txt
    grep -E '^(WARN|ERROR|STEP-DONE)' $LOGS/sly3_$s.log | sed 's/^/   /'
    if [ $rc -ne 0 ]; then
        echo "== $s FAILED (rc=$rc, ${dt}s): $LOGS/sly3_$s.log"
        grep -E 'error:|Error|ERROR' $LOGS/sly3_$s.log | head -20
        exit $rc
    fi
    echo "   ($s: ${dt}s)"
    # stubs.cpp registers the Wws_Job policy module's code region under the image id build_spu_workloads.py
    # gave it (sly3_patch_port.py: WWSJOB_PM_IMAGE 5); stop if the numbering ever differs.
    if [ $s = spu ]; then
        pmid=$(grep -oE 'spu_begin_image\(([0-9]+)\); wwsjob_pm_at_003E0680' "$P/spu/spu_workloads.c" | grep -oE '[0-9]+' | head -1)
        want=$(grep -oE 'WWSJOB_PM_IMAGE [0-9]+' "$SRC/infamous2-lle/stubs.cpp" | grep -oE '[0-9]+$')
        if [ "$pmid" != "$want" ]; then
            echo "== spu: policy module image id is '$pmid' in spu_workloads.c, stubs.cpp says '$want'"; exit 1
        fi
        echo "   policy module wwsjob_pm_at_003E0680 = image $pmid"
    fi
    case $s in firmware|ppu|spu|jobs) echo "$k" > $STAMPS/$s ;; esac
done
echo "== done: $(ls -l $P/build/Infamous2Recomp 2>/dev/null)"
