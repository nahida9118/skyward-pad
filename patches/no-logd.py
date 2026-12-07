#!/usr/bin/env python3
"""The recovery stops taking over the installed system's logd.

On caihong the `[logd]` block made `start_logd` copy the installed system's
logd and five of its libraries into the recovery, put that system's
`libc++.so` in `/system/lib64` (the SIGBUS-and-9008 hazard we already know),
start it, and then wait five seconds for `logd.ready` that never came: the
program exits at once every time init starts it.  Measured on the phone, that
was 5.07 s of the 30.9 s before the first frame, and its crash loop pushed
the boot's own kernel log out of the ring.

Skyward's own lines go to `/skyward/run/recovery.log` and `/dev/kmsg`, so
nothing of the recovery depends on logd.  What is lost is what the phone's
HALs write through liblog.

The wait in the code is cut to 1.5 s as well, so a device whose
configuration still asks for logd waits a moment rather than five seconds.
"""

import pathlib
import sys

TOML = pathlib.Path("devices-local/caihong.toml")
MAIN = pathlib.Path("crates/skyward/src/main.rs")

OLD_HEADER = """# [logd] —— 有意留空。
# 已解包原厂 recovery_a 的 ramdisk（760 条目 / 解压 69 MB）核对：
# system/lib64/libsysutils.so、system/lib64/libcap.so 两个库原厂 ramdisk 自带，
# 且 init.rc 里 service logd 是 class core，由原厂 init 自行拉起。本机如果照抄
# 小米的 [logd]，start_logd() 会去 /mnt/system/system/lib64 拷文件，路径不存在时
# logd 反而起不来（只写 kmsg，不抛错），日志会丢。
"""

NEW_HEADER = """# [logd] —— 整段删掉，不接管安装系统的 logd。
# 真机实测：start_logd() 把 /mnt/system/system/lib64 的 logd 与 5 个库搬进
# recovery 后，ctl.start logd 起不来，wait_prop("logd.ready") 空等 5.07 秒；
# logd 还被 init 反复重启（exit 1 三次），把启动期的 dmesg 全刷掉。搬运还会
# 把安装系统的 libc++.so 放进 /system/lib64，这是 SIGBUS（→9008）的隐患。
# skyward 自己说的话走 /skyward/run/recovery.log 与 /dev/kmsg，不依赖 logd；
# 代价是 qseecomd / KeyMint / Gatekeeper 走 liblog 的报错看不到了。
"""

OLD_BLOCK = """
[logd]
# 原厂 recovery 的 ramdisk 自带 libsysutils.so 与 libcap.so，但 logd 这条
# service 在 recovery 的 class 里根本没人拉，于是 logcat 永远 "logd not
# running"。这里的 libraries 留空表示不需要从已装系统里借库。
# 意义在于：qseecomd / KeyMint / Gatekeeper 这些 HAL 的报错走 liblog，
# 没有 logd 就只能看 kmsg 里 Skyward 自己说的话。
libraries = []
"""

OLD_WAIT = "const LOGD_READY: std::time::Duration = std::time::Duration::from_secs(5);\n"
NEW_WAIT = "const LOGD_READY: std::time::Duration = std::time::Duration::from_millis(1500);\n"


def swap(path: pathlib.Path, old: str, new: str, what: str) -> None:
    text = path.read_text()
    if old in text:
        path.write_text(text.replace(old, new, 1))
        print(f"no-logd: {what}: applied")
        return
    if new and new in text:
        print(f"no-logd: {what}: already there")
        return
    if not new and old not in text:
        print(f"no-logd: {what}: already gone")
        return
    sys.exit(f"no-logd: {what}: neither text found in {path}")


def main() -> None:
    swap(TOML, OLD_HEADER, NEW_HEADER, "logd note")
    swap(TOML, OLD_BLOCK, "", "logd block")
    swap(MAIN, OLD_WAIT, NEW_WAIT, "logd ready timeout")


if __name__ == "__main__":
    main()
