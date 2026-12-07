#!/usr/bin/env python3
"""Build the fastboot gadget here, and start the system's fastbootd on it.

init's rule for "fastboot" gives the port to the gadget only once
`sys.usb.ffs.ready` is 1, and its rule for "none" has just cleared that.
adbd writes the property after its descriptors; the system's fastbootd is
newer than this init and writes one of its own. So the property stays 0,
the rule never runs, and the port stays at none.

The gadget is built as for files beside adb: the port off, the functions
out, fastbootd's function in, fastbootd started, the port given to the
controller once the kernel has made the function's two endpoints.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward-sys/src/usb.rs")

OLD_SET = """    if config == "mtp,adb" {
        return files_beside_adb(timeout);
    }
    set_prop("sys.usb.config", config)?;
"""

NEW_SET = """    if config == "mtp,adb" {
        return files_beside_adb(timeout);
    }
    if config == "fastboot" {
        return fastboot_beside_init(timeout);
    }
    set_prop("sys.usb.config", config)?;
"""

OLD_DOC = "/// Ask init for `config` and wait until it is in place."

NEW_DOC = """/// Build the gadget for fastboot and hand it to the controller, leaving
/// init's rule for it aside: that rule waits for the property adbd writes
/// once its descriptors are in, "none" has just cleared it, and the system's
/// fastbootd may write one of its own instead.
fn fastboot_beside_init(timeout: Duration) -> Result<()> {
    let controller = prop("sys.usb.controller").filter(|name| !name.is_empty()).context("the phone names no USB controller")?;
    take_off()?;
    for slot in ["f1", "f2"] {
        let _ = fs::remove_file(format!("{CONFIG}/{slot}"));
    }
    fs::write(format!("{GADGET}/idProduct"), "0x4ee0").with_context(|| format!("tell the computer which phone this is at {GADGET}/idProduct"))?;
    fs::write(format!("{CONFIG}/strings/0x409/configuration"), "fastboot").with_context(|| format!("name the configuration at {CONFIG}"))?;
    symlink(format!("{GADGET}/functions/ffs.fastboot"), format!("{CONFIG}/f1"))
        .with_context(|| format!("put ffs.fastboot at {CONFIG}/f1"))?;
    set_prop("sys.usb.config", "fastboot")?;
    set_prop("ctl.start", "fastbootd")?;
    // fastbootd writes the descriptors of its function first; the kernel
    // makes its two endpoints only then, and takes the gadget only with them.
    let start = Instant::now();
    loop {
        if ["ep1", "ep2"].iter().all(|ep| fs::metadata(format!("/dev/usb-ffs/fastboot/{ep}")).is_ok()) {
            break;
        }
        let state = prop("init.svc.fastbootd").unwrap_or_default();
        ensure!(start.elapsed() < timeout, "fastbootd wrote no descriptors in {} ms, its service is {state}", timeout.as_millis());
        thread::sleep(Duration::from_millis(10));
    }
    fs::write(format!("{GADGET}/UDC"), &controller).with_context(|| format!("give the port to {controller}"))?;
    set_prop("sys.usb.state", "fastboot")?;
    Ok(())
}

/// Ask init for `config` and wait until it is in place."""


def once(old: str, new: str, what: str) -> None:
    text = PATH.read_text()
    if new in text:
        print(f"zzzzzzzzzzzz-fastboot-gadget: {what}: already there")
        return
    if text.count(old) != 1:
        sys.exit(f"zzzzzzzzzzzz-fastboot-gadget: {what}: {text.count(old)} matches in {PATH}")
    PATH.write_text(text.replace(old, new, 1))
    print(f"zzzzzzzzzzzz-fastboot-gadget: {what}: applied")


def main() -> None:
    once(OLD_SET, NEW_SET, "set")
    once(OLD_DOC, NEW_DOC, "gadget")


if __name__ == "__main__":
    main()
