#!/bin/bash
# Give the triangle test app its own title ID (PPSA99901 is used by another project on the console),
# rebuild it, and copy it to D:\SlyPS5\test-triangle\<ID>.
set -e
NEW=${1:-PPSA95471}
cd /root/mp3build/tri
python3 - "$NEW" <<'PY'
import json, sys
new = sys.argv[1]
p = "sce_sys/param.json"
d = json.load(open(p))
old = d["titleId"]
d["titleId"] = new
d["contentId"] = d["contentId"].replace(old, new)
for lang in d.get("localizedParameters", {}).values():
    if isinstance(lang, dict) and "titleName" in lang:
        lang["titleName"] = "SlyPS5 Triangle Test"
json.dump(d, open(p, "w"), indent=2)
print("titleId", old, "->", new, "| contentId", d["contentId"])
PY
rm -rf pkg/* dist/*
make TITLE_ID="$NEW" 2>&1 | tail -5
rm -rf /mnt/d/SlyPS5/test-triangle
mkdir -p /mnt/d/SlyPS5/test-triangle
cp -r "pkg/$NEW" /mnt/d/SlyPS5/test-triangle/
ls -R /mnt/d/SlyPS5/test-triangle
grep -E '"titleId"|"contentId"|titleName' "/mnt/d/SlyPS5/test-triangle/$NEW/sce_sys/param.json"
