#!/bin/bash
# Download the official PS3 system software (PS3UPDAT.PUP) from Sony's PS3 update server, install it into the
# Ubuntu RPCS3 (dev_flash), and decrypt liblv2, libsysmodule and libsre for the ps3recomp LLE build.
# Output: /root/SlyPS5/games/fw/{liblv2,libsysmodule,libsre}.{sprx,prx}
set -e
FW=/root/SlyPS5/games/fw
mkdir -p "$FW" && cd "$FW"
if [ ! -f PS3UPDAT.PUP ]; then
  list=$(curl -fsSL http://fus01.ps3.update.playstation.net/update/ps3/list/us/ps3-updatelist.txt)
  echo "$list" | tr ';' '\n' | grep -E "CDN|SystemSoftwareVersion|ImageVersion" | head -5
  # The list has a PS3PATCH.PUP (incremental) and a PS3UPDAT.PUP (full image): take the full one.
  url=$(echo "$list" | tr ';' '\n' | grep '^CDN=' | grep 'PS3UPDAT.PUP' | head -1 | cut -d= -f2-)
  echo "URL: $url"
  curl -fSL -o PS3UPDAT.PUP "$url"
fi
ls -la PS3UPDAT.PUP; head -c 8 PS3UPDAT.PUP | xxd | head -1
[ "$(stat -c %s PS3UPDAT.PUP)" -gt 150000000 ] || { echo "PS3UPDAT.PUP too small (patch file?)"; rm -f PS3UPDAT.PUP; exit 1; }
export DISPLAY=${DISPLAY:-:0} QT_QPA_PLATFORM=xcb   # RPCS3's Wayland window crashes under WSLg; X11 works
DF=$HOME/.config/rpcs3/dev_flash
if [ ! -f "$DF/sys/external/liblv2.sprx" ]; then
  timeout 600 /opt/rpcs3/AppDir/AppRun --installfw "$FW/PS3UPDAT.PUP" 2>&1 | grep -i -E "firmware|install|error|fail" | tail -10 || true
fi
cat "$DF/vsh/etc/version.txt" 2>/dev/null | head -3
for m in liblv2 libsysmodule libsre; do
  cp -f "$DF/sys/external/$m.sprx" "$FW/"
  timeout 300 /opt/rpcs3/AppDir/AppRun --decrypt "$FW/$m.sprx" 2>&1 | grep -E "Decrypted|rror" || true
  [ -f "$FW/$m.elf" ] && mv -f "$FW/$m.elf" "$FW/$m.prx"
done
for f in "$FW"/*.sprx "$FW"/*.prx; do printf '%-20s %9s  ' "$(basename "$f")" "$(stat -c %s "$f")"; file -b "$f" | cut -c1-60; done
