#!/usr/bin/env python3
"""The gatekeeper HAL runs as the user the phone runs it as.

ColorOS starts it as system; this build started it as root. The secure world
is reached through smcinvoke, which carries the caller's user id, and a
gatekeeper that answers system may turn root away with its own generic
failure — which is what a call that should have been answered came back as.
The rest of this line is left as the phone's own init has it: system, and the
drmrpc group that owns the smcinvoke device.
"""

import pathlib

TOML = pathlib.Path("devices-local/caihong.toml")

OLD = '''ready_service = "android.hardware.gatekeeper.IGatekeeper/default"
user = "root"
groups = ["root", "system", "drmrpc"]'''

NEW = '''ready_service = "android.hardware.gatekeeper.IGatekeeper/default"
user = "system"
groups = ["system", "drmrpc"]'''


def main() -> None:
    text = TOML.read_text()
    if NEW in text:
        print("hal-as-system: already there")
        return
    if OLD not in text:
        print("hal-as-system: no anchor")
        return
    TOML.write_text(text.replace(OLD, NEW, 1))
    print("hal-as-system: applied")


if __name__ == "__main__":
    main()
