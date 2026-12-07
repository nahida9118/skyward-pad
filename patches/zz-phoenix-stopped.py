#!/usr/bin/env python3
"""Stop phoenix before it decides the recovery has hung.

ColorOS ships two halves of a reliability watchdog: `oplus_bsp_dfr_phoenix`
in the kernel and `/system/bin/phoenix_recovery` in userspace.  When it
decides the recovery is not answering it hard-resets the phone, after
writing `bootonce-bootloader` into misc.  Measured on caihong: a reset every
few minutes, no heat, and an empty pstore, because a hard reset leaves the
kernel no room to write one.

Skyward is not Android's recovery and does not answer the way phoenix
expects, so the earliest oneshot stops it.  Measured with the service
stopped by hand, uptime ran past 240 s for the first time.

The line left in /skyward/phoenix.log says whether the stop took.
"""

import pathlib
import sys

PATH = pathlib.Path("devices-local/caihong.toml")

ANCHOR = "# 恢复环境里没有温控 HAL、也没有充电电流闭环，热量只有内核默认策略在管。\n"

ADDED = """# ColorOS 的 phoenix（oplus_bsp_dfr_phoenix + /system/bin/phoenix_recovery）判定
# recovery 卡死时会把整机硬复位，复位前先往 misc 写 bootonce-bootloader：真机实测
# 每隔几分钟就复位一次、不发热、pstore 一片空白（硬复位来不及写）。skyward 不接
# phoenix 那套应答，所以在最早的 oneshot 里就把它停掉——手工停下后 uptime 首次
# 越过 240 秒没有复位。
[[service]]
path = "/system/bin/sh"
args = ["-c", 'setprop ctl.stop phoenix_recovery; echo "phoenix_recovery=$(getprop init.svc.phoenix_recovery) pid=$(pidof phoenix_recovery)" > /skyward/phoenix.log; true']
libraries = ["/system/lib64"]
oneshot = true
user = "root"
groups = ["root"]

"""


def main() -> None:
    text = PATH.read_text()
    if ADDED in text:
        print("zz-phoenix-stopped: already there")
        return
    if ANCHOR not in text:
        sys.exit(f"zz-phoenix-stopped: no anchor in {PATH}")
    PATH.write_text(text.replace(ANCHOR, ADDED + ANCHOR, 1))
    print("zz-phoenix-stopped: applied")


if __name__ == "__main__":
    main()
