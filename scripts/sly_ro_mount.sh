#!/bin/bash
# Source this: makes a READ-ONLY bind mount of the owner's Sly Collection PS3_GAME folder at $DISC_RO.
# The VFS symlinks point here instead of /mnt/f, so nothing the build or the game does can write to F:.
# WSL forgets mounts on restart, so the build and run scripts call this every time.
# Game copy on I: (preferred), falling back to the original copy on F:.
DISC_SRC="/mnt/i/[PS3]/Sly Collection, The (USA) (En,Fr,Es)/PS3_GAME"
[ -f "$DISC_SRC/PARAM.SFO" ] || DISC_SRC="/mnt/f/PS3/PS3/GAMES/Sly Collection, The (USA) (En,Fr,Es)/Sly Collection, The (USA) (En,Fr,Es)/PS3_GAME"
DISC_RO=/mnt/sly_ro/PS3_GAME
if ! mountpoint -q "$DISC_RO"; then
    mkdir -p "$DISC_RO"
    mount --bind "$DISC_SRC" "$DISC_RO"
    mount -o remount,bind,ro "$DISC_RO"
fi
if touch "$DISC_RO/.rw_test" 2>/dev/null; then
    rm -f "$DISC_RO/.rw_test"; echo "ERROR: $DISC_RO is writable" >&2; exit 1
fi
