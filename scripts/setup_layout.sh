#!/bin/bash
# Recreate the folder layout infamous-ps5's PS5 scripts hard-code, then build glslang for the PS5.
#   $HOME/inFamous            -> /root/SlyPS5/infamous-ps5 (IF_ROOT)
#   $HOME/if2/ps3recomp-fork  -> the patched ps3recomp fork
#   $HOME/if2/ps5             -> compat header, ps5cc, ps5.cmake, glslang prefix
#   $HOME/cdbuild/fw-clean    -> elripalda/gta4-ps5 (ps5/tools/ps5_stat.c, ps5_emutls.c, ps5_relro_pad.c)
#   $IF_ROOT/deps             -> glslang 15.4.0, SPIRV-Tools v2025.3, SPIRV-Headers, Vulkan-Headers
set -e
S=/root/SlyPS5
IF=$S/infamous-ps5
ln -sfn "$IF" "$HOME/inFamous"
mkdir -p "$HOME/if2/ps5/compat" "$HOME/if2/ps5/prefix" "$HOME/cdbuild" "$IF/deps"
ln -sfn "$IF/ps3recomp-fork" "$HOME/if2/ps3recomp-fork"
[ -d "$HOME/cdbuild/fw-clean" ] || git clone -q https://github.com/elripalda/gta4-ps5.git "$HOME/cdbuild/fw-clean"
ls "$HOME/cdbuild/fw-clean/ps5/tools/" | grep -E 'ps5_stat|ps5_emutls|ps5_relro_pad' || echo "WARN: gta4-ps5 helpers not where ps5link.sh expects"

cd "$IF/deps"
[ -d glslang ]        || git clone -q --depth 1 -b 15.4.0   https://github.com/KhronosGroup/glslang.git
[ -d SPIRV-Tools ]    || git clone -q --depth 1 -b v2025.3  https://github.com/KhronosGroup/SPIRV-Tools.git
[ -d SPIRV-Headers ]  || git clone -q --depth 1             https://github.com/KhronosGroup/SPIRV-Headers.git
[ -d Vulkan-Headers ] || git clone -q --depth 1             https://github.com/KhronosGroup/Vulkan-Headers.git
ls

# compat header used by ps5cc
ls "$IF/tools/compat/ps5/ps5_compat.h"
bash "$IF/tools/ps5/build_glslang.sh"
echo LAYOUT_OK
