#!/bin/bash
# Review: remount the game read-only from its current source, force a full rebuild, rerun 60 s, summarise.
set -u
S="$(dirname "$0")"
L=/root/SlyPS5/logs
if mountpoint -q /mnt/sly_ro/PS3_GAME; then umount /mnt/sly_ro/PS3_GAME; fi
. "$S/sly_ro_mount.sh"
echo "== mount: $(findmnt -no SOURCE,OPTIONS /mnt/sly_ro/PS3_GAME)"
FORCE=1 bash "$S/sly1_build.sh" > $L/sly1_verify_build.log 2>&1; echo "== build exit $?"
grep -E "policy module|error:|FAILED" $L/sly1_verify_build.log | tail -5
ls -la /root/sly1/infamous2-lle/build/Infamous2Recomp
bash "$S/sly1_run.sh" 60 > /dev/null 2>&1
R=$L/sly1_run.log
echo "== run lines: $(wc -l < $R)"
echo "== unresolved NID lines: $(grep -ci 'unresolved\|unimplemented nid\|missing nid' $R)"
echo "== spurs event-port sends: $(grep -c 'event_port_send\|EventPortSend' $R)"
echo "== files opened:"; grep -oE 'open[^"]*"[^"]+"' $R | grep -oE '"[^"]+"' | sort -u | head -20
echo "== EROFS/write errors: $(grep -ci 'read-only file system\|EROFS' $R)"
tail -5 $R
