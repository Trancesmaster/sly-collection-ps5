#!/bin/bash
# Quick checks that the toolchain is usable before any game work.
R=/root/SlyPS5
ok(){ echo "[OK] $*"; }; bad(){ echo "[FAIL] $*"; FAIL=1; }
FAIL=0
for f in ps5_stat.c ps5_emutls.c ps5_relro_pad.c; do
  [ -f "$HOME/cdbuild/fw-clean/ps5/tools/$f" ] && ok "gta4-ps5 helper $f" || bad "missing gta4-ps5 helper $f"
done
SDK=$HOME/mp3build/tri/.deps/native/ps5-payload-sdk
[ -x "$SDK/bin/prospero-clang" ] && ok "prospero-clang" || bad "prospero-clang"
[ -x "$SDK/bin/prospero-lld" ] && ok "prospero-lld" || bad "prospero-lld"
[ -f "$HOME/mp3build/tri/.deps/native/radv-release/lib/libvulkan_radeon.ps5.a" ] && ok "RADV archive" || bad "RADV archive"
[ -x "$HOME/mp3build/tri/build/host/ps5-native-tool" ] && ok "ps5-native-tool (signer)" || bad "ps5-native-tool"
[ -d "$HOME/mp3build/tri/.deps/pacbrew/v0.40.2/sysroot/user/homebrew/lib/cmake/SDL2" ] && ok "PacBrew SDL2" || bad "PacBrew SDL2"
[ -f "$HOME/if2/ps5/prefix/lib/libglslang.a" ] && ok "PS5 glslang" || bad "PS5 glslang"

# Compile a C++ file for the PS5 through infamous-ps5's ps5cc wrapper.
T=$(mktemp -d)
cat > "$T/t.cpp" <<'EOF'
#include <vector>
#include <cstdio>
int main(){ std::vector<int> v{1,2,3}; std::printf("%d\n", (int)v.size()); return 0; }
EOF
if sh "$HOME/if2/ps5/ps5cc" -O2 -c "$T/t.cpp" -o "$T/t.o" 2>"$T/err"; then
  ok "ps5cc compiles C++ for the PS5 ($(file -b "$T/t.o" | cut -c1-40))"
else bad "ps5cc compile"; head -15 "$T/err"; fi
rm -rf "$T"

# ps3recomp lifter tools present and Python deps
cd "$R/infamous-ps5/ps3recomp-fork"
python3 -m venv /opt/ps3recomp-venv >/dev/null 2>&1 || true
/opt/ps3recomp-venv/bin/pip install -q -r requirements.txt && ok "ps3recomp Python requirements" || bad "ps3recomp requirements"
ls tools | head -30
echo "FAIL=$FAIL"
