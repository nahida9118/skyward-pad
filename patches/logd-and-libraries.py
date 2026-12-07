#!/usr/bin/env python3
"""Let the bring-up go on when the installed system's library bundle will not
open, and start logd so the phone's own programs' logs are readable.

On caihong the vndk bundle is read through a loop device and mounting it fails
with EIO, which used to end bring_up before any of the configured services
started: the linux partition was never mounted and no key service was started.
The programs name the folders they need themselves, so the bundle is worth a
line in the kernel log, not the whole bring-up.
"""

import sys

MAIN = "crates/skyward/src/main.rs"
CONFIG = "devices-local/caihong.toml"

OLD = """    let libraries = secure::libraries()?;
    if let Some(dir) = &libraries {"""
NEW = """    // The bundle the installed system was built against may not open: its
    // payload is read through a loop device, and a phone that will not read it
    // there leaves every program below with only the folders it names itself.
    // What went wrong is said in the kernel log rather than ending the
    // bring-up before those programs start.
    let libraries = match secure::libraries() {
        Ok(libraries) => libraries,
        Err(e) => {
            skyward_sys::kmsg(&format!("the installed system's libraries not opened: {e:#}"))?;
            None
        }
    };
    if let Some(dir) = &libraries {"""

src = open(MAIN).read()
if NEW in src:
    print(f"{MAIN}: already tolerant")
else:
    if src.count(OLD) != 1:
        sys.exit(f"{MAIN}: expected exactly one match for the bring-up call")
    open(MAIN, "w").write(src.replace(OLD, NEW))
    print(f"{MAIN}: bundle failure no longer ends the bring-up")

text = open(CONFIG).read()
BLOCK = """[logd]
# 原厂 recovery 的 ramdisk 自带 libsysutils.so 与 libcap.so，但 logd 这条
# service 在 recovery 的 class 里根本没人拉，于是 logcat 永远 "logd not
# running"。这里的 libraries 留空表示不需要从已装系统里借库。
# 意义在于：qseecomd / KeyMint / Gatekeeper 这些 HAL 的报错走 liblog，
# 没有 logd 就只能看 kmsg 里 Skyward 自己说的话。
libraries = []

"""
# 认自己插过的块（那句中文注释只出现在这个块里），而不是认
# "[logd]\nlibraries"：注释挡在中间，那个判据永远不会命中，于是补丁跑
# 第二次就插出第二个 [logd]，构建卡在 duplicate key。
if "原厂 recovery 的 ramdisk 自带" in text:
    print(f"{CONFIG}: logd already on")
else:
    anchor = "[backup]\n"
    if text.count(anchor) != 1:
        sys.exit(f"{CONFIG}: expected one {anchor!r} section")
    open(CONFIG, "w").write(text.replace(anchor, BLOCK + anchor))
    print(f"{CONFIG}: logd on")
