#!/bin/bash
# One-off: infamous2-recomp's history was rewritten on 2026-11-14 (commit 61ad6ff "commit references after the
# history rewrite"), so infamous-ps5's pinned a69a052 no longer exists upstream. Find the post-rewrite commit
# equivalent to it: apply infamous-ps5's patchers (if2_patch_rebuild.py + if1_patch_port.py) to each candidate's
# main.cpp and dry-run tools/main_guard_counts.patch (which holds context lines + line numbers of that file);
# an exact match (no offset/fuzz) marks the same main.cpp.
SRC=/root/sly1/src
IF=/root/SlyPS5/infamous-ps5
T=/root/sly1/basetest
cd $SRC
for c in $(git log --format=%h --since=2026-11-01 --until=2026-12-05); do
  rm -rf $T; mkdir -p $T
  git archive $c infamous2-lle | tar -x -C $T
  P=$T/infamous2-lle
  python3 $IF/tools/if2_patch_rebuild.py $P/tools/rebuild.py $P/main.cpp >/dev/null 2>&1 || { echo "$c patch fail"; continue; }
  python3 $IF/tools/if1_patch_port.py $P >/dev/null 2>&1
  out=$(cd $P && patch --dry-run -p0 < $IF/tools/main_guard_counts.patch 2>&1 | tr '\n' ' ' | cut -c1-150)
  echo "$c $(git log -1 --format='%ad %s' --date=short $c | cut -c1-50) | $out"
done
rm -rf $T
