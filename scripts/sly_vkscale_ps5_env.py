#!/usr/bin/env python3
# One-off helper: adds env_default("PS3RECOMP_VK_SCALE", "1.5") to the three slyN_patch_ps5.py generators (idempotent).
import sys, os
here = os.path.dirname(os.path.abspath(__file__))
anchors = {
    "1": 'env_default("PS3RECOMP_VK_RPMERGE", "0"); }\')',
    "2": 'env_default("PS3RECOMP_VMX_NJ", "1"); }\')',
    "3": 'env_default("PS3RECOMP_VMX_NJ", "1"); }\')',
}
for g, old in anchors.items():
    p = os.path.join(here, "sly%s_patch_ps5.py" % g)
    t = open(p, newline="").read()
    if "PS3RECOMP_VK_SCALE" in t:
        print(p, "already"); continue
    assert t.count(old) == 1, (p, t.count(old))
    body = old[:-len(" }')")]          # env_default(...);
    new = (body + "\\n'\n"
           "         '        /* vkscale -- higher internal render resolution (sly_vkscale.py): 1.5 = 1920x1080 targets, 1 = the old 1280x720,\\n'\n"
           "         '         * 2 = 2560x1440. PS3RECOMP_VK_SCALE=<1..3> in env.txt overrides it (no rebuild). */\\n'\n"
           "         '        env_default(\"PS3RECOMP_VK_SCALE\", \"1.5\"); }')")
    t = t.replace(old, new)
    open(p, "w", newline="").write(t)
    print(p, "ok")
