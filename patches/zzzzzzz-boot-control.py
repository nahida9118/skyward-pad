#!/usr/bin/env python3
"""Start the phone's boot control, so the boot slot can be read.

The settings pages ask the phone's hardware directory which A/B slot is
running, and in this recovery nothing answers: "android.hardware.boot.
IBootControl/default is not running". ColorOS 17 carries the AIDL build of it —
`/vendor/bin/hw/android.hardware.boot-service.qti`, with
`android.hardware.boot-V1-ndk.so` — not the `@1.2-service` the older phones in
this repository use.

It goes last, and it is not waited on: a boot control that cannot start must
not hold up the keys or the sensor processor, and it registers within moments
of running when it can start at all.
"""

import pathlib
import sys

TOML = pathlib.Path("devices-local/caihong.toml")

OLD = """[[service]]
path = "/vendor/bin/sscrpcd"
args = ["sensorspd"]
mounts = [{ source = "/skyward/run/sensor-persist", target = "/mnt/vendor/persist" }]
environment = { ADSP_LIBRARY_PATH = "/vendor/lib/rfsa/adsp;/vendor/dsp;/vendor/firmware_mnt/image" }
libraries = ["/mnt/system/system/lib64", "/system/lib64", "/vendor/lib64"]
user = "root"
groups = ["root"]
"""

NEW = """[[service]]
path = "/vendor/bin/sscrpcd"
args = ["sensorspd"]
mounts = [{ source = "/skyward/run/sensor-persist", target = "/mnt/vendor/persist" }]
environment = { ADSP_LIBRARY_PATH = "/vendor/lib/rfsa/adsp;/vendor/dsp;/vendor/firmware_mnt/image" }
libraries = ["/mnt/system/system/lib64", "/system/lib64", "/vendor/lib64"]
user = "root"
groups = ["root"]

# 启动槽位：设置页问硬件目录"现在跑的是哪个 A/B 槽"，恢复环境里没人应答。
# ColorOS 17 带的是 AIDL 版（不是 sheng 的 boot@1.2-service）：
# 二进制 android.hardware.boot-service.qti，接口库 android.hardware.boot-V1-ndk.so。
# 它不是 oneshot，注册完就常驻；放最后且不写 ready_service——起不来也不该
# 把前面的密钥和传感器服务拖住（一条等不到就绪会阻塞 20 秒）。
[[service]]
path = "/vendor/bin/hw/android.hardware.boot-service.qti"
libraries = ["/mnt/system/system/lib64", "/system/lib64", "/vendor/lib64"]
user = "root"
groups = ["root", "system"]
"""


def main() -> None:
    text = TOML.read_text()
    if "android.hardware.boot-service.qti" in text:
        print("zzzzzzz-boot-control: already there")
        return
    if text.count(OLD) != 1:
        sys.exit(f"zzzzzzz-boot-control: {text.count(OLD)} matches in {TOML}")
    TOML.write_text(text.replace(OLD, NEW, 1))
    print("zzzzzzz-boot-control: applied")


if __name__ == "__main__":
    main()
