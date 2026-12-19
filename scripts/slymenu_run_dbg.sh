#!/bin/bash
# Diagnostic variant of slymenu_run.sh: same run, plus the toolkit's guest-thread dump every 10 s
# (PS3_THREAD_DUMP), flip counters (GCM_FLIPCOUNT), the in-flight syscall registers (PS3_TDUMP_REGS) and a
# half-size frame dump every 5 s into /root/slymenu/run/frames/f.NNN.ppm (PS3RECOMP_VK_DUMP*).
# Extra VAR=value arguments after the seconds are exported (e.g. PAD_AUTOPRESS=1).
# usage: slymenu_run_dbg.sh [seconds, default 60] [VAR=value ...]   log: /root/SlyPS5/logs/slymenu_run.log
T=${1:-60}; shift
for kv in "$@"; do export "$kv"; done
rm -rf /root/slymenu/run/frames; mkdir -p /root/slymenu/run/frames
export PS3_THREAD_DUMP=${PS3_THREAD_DUMP:-10} GCM_FLIPCOUNT=1 PS3_TDUMP_REGS=${PS3_TDUMP_REGS:-1}
export PS3RECOMP_VK_DUMP=${PS3RECOMP_VK_DUMP:-/root/slymenu/run/frames/f} PS3RECOMP_VK_DUMP_EVERY=${PS3RECOMP_VK_DUMP_EVERY:-5}
bash "$(dirname "${BASH_SOURCE[0]:-$0}")/slymenu_run.sh" "$T"
ls /root/slymenu/run/frames | head -30
