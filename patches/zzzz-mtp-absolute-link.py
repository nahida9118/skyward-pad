#!/usr/bin/env python3
"""Link the USB functions by absolute path, because a relative one is not read
as relative to the link.

configfs resolves the target of a symlink itself, from the writing process's
working directory, not from the directory the link is made in. The recovery
writes these links from `/`, so
`../../../../usb_gadget/g1/functions/ffs.mtp` named
`/usb_gadget/g1/functions/ffs.mtp`, which is nothing:

    the port did not take file transfer: put ffs.mtp at f1: No such file or
    directory (os error 2)

The function itself was there all along — `functions/ffs.mtp` had been made by
the phone's init, beside `ffs.adb` and `ffs.fastboot`. So the target is written
out in full.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward-sys/src/usb.rs")

OLD = """        symlink(format!("../../../../usb_gadget/g1/functions/{function}"), &at)"""
NEW = """        symlink(format!("{GADGET}/functions/{function}"), &at)"""


def main() -> None:
    text = PATH.read_text()
    if NEW in text:
        print("zzzz-mtp-absolute-link: already there")
        return
    if OLD not in text:
        sys.exit(f"zzzz-mtp-absolute-link: neither text found in {PATH}")
    PATH.write_text(text.replace(OLD, NEW, 1))
    print("zzzz-mtp-absolute-link: applied")


if __name__ == "__main__":
    main()
