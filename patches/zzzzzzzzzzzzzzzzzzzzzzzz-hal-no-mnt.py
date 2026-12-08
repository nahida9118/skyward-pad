#!/usr/bin/env python3
"""Keep the hardware services out of the installed system's library folder.

`/mnt/system/system/lib64` holds ColorOS 17's libraries. The recovery runs an
Android 14 runtime, and the two do not mix: `libdmabufheap.so` there asks for
`__libcpp_verbose_abort`, which Android 14's libc++ never defined, and the
linker refuses the service outright -- or worse, binds late and fails at the
one call that matters, which is what a service that stops a minute in looks
like.

Ordering the folders could not fix that, because the problem is not which
folder answers first but that this folder answers at all. What the services
need beyond their own vendor folder -- `libqtigatekeeper.so` in `hw` -- is
carried by the recovery and the vendor; nothing has to come from the phone's
installed system.
"""

import pathlib
import re

PATH = pathlib.Path("devices-local/caihong.toml")

OLD = 'libraries = ["/system/lib64", "/vendor/lib64/hw", "/vendor/lib64", "/mnt/system/system/lib64"]'
NEW = 'libraries = ["/system/lib64", "/vendor/lib64/hw", "/vendor/lib64"]'
OLD2 = 'libraries = ["/mnt/system/system/lib64", "/system/lib64", "/vendor/lib64", "/vendor/lib64/hw"]'

HAL = (
    'path = "/vendor/bin/hw/android.hardware.gatekeeper-service-qti"',
    'path = "/vendor/bin/hw/android.hardware.security.keymint-service-qti"',
    'path = "/vendor/bin/hw/android.hardware.boot-service.qti"',
)


def main() -> None:
    text = PATH.read_text()
    parts = re.split(r"(?m)^(\[\[service\]\]\n)", text)
    if len(parts) < 3:
        print("hal-no-mnt: no services")
        return
    changed = 0
    for i in range(1, len(parts), 2):
        body = parts[i + 1]
        if any(body.startswith(name) for name in HAL) and (OLD in body or OLD2 in body):
            parts[i + 1] = body.replace(OLD, NEW, 1).replace(OLD2, NEW, 1)
            changed += 1
    if changed:
        PATH.write_text("".join(parts))
        print(f"hal-no-mnt: {changed} services trimmed")
    else:
        print("hal-no-mnt: already there")


if __name__ == "__main__":
    main()
