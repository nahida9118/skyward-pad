#!/usr/bin/env python3
"""Let the phone's own programs read the installed system's libraries.

The recovery's own /system/lib64 is what its few programs need, and the vndk
bundle that would hold the rest does not open on caihong: the kernel's loop
worker is refused the file it must read (avc denied { use } ... tclass=fd), so
every filesystem tried on it fails with EIO. The installed system keeps the
same libraries in its own /system/lib64, which is what the programs from
/vendor were built against anyway.

Where that /system is, on this phone: /mnt/system is the system partition
mounted, and inside it the build's own root is /mnt/system/system, so
/mnt/system/bin is a link to the recovery's /system/bin while the installed
system's programs are under /mnt/system/system/bin.
"""

import sys

CONFIG = "devices-local/caihong.toml"

OLD = 'libraries = ["/system/lib64", "/vendor/lib64"]'
OLDER = 'libraries = ["/system/lib64", "/mnt/system/lib64", "/vendor/lib64"]'
NEW = 'libraries = ["/system/lib64", "/mnt/system/system/lib64", "/vendor/lib64"]'

text = open(CONFIG).read()
changed = 0
for pattern in (OLDER, OLD):
    changed += text.count(pattern)
    text = text.replace(pattern, NEW)
if changed == 0 and NEW not in text:
    sys.exit(f"{CONFIG}: found none of the programs naming their own folders")
open(CONFIG, "w").write(text)
print(f"{CONFIG}: {text.count(NEW)} programs read the installed system's /mnt/system/system/lib64")
