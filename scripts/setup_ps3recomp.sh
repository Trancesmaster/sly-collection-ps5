#!/bin/bash
# Clone the ps3recomp fork used by infamous-ps5, check out its base commit, apply its patch and added files.
set -e
cd /root/SlyPS5/infamous-ps5
if [ ! -d ps3recomp-fork ]; then
  git clone -q https://github.com/NoahBPeterson/ps3recomp.git ps3recomp-fork
fi
cd ps3recomp-fork
git checkout -q "$(cat ../toolkit/BASE_COMMIT.txt)"
if [ ! -f .toolkit_applied ]; then
  git apply ../toolkit/ps3recomp-fork.patch
  cp -r ../toolkit/added/. .
  touch .toolkit_applied
  echo PATCH_OK
fi
git log --oneline -1
ls
