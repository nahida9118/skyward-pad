#!/usr/bin/env python3
"""Point the logd borrow at where this phone actually keeps the installed
system's programs.

/mnt/system/bin is a link to the recovery's own /system/bin, so the installed
system's logd is at /mnt/system/system/bin/logd, and the libraries it links
against are in /mnt/system/system/lib64.
"""

import sys

MAIN = "crates/skyward/src/main.rs"

OLD_LOGD = 'const INSTALLED_LOGD: &str = "/mnt/system/bin/logd";'
NEW_LOGD = 'const INSTALLED_LOGD: &str = "/mnt/system/system/bin/logd";'
OLD_LIBS = 'const INSTALLED_LIBRARIES: [&str; 2] = ["/mnt/system/lib64", "/mnt/system_ext/lib64"];'
NEW_LIBS = 'const INSTALLED_LIBRARIES: [&str; 2] = ["/mnt/system/system/lib64", "/mnt/system_ext/lib64"];'

src = open(MAIN).read()
if NEW_LOGD in src and NEW_LIBS in src:
    print(f"{MAIN}: logd already borrowed from /mnt/system/system")
else:
    if src.count(OLD_LOGD) != 1 and NEW_LOGD not in src:
        sys.exit(f"{MAIN}: expected exactly one INSTALLED_LOGD")
    if src.count(OLD_LIBS) != 1 and NEW_LIBS not in src:
        sys.exit(f"{MAIN}: expected exactly one INSTALLED_LIBRARIES")
    src = src.replace(OLD_LOGD, NEW_LOGD).replace(OLD_LIBS, NEW_LIBS)
    open(MAIN, "w").write(src)
    print(f"{MAIN}: logd borrowed from /mnt/system/system")
