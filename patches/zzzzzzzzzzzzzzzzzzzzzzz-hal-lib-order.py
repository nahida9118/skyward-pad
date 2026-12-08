#!/usr/bin/env python3
"""Let the hardware services find the recovery's runtime before the phone's.

The services were given `/mnt/system/system/lib64` first, the installed
system's own folder. That folder carries ColorOS 17's libraries, built
against a newer libc++: `libdmabufheap.so` asks for
`__libcpp_verbose_abort`, which the recovery's Android 14 libc++ does not
have. A service started that way runs, because binding is lazy, but the
libraries it resolves are of two Androids, and the symbol it needs at the
one call that matters may not be there.

So the recovery's own runtime comes first, the vendor's `hw` folder next --
where `libqtigatekeeper.so` lives -- then the vendor's, and the installed
system's last: only what the recovery does not carry falls through to it.
"""

import pathlib
import re

PATH = pathlib.Path("devices-local/caihong.toml")

OLD = 'libraries = ["/mnt/system/system/lib64", "/system/lib64", "/vendor/lib64", "/vendor/lib64/hw"]'
NEW = 'libraries = ["/system/lib64", "/vendor/lib64/hw", "/vendor/lib64", "/mnt/system/system/lib64"]'

HAL = (
    'path = "/vendor/bin/hw/android.hardware.gatekeeper-service-qti"',
    'path = "/vendor/bin/hw/android.hardware.security.keymint-service-qti"',
    'path = "/vendor/bin/hw/android.hardware.boot-service.qti"',
)


def main() -> None:
    text = PATH.read_text()
    parts = re.split(r"(?m)^(\[\[service\]\]\n)", text)
    if len(parts) < 3:
        print("hal-lib-order: no services")
        return
    changed = 0
    for i in range(1, len(parts), 2):
        body = parts[i + 1]
        if any(body.startswith(name) for name in HAL) and OLD in body:
            parts[i + 1] = body.replace(OLD, NEW, 1)
            changed += 1
    if changed:
        PATH.write_text("".join(parts))
        print(f"hal-lib-order: {changed} services reordered")
    else:
        print("hal-lib-order: already there")


if __name__ == "__main__":
    main()
