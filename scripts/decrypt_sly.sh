#!/bin/bash
# Copy the Sly Collection's four encrypted programs from the owner's game folder (read-only) into the WSL work
# folder and decrypt them with RPCS3 --decrypt. Output: /root/SlyPS5/games/sly/elf/*.elf
# Game files stay inside WSL; nothing is written back to F:.
set -e
SRC="/mnt/f/PS3/PS3/GAMES/Sly Collection, The (USA) (En,Fr,Es)/Sly Collection, The (USA) (En,Fr,Es)/PS3_GAME/USRDIR"
OUT=/root/SlyPS5/games/sly/elf
mkdir -p "$OUT"
for f in EBOOT.BIN Sly1.self Sly2.self Sly3.self; do cp -f "$SRC/$f" "$OUT/"; done
cd "$OUT"
export DISPLAY=${DISPLAY:-:0}
# --decrypt takes one path per option; extra positional paths are ignored, so run it once per file.
for f in EBOOT.BIN Sly1.self Sly2.self Sly3.self; do
  timeout 300 /opt/rpcs3/AppDir/AppRun --decrypt "$OUT/$f" 2>&1 \
    | grep -E "Decrypt|decrypt|klic|rror|fail" || true
done
echo "== results"
for f in "$OUT"/*; do
  printf '%-14s %10s bytes  ' "$(basename "$f")" "$(stat -c %s "$f")"
  file -b "$f" | cut -c1-90
done
