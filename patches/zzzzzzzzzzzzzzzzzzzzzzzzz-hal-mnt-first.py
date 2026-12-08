#!/usr/bin/env python3
"""Give the hardware services the installed system's runtime, as before.

Tried putting the recovery's own folders first so the services would not taste
ColorOS 17's libc++. They died on the spot: `libdmabufheap.so` lives only in
`/mnt/system/system/lib64`, and taking it from there while taking libc++ from
Android 14 leaves it asking for `__libcpp_verbose_abort`, a symbol Android 14
never had. The linker refuses, exit status 1, three times, and the service is
left ended -- worse than the warning it was meant to remove.

So the folder comes first again, the way it was when the service last stood up
and stayed up. The cost is the known warning; the alternative was no service at
all.
"""

import pathlib
import re

PATH = pathlib.Path("devices-local/caihong.toml")

GOOD = 'libraries = ["/mnt/system/system/lib64", "/system/lib64", "/vendor/lib64", "/vendor/lib64/hw"]'
BAD = (
    'libraries = ["/system/lib64", "/vendor/lib64/hw", "/vendor/lib64", "/mnt/system/system/lib64"]',
    'libraries = ["/system/lib64", "/vendor/lib64/hw", "/vendor/lib64"]',
)

HAL = (
    'path = "/vendor/bin/hw/android.hardware.gatekeeper-service-qti"',
    'path = "/vendor/bin/hw/android.hardware.security.keymint-service-qti"',
    'path = "/vendor/bin/hw/android.hardware.boot-service.qti"',
)


def main() -> None:
    text = PATH.read_text()
    parts = re.split(r"(?m)^(\[\[service\]\]\n)", text)
    if len(parts) < 3:
        print("hal-mnt-first: no services")
        return
    changed = 0
    for i in range(1, len(parts), 2):
        body = parts[i + 1]
        if not any(body.startswith(name) for name in HAL):
            continue
        for bad in BAD:
            if bad in body:
                parts[i + 1] = body.replace(bad, GOOD, 1)
                changed += 1
                break
    if changed:
        PATH.write_text("".join(parts))
        print(f"hal-mnt-first: {changed} services restored")
    else:
        print("hal-mnt-first: already there")


if __name__ == "__main__":
    main()
