#!/usr/bin/env python3
"""Give the phone's hardware services the folder their own libraries sit in.

The credential service ended at once, three times, and the log said why only
when it was run by hand: `library "libqtigatekeeper.so" not found`. Qualcomm
keeps a HAL's implementation libraries in `hw` beside the vendor libraries,
and Android finds them through the vendor's linker configuration -- a
recovery carries none, so the folder has to be named. The maintained phones
name it in their device files, `/vendor/lib64/hw` beside `/vendor/lib64`.
"""

import pathlib
import re

PATH = pathlib.Path("devices-local/caihong.toml")

OLD = 'libraries = ["/mnt/system/system/lib64", "/system/lib64", "/vendor/lib64"]'
NEW = 'libraries = ["/mnt/system/system/lib64", "/system/lib64", "/vendor/lib64", "/vendor/lib64/hw"]'

HAL = (
    'path = "/vendor/bin/hw/android.hardware.gatekeeper-service-qti"',
    'path = "/vendor/bin/hw/android.hardware.security.keymint-service-qti"',
    'path = "/vendor/bin/hw/android.hardware.boot-service.qti"',
)


def main() -> None:
    text = PATH.read_text()
    parts = re.split(r"(?m)^(\[\[service\]\]\n)", text)
    if len(parts) < 3:
        print("hal-hw-libs: no services")
        return
    changed = 0
    for i in range(1, len(parts), 2):
        body = parts[i + 1]
        if any(body.startswith(name) for name in HAL) and OLD in body:
            parts[i + 1] = body.replace(OLD, NEW, 1)
            changed += 1
    if changed:
        PATH.write_text("".join(parts))
        print(f"hal-hw-libs: {changed} services given hw")
    else:
        print("hal-hw-libs: already there")


if __name__ == "__main__":
    main()
