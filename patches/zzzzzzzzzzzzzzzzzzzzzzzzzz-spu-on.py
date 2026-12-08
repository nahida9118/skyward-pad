#!/usr/bin/env python3
"""Let the gatekeeper service try the secure element, not only the TEE.

`vendor.gatekeeper.disable_spu` is true on this phone out of the box, so the
service never looks at the secure element. If the credential was enrolled
while the element was in use, its key is there and the TEE has nothing that
recognises it -- which is exactly what a refusal with -1 looks like from out
here: the same answer a wrong password gets.

Leaving the property alone was not a test of this: it is already true from the
installed system, so the service kept doing what it does. Setting it to false
before the service starts is the test.
"""

import pathlib

PATH = pathlib.Path("devices-local/caihong.toml")

VARIANTS = (
    ('properties = { "skyward.directory.sdk" = "37" }',
     'properties = { "skyward.directory.sdk" = "37", "vendor.gatekeeper.disable_spu" = "false" }'),
    ('properties = { "vendor.gatekeeper.disable_spu" = "true", "skyward.directory.sdk" = "37" }',
     'properties = { "skyward.directory.sdk" = "37", "vendor.gatekeeper.disable_spu" = "false" }'),
)


def main() -> None:
    text = PATH.read_text()
    if '"vendor.gatekeeper.disable_spu" = "false"' in text:
        print("spu-on: already there")
        return
    for old, new in VARIANTS:
        if old in text:
            PATH.write_text(text.replace(old, new, 1))
            print("spu-on: applied")
            return
    print("spu-on: no anchor, left as it is")


if __name__ == "__main__":
    main()
