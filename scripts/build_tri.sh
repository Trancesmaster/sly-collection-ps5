#!/bin/bash
# Build ps5-plume-triangle end to end: PS5 Payload SDK, zlib, PacBrew ports, Mesa RADV (libvulkan_radeon.ps5.a),
# libc.prx and the triangle test app (pkg/PPSA99901). Log: /root/SlyPS5/logs/tri_build.log
set -o pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get install -y -qq clang lld llvm gcc g++ xz-utils binutils clang-format clang-tidy >/dev/null 2>&1
# Ubuntu 24.04 ships Meson 1.3.2; PS5_Mesa needs >= 1.4.0. Use a newer Meson from pip in its own venv.
if [ ! -x /opt/meson-venv/bin/meson ]; then
  python3 -m venv /opt/meson-venv && /opt/meson-venv/bin/pip install -q "meson>=1.4,<2"
fi
# Only the meson command comes from the venv; python3 stays the system one (has mako, yaml, packaging, ply).
apt-get install -y -qq python3-packaging python3-ply python3-mako python3-yaml >/dev/null 2>&1
apt-get install -y -qq glslang-dev glslang-tools spirv-tools >/dev/null 2>&1   # host glslang: Linux test build translates guest shaders
ln -sfn /opt/meson-venv/bin/meson /usr/local/bin/meson
hash -r
meson --version; which python3
mkdir -p /root/SlyPS5/logs
cd /root/mp3build/tri
bash tools/doctor.sh
make -j"$(nproc)" 2>&1 | tee /root/SlyPS5/logs/tri_build.log | tail -60
echo "MAKE_EXIT=${PIPESTATUS[0]}"
ls -la pkg/PPSA99901 2>/dev/null
ls .deps/native 2>/dev/null
find . -name 'libvulkan_radeon.ps5.a' 2>/dev/null
