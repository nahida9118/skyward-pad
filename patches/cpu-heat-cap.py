#!/usr/bin/env python3
"""Keep the top of every cluster at hand where the recovery has no thermal HAL.

The recovery runs no thermal manager and no charging loop: the kernel's default
policies are all the control there is. With the screen lit and the frames
written without pace, caihong sat near 95 °C and rebooted from the heat every
two minutes. The frames now keep their own pace; this caps what any cluster may
reach, which leaves headroom for the rest.
"""

import sys

TOML = "devices-local/caihong.toml"

MORE = '''
# 恢复环境里没有温控 HAL、也没有充电电流闭环，热量只有内核默认策略在管。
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
if "scaling_max_freq" in src:
    print(f"{TOML}: the clusters are already capped")
else:
    if not src.rstrip().endswith('groups = ["root", "system", "drmrpc"]'):
        sys.exit(f"{TOML}: expected the services to end with the credential service")
    open(TOML, "w").write(src.rstrip("\n") + "\n" + MORE)
    print(f"{TOML}: the clusters are capped where the recovery has no thermal HAL")
