#!/bin/bash
# Clone ps5-plume-triangle to the path infamous-ps5's ps5cc expects ($HOME/mp3build/tri) and show how it fetches deps.
set -e
mkdir -p "$HOME/mp3build"
cd "$HOME/mp3build"
[ -d tri ] || git clone -q https://github.com/Nazky/ps5-plume-triangle.git tri
cd tri
git log --oneline -1
ls -a
echo "=== tooling"; ls tooling 2>/dev/null | head -50
echo "=== README setup lines"
grep -n -i -E 'deps|sdk|pacbrew|mesa|setup|install|bootstrap|make |cmake|\.sh' README* | head -60
echo "=== scripts mentioning .deps"
grep -rl --include='*.sh' --include='Makefile' --include='*.py' '\.deps' . 2>/dev/null | head -20
