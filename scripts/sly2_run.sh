#!/bin/bash
# Short headless test run of the Linux Sly 2 build (log only). usage: sly2_run.sh [seconds, default 60]
# Writes only under /root/sly2/run (cwd: gamedata/) and the log to /root/SlyPS5/logs/sly2_run.log.
T=${1:-60}
. "$(dirname "${BASH_SOURCE[0]:-$0}")/sly_ro_mount.sh"   # game folders are links into a read-only mount
G=/root/sly2/infamous2
EXE=/root/sly2/infamous2-lle/build/Infamous2Recomp
mkdir -p /root/sly2/run && cd /root/sly2/run
export PS3_VFS_ROOT=$G/vfs PS3_HDD0_ROOT=$G/vfs/dev_hdd0 PS3_DEV_FLASH=/root/.config/rpcs3/dev_flash
export PS3_TITLE="Sly 2: Band of Thieves" PS3_LANG=en
export HEADLESS=1 PS3RECOMP_METAL_HEADLESS=1
# PC test runs are silent (set SLY_SOUND=1 to hear the game)
[ -n "${SLY_SOUND:-}" ] || export PS3_AUDIO_MUTE=1
export PS3_VK_STENCIL=${PS3_VK_STENCIL:-1} PS3_VK_STENCIL_TEXMASK=${PS3_VK_STENCIL_TEXMASK:-0}   # stencil-volume shadows (ghost boxes)
export PS3RECOMP_VMX_NJ=${PS3RECOMP_VMX_NJ:-1}   # Sly 2 camera: PS3 VSCR[NJ] (denormals flush to zero); without it the camera goes NaN near the hub door
export PS3RECOMP_VK_GUEST_PROGRAMS=${PS3RECOMP_VK_GUEST_PROGRAMS:-1}   # translate the game's shaders (needs host glslang-dev)
timeout -s KILL $T "$EXE" "$G/vfs/PS3_GAME/USRDIR/EBOOT.elf" > /root/SlyPS5/logs/sly2_run.log 2>&1
echo "rc=$? lines=$(wc -l < /root/SlyPS5/logs/sly2_run.log)"
