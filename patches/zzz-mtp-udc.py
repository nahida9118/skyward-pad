#!/usr/bin/env python3
"""Take the gadget off the controller only where it is on one.

`switch("mtp,adb")` goes through `none` first, and the rule init runs for
`none` already writes "none" into the gadget's UDC. Writing it a second time
answers ENODEV — the kernel takes "none" only from a gadget that is bound —
and the first frame after that says so: "take the port off
/config/usb_gadget/g1: No such device (os error 19)".

So the gadget is read first, and left alone when it is off already.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward-sys/src/usb.rs")

OLD = """/// Build the gadget for files beside adb and hand it to the controller, as
"""

NEW = """/// Take the gadget off the controller, where it is on one: the kernel takes
/// "none" only from a gadget that is bound, and the rule init runs for "none"
/// has taken this one off already by the time the port is built again.
fn take_off() -> Result<()> {
    let bound = fs::read_to_string(format!("{GADGET}/UDC")).unwrap_or_default();
    if bound.trim().is_empty() {
        return Ok(());
    }
    fs::write(format!("{GADGET}/UDC"), "none").with_context(|| format!("take the port off {GADGET}"))
}

/// Build the gadget for files beside adb and hand it to the controller, as
"""

OLD_WRITE = """    fs::write(format!("{GADGET}/UDC"), "none").with_context(|| format!("take the port off {GADGET}"))?;
"""

NEW_WRITE = """    take_off()?;
"""


def replace_once(old: str, new: str, what: str) -> None:
    text = PATH.read_text()
    if new in text:
        print(f"zzz-mtp-udc: {what}: already there")
        return
    if old in text:
        PATH.write_text(text.replace(old, new, 1))
        print(f"zzz-mtp-udc: {what}: applied")
        return
    sys.exit(f"zzz-mtp-udc: {what}: neither text found in {PATH}")


def main() -> None:
    replace_once(OLD, NEW, "helper")
    replace_once(OLD_WRITE, NEW_WRITE, "unbind")


if __name__ == "__main__":
    main()
