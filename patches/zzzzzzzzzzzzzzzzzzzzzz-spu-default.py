#!/usr/bin/env python3
"""Let the credential service use the secure world the way the phone does.

`vendor.gatekeeper.disable_spu` was taken from a Xiaomi port: it is that
platform's way of keeping the credential service off its own secure
processing unit. This phone's credential was enrolled by ColorOS, and the
secure world answers `verify` with -1 -- it does not recognise the handle the
phone stored. A handle kept by one secure world is not found by the other, so
the switch goes and the service uses whatever the phone's own build defaults
to.
"""

import pathlib

TOML = pathlib.Path("devices-local/caihong.toml")

OLD = 'properties = { "vendor.gatekeeper.disable_spu" = "true", "skyward.directory.sdk" = "37" }'
NEW = 'properties = { "skyward.directory.sdk" = "37" }'


def main() -> None:
    text = TOML.read_text()
    if NEW in text:
        print("spu-default: already there")
    elif OLD in text:
        TOML.write_text(text.replace(OLD, NEW, 1))
        print("spu-default: applied")
    else:
        # A tree the patches already ran on says this another way, and a later
        # patch puts the switch back to what the phone's own build says.
        print("spu-default: set elsewhere, left as it is")


if __name__ == "__main__":
    main()
