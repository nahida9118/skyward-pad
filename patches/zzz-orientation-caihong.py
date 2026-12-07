#!/usr/bin/env python3
"""Turn the pages the way the tablet is held.

The fork already holds the whole of it: `skyward-ui`'s `Rotation` and `Gravity`
with the turn animation, and `skyward`'s own Qualcomm SSC client, which asks
the sensor processor directly and needs no framework. All this phone was
missing is the settings that turn it on and the three programs that put the
sensor processor in reach:

  - the data processor is `offline`; this chip brings it up with remoteproc,
    not with the older `boot_adsp` loader the phone's init names, so a oneshot
    starts it and records where it got to in /skyward/adsp.log;
  - `pd-mapper` tells the sensor processor where its protection domain is, out
    of a copy of `adsps.jsn` the recovery makes in RAM;
  - `sscrpcd sensorspd` starts that domain, with a copy of its calibration.

`orientation::prepare` puts both copies in place once `[orientation]` names
them. A sensor that never comes up is told to the kernel log, because `logd`
is gone and a line on stderr goes nowhere.
"""

import pathlib
import sys

TOML = pathlib.Path("devices-local/caihong.toml")
SRC = pathlib.Path("crates/skyward/src/orientation.rs")

OLD_TOML = """
[partitions]
"""

NEW_TOML = """
# 自动旋转：SSC（高通传感器处理器）里的加速度计，直接走 QRTR + QMI，
# 不需要 sensor HAL、不需要 framework。fork 里 Rotation/Gravity/转动动画
# 齐备，这段只是把它打开。
#
# 只写和这台机器实测有关的三件事：
#   - 元数据是 adsps.jsn（/firmware/image 下实测存在，sensorspd 那份）；
#   - 校准在 persist 的 sensors 目录（/mnt/vendor/persist/sensors 实测存在），
#     prepare() 会先只读挂 persist、拷进 RAM，SSC 改注册表也改不到真身；
#   - 轴向三个开关先全关：传感器坐标默认已按"右、上"对齐，实际方向不对时
#     只改这三个 bool，逻辑一行不用动。
[orientation]
backend = "ssc"
firmware = "adsps.jsn"
calibration = { partition = "persist", path = "sensors" }

[partitions]
"""

ADSP = """
# ---------------------------------------------------------------------------
# 自动旋转的三块支撑，放在最后：任何一块失败都不该挡住前面的密钥服务。
#
# 1. ADSP：这台机器是 remoteproc 架构（remoteproc0 = 3000000.remoteproc-adsp，
#    启动时 offline），没有老的 /sys/kernel/boot_adsp/boot 节点。所以直接
#    echo start 到 state，固件目录先指到 /firmware/image（firmware_class.path
#    是内核加载 adsp.mdt 的地方）。也不用 [firmware] remoteproc：那个字段会让
#    skyward-pack 去改 stock init 里的 boot_adsp 两行并 ensure 它们存在，
#    而这机器根本没有那两行。
# 2. pd-mapper：读 jsn，回答"这个 PD 在哪"。它只看 /vendor/firmware_mnt，
#    所以把 prepare() 拷好的 RAM 副本 bind 进去。
# 3. sscrpcd sensorspd：把 sensors PD 拉起来，校准从 RAM 副本读。
# ---------------------------------------------------------------------------
[[service]]
path = "/system/bin/sh"
args = ["-c", 'log=/skyward/adsp.log; exec >>$log 2>&1; echo /firmware/image > /sys/module/firmware_class/parameters/path; d=""; for p in /sys/class/remoteproc/*; do case "$(cat $p/name 2>/dev/null)" in *adsp*) d=$p;; esac; done; echo "adsp at $d state=$(cat $d/state 2>/dev/null)"; [ -n "$d" ] && [ "$(cat $d/state 2>/dev/null)" = offline ] && echo start > $d/state; n=0; while [ $n -lt 30 ]; do s=$(cat $d/state 2>/dev/null); [ "$s" = running ] && break; n=$((n+1)); /system/bin/sleep 0.2; done; echo "adsp=$s after $n"; true']
libraries = ["/system/lib64"]
oneshot = true
user = "root"
groups = ["root"]

[[service]]
path = "/vendor/bin/pd-mapper"
mounts = [
    { source = "/skyward/run/sensor-firmware", target = "/vendor/firmware_mnt" },
    { source = "/skyward/run/sensor-firmware/image", target = "/vendor/firmware" },
]
libraries = ["/mnt/system/system/lib64", "/system/lib64", "/vendor/lib64"]
user = "root"
groups = ["root", "system"]

[[service]]
path = "/vendor/bin/sscrpcd"
args = ["sensorspd"]
mounts = [{ source = "/skyward/run/sensor-persist", target = "/mnt/vendor/persist" }]
environment = { ADSP_LIBRARY_PATH = "/vendor/lib/rfsa/adsp;/vendor/dsp;/vendor/firmware_mnt/image" }
libraries = ["/mnt/system/system/lib64", "/system/lib64", "/vendor/lib64"]
user = "root"
groups = ["root"]
"""

OLD_PRINT = """                eprintln!("orientation sensor: {error:#}; retry in 5 seconds");
"""
NEW_PRINT = """                // logd is not running in this recovery: a line on stderr
                // would go nowhere, and "did not turn" would read the same as
                // "no sensor".
                let _ = skyward_sys::kmsg(&format!("orientation sensor: {error:#}; retry in 5 seconds"));
"""


def once(path: pathlib.Path, old: str, new: str, what: str) -> None:
    text = path.read_text()
    if new in text:
        print(f"zzz-orientation-caihong: {what}: already there")
        return
    if text.count(old) != 1:
        sys.exit(f"zzz-orientation-caihong: {what}: {text.count(old)} matches in {path}")
    path.write_text(text.replace(old, new, 1))
    print(f"zzz-orientation-caihong: {what}: applied")


def main() -> None:
    once(TOML, OLD_TOML, NEW_TOML, "orientation")
    text = TOML.read_text()
    if "path = \"/vendor/bin/sscrpcd\"" not in text:
        if not text.endswith("\n"):
            text += "\n"
        TOML.write_text(text + ADSP)
        print("zzz-orientation-caihong: services: appended")
    else:
        print("zzz-orientation-caihong: services: already there")
    once(SRC, OLD_PRINT, NEW_PRINT, "sensor-kmsg")


if __name__ == "__main__":
    main()
