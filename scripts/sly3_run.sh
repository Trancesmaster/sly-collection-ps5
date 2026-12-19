#!/bin/bash
# Short headless test run of the Linux Sly 3 build (log only). usage: sly3_run.sh [seconds, default 60]
# Writes only under /root/sly3/run (cwd: gamedata/) and the log to /root/SlyPS5/logs/sly3_run.log.
T=${1:-60}
. "$(dirname "${BASH_SOURCE[0]:-$0}")/sly_ro_mount.sh"   # game folders are links into a read-only mount
G=/root/sly3/infamous2
EXE=/root/sly3/infamous2-lle/build/Infamous2Recomp
mkdir -p /root/sly3/run && cd /root/sly3/run
export PS3_VFS_ROOT=$G/vfs PS3_HDD0_ROOT=$G/vfs/dev_hdd0 PS3_DEV_FLASH=/root/.config/rpcs3/dev_flash
export PS3_TITLE="Sly 3: Honor Among Thieves" PS3_LANG=en
export HEADLESS=1 PS3RECOMP_METAL_HEADLESS=1
# PC test runs are silent (set SLY_SOUND=1 to hear the game)
[ -n "${SLY_SOUND:-}" ] || export PS3_AUDIO_MUTE=1
export PS3_VK_STENCIL=${PS3_VK_STENCIL:-1} PS3_VK_STENCIL_TEXMASK=${PS3_VK_STENCIL_TEXMASK:-0}   # stencil-volume shadows (ghost boxes)
export PS3RECOMP_VMX_NJ=${PS3RECOMP_VMX_NJ:-1}   # Sly 3: PS3 VSCR[NJ] (denormals flush to zero), as Sly 2 needs; PS3RECOMP_VMX_NJ=0 to compare
export PS3RECOMP_VK_GUEST_PROGRAMS=${PS3RECOMP_VK_GUEST_PROGRAMS:-1}   # translate the game's shaders (needs host glslang-dev)
timeout -s KILL $T "$EXE" "$G/vfs/PS3_GAME/USRDIR/EBOOT.elf" > /root/SlyPS5/logs/sly3_run.log 2>&1
echo "rc=$? lines=$(wc -l < /root/SlyPS5/logs/sly3_run.log)"
