#!/usr/bin/env python3
"""Keep the top of every cluster at hand where the recovery has no thermal HAL.

The recovery runs no thermal manager and no charging loop: the kernel's default
policies are all the control there is. With the screen lit and the frames
written without pace, caihong sat near 95 °C and rebooted from the heat every
two minutes. The frames now keep their own pace; this caps what any cluster may
reach, which leaves headroom for the rest.

It goes first in the list, not last: a program that runs once is run where it
stands, and one after a program that never becomes what it says it will be is
never reached at all (see services.rs). Nothing here needs a partition or a
service, so there is nothing to wait for.
"""

import re
import sys

TOML = "devices-local/caihong.toml"

BLOCK = '''# 恢复环境里没有温控 HAL、也没有充电电流闭环，热量只有内核默认策略在管。
# UI 每帧整体重写曾让一核满速、95 ℃ 附近两分钟重启一次；帧已限速，这里再把
# 各 cluster 的最高频压到 1.2 GHz，留出温度余量（代价是 UI 稍慢）。
[[service]]
path = "/system/bin/sh"
args = ["-c", 'log=/skyward/cpu-heat.log; exec >>$log 2>&1; for p in /sys/devices/system/cpu/cpufreq/policy*; do cur=$(cat $p/scaling_max_freq 2>/dev/null); top=1200000; if [ -n "$cur" ] && [ "$cur" -gt "$top" ]; then echo $top > $p/scaling_max_freq; fi; echo "$p max=$(cat $p/scaling_max_freq 2>/dev/null)"; done; true']
libraries = ["/system/lib64"]
oneshot = true
user = "root"
groups = ["root"]
'''

src = open(TOML).read()

# Once it is there once, it stays where it is: the note that explains the
# order of the services is now below the oneshot that stops phoenix, and moving
# the cap to "the first [[service]]" would carry it above that one.
if src.count(BLOCK) == 1:
    print(f"{TOML}: the clusters are capped once, and stay where they are")
    sys.exit(0)

# Whether it was appended at the end by an earlier version of this patch or
# never written, there is to be exactly one, and it is to be the first.
src = re.sub(r"# 恢复环境里没有温控 HAL.*?^groups = \[\"root\"\]\n+", "", src, flags=re.S | re.M)
src = src.rstrip("\n") + "\n"

# Above the note that explains the order of the services, not inside it: the
# cap is the first thing run, and the note stays with the list it describes.
first = re.search(r"(?:^#[^\n]*\n)+(?=^\[\[service\]\]$)", src, flags=re.M) or re.search(r"^\[\[service\]\]$", src, flags=re.M)
if first is None:
    sys.exit(f"{TOML}: no services to put the cap before")

src = src[:first.start()] + BLOCK + "\n" + src[first.start():]

open(TOML, "w").write(src)
print(f"{TOML}: the clusters are capped first, where nothing can hold it up")
