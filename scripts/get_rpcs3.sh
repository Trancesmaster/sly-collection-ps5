#!/bin/bash
# Download the latest official RPCS3 Linux AppImage (github.com/RPCS3/rpcs3-binaries-linux) into its own folder
# and extract it (no FUSE needed in WSL). Result: /opt/rpcs3/squashfs-root/AppRun
set -e
apt-get install -y -qq jq >/dev/null 2>&1
mkdir -p /opt/rpcs3 && cd /opt/rpcs3
if [ ! -x squashfs-root/AppRun ]; then
  json=$(curl -fsSL https://api.github.com/repos/RPCS3/rpcs3-binaries-linux/releases/latest)
  url=$(echo "$json" | jq -r '.assets[] | select(.name | test("linux64.*AppImage$|x86_64.*AppImage$")) | .browser_download_url' | head -1)
  name=$(basename "$url")
  echo "Release: $(echo "$json" | jq -r .tag_name)  asset: $name"
  curl -fsSL -o "$name" "$url"
  ls -la "$name"
  sha=$(echo "$json" | jq -r --arg n "$name" '.assets[] | select(.name==$n) | .digest // empty')
  echo "GitHub digest: ${sha:-none listed}"; echo "local sha256: $(sha256sum "$name" | cut -d' ' -f1)"
  chmod +x "$name"
  ./"$name" --appimage-extract >/dev/null
fi
QT_QPA_PLATFORM=offscreen squashfs-root/AppRun --help 2>&1 | head -40
