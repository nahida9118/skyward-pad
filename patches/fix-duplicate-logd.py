#!/usr/bin/env python3
"""Keep exactly one [logd] section in the device configuration.

The first version of patches/logd-and-libraries.py inserted its block without
recognising the block it had inserted before, so running it twice left two,
and the build stopped at "duplicate key". This runs first and always leaves
one, in the same place and the same text, so it changes nothing once the file
is right.
"""

import sys

CONFIG = "devices-local/caihong.toml"

BLOCK = """[logd]
# 原厂 recovery 的 ramdisk 自带 libsysutils.so 与 libcap.so，但 logd 这条
# service 在 recovery 的 class 里根本没人拉，于是 logcat 永远 "logd not
# running"。这里的 libraries 留空表示不需要从已装系统里借库。
# 意义在于：qseecomd / KeyMint / Gatekeeper 这些 HAL 的报错走 liblog，
# 没有 logd 就只能看 kmsg 里 Skyward 自己说的话。
libraries = []

"""

text = open(CONFIG).read()
# This device's configuration keeps no logd at all: the recovery logs to its
# own file and the kernel log, and taking the installed system's over cost
# five seconds of the first frame. The note that says so is enough.
if "# [logd] —— 整段删掉" in text:
    print(f"{CONFIG}: the recovery takes no logd, so there is none to keep one of")
    sys.exit(0)
count = text.count(BLOCK)
body = text.replace(BLOCK, "")
anchor = "[backup]\n"
if body.count(anchor) != 1:
    sys.exit(f"{CONFIG}: expected one {anchor!r} section")
fixed = body.replace(anchor, BLOCK + anchor)
if fixed != text:
    open(CONFIG, "w").write(fixed)
    print(f"{CONFIG}: {count} copies of the [logd] block left as one")
else:
    print(f"{CONFIG}: one [logd] block already")
