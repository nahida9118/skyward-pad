#!/usr/bin/env python3
"""Let the phone's own programs find the libraries the installed system's
/vendor was built against.

The recovery's own /system/lib64 is what its few programs need, and the vndk
bundle that would hold the rest does not open on caihong. The installed
system's /system/lib64 is mounted read-only at /mnt/system by then and holds
the same libraries, so the programs that come from /vendor take their folders
from there as well.
"""

import sys

CONFIG = "devices-local/caihong.toml"

OLD = 'libraries = ["/system/lib64", "/vendor/lib64"]'
NEW = 'libraries = ["/system/lib64", "/mnt/system/lib64", "/vendor/lib64"]'

text = open(CONFIG).read()
if "/mnt/system/lib64" in text:
    print(f"{CONFIG}: the installed system's libraries already named")
else:
    count = text.count(OLD)
    if count == 0:
        sys.exit(f"{CONFIG}: found none of the programs naming their own folders")
    open(CONFIG, "w").write(text.replace(OLD, NEW))
    print(f"{CONFIG}: {count} programs also read /mnt/system/lib64")
