#!/usr/bin/env python3
"""Let the phone's own programs read the installed system's libraries first.

The recovery's own /system/lib64 is what its few programs need, but it is not
what the programs from /vendor were built against: its libc++.so carries no
__libcpp_verbose_abort, which the installed system's libdmabufheap.so asks
for, so the linker stops on a symbol rather than on a missing file. The
installed system keeps the libraries of the same build in the root of its own
system partition, and on this phone that root is /mnt/system/system: /mnt/system
is the partition mounted, and /mnt/system/bin is a link to the recovery's own
/system/bin.

The installed system's folder comes first, as it does for a program the phone
itself runs, and the recovery's own stays after it for what only it has.
"""

import sys

CONFIG = "devices-local/caihong.toml"

NEW = 'libraries = ["/mnt/system/system/lib64", "/system/lib64", "/vendor/lib64"]'
# Every shape this line has had, so that the patch may run on any commit.
SHAPES = [
    'libraries = ["/system/lib64", "/vendor/lib64"]',
    'libraries = ["/system/lib64", "/mnt/system/lib64", "/vendor/lib64"]',
    'libraries = ["/system/lib64", "/mnt/system/system/lib64", "/vendor/lib64"]',
]

text = open(CONFIG).read()
for shape in SHAPES:
    text = text.replace(shape, NEW)
if NEW not in text:
    sys.exit(f"{CONFIG}: found none of the programs naming their own folders")
open(CONFIG, "w").write(text)
print(f"{CONFIG}: {text.count(NEW)} programs read the installed system's libraries first")
