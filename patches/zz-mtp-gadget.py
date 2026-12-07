#!/usr/bin/env python3
"""Build the gadget for files beside adb, because init.rc has no rule for it.

Asking init for `sys.usb.config=mtp,adb` left the port at `none` for the whole
five-second timeout, and adb went with it: ColorOS's recovery init.rc has
triggers for `none`, `adb`, `sideload` and `fastboot`, and none for `mtp`.
The gadget, the `ffs.mtp` function and `/dev/usb-ffs/mtp` are all there; only
the four writes and two links that join them were missing.

So `set("mtp,adb")` now does what the init.rc rule for `adb` does, with the
files function beside it: stop adbd, take the gadget off the controller, link
`ffs.mtp` and `ffs.adb` as the two functions of the one configuration, start
adbd again, wait until both have written their descriptors, and hand the
gadget to the controller.

`switch` also puts adb back when the configuration it was asked for cannot be
built, so a port never again ends at `none`.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward-sys/src/usb.rs")

OLD_IMPORTS = """use crate::{prop, set_prop, wait_prop};
use anyhow::{ensure, Result};
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread;
use std::time::{Duration, Instant};
"""

NEW_IMPORTS = """use crate::{prop, set_prop, wait_prop};
use anyhow::{ensure, Context, Result};
use std::fs;
use std::os::unix::fs::symlink;
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread;
use std::time::{Duration, Instant};
"""

OLD_SET = """/// Ask init for `config` and wait until it is in place. Going to "none"
/// also waits for adbd to be gone, so its function is free.
pub fn set(config: &str, timeout: Duration) -> Result<()> {
    set_prop("sys.usb.config", config)?;
"""

NEW_SET = """/// Where the recovery's init built the phone's USB gadget, and the one
/// configuration it has.
const GADGET: &str = "/config/usb_gadget/g1";
const CONFIG: &str = "/config/usb_gadget/g1/configs/b.1";
/// What the computer is told the phone is with files beside adb, as Android's
/// own recovery tells it.
const ID_MTP_ADB: &str = "0x4ee2";

/// Build the gadget for files beside adb and hand it to the controller, as
/// the phone's init.rc does for the configurations it has rules for: the one
/// this phone ships has no rule for `mtp,adb`, so the port stayed at none.
fn files_beside_adb(timeout: Duration) -> Result<()> {
    let controller = prop("sys.usb.controller").filter(|name| !name.is_empty()).context("the phone names no USB controller")?;
    // A program serves a function, and adbd serves the one the gadget has:
    // it stops first, and the gadget comes off the controller after it.
    set_prop("sys.usb.config", "mtp,adb")?;
    set_prop("ctl.stop", "adbd")?;
    let start = Instant::now();
    while !matches!(prop("init.svc.adbd").as_deref(), None | Some("stopped")) {
        ensure!(start.elapsed() < timeout, "adbd still runs {} ms after it was told to stop", timeout.as_millis());
        thread::sleep(Duration::from_millis(10));
    }
    fs::write(format!("{GADGET}/UDC"), "none").with_context(|| format!("take the port off {GADGET}"))?;
    for slot in ["f1", "f2"] {
        let _ = fs::remove_file(format!("{CONFIG}/{slot}"));
    }
    fs::write(format!("{GADGET}/idProduct"), ID_MTP_ADB).with_context(|| format!("tell the computer which phone this is at {GADGET}/idProduct"))?;
    fs::write(format!("{CONFIG}/strings/0x409/configuration"), "mtp_adb").with_context(|| format!("name the configuration at {CONFIG}"))?;
    for (slot, function) in [("f1", "ffs.mtp"), ("f2", "ffs.adb")] {
        let at = format!("{CONFIG}/{slot}");
        let _ = fs::remove_file(&at);
        symlink(format!("../../../../usb_gadget/g1/functions/{function}"), &at).with_context(|| format!("put {function} at {slot}"))?;
    }
    // Each function has its descriptors written by the program that serves it,
    // and the kernel takes the gadget only once both have them.
    set_prop("ctl.start", "adbd")?;
    wait_prop("sys.usb.ffs.ready", "1", timeout).context("adbd writes the descriptors of its function")?;
    wait_prop("sys.usb.ffs.mtp.ready", "1", timeout).context("file transfer writes the descriptors of its function")?;
    fs::write(format!("{GADGET}/UDC"), &controller).with_context(|| format!("give the port to {controller}"))?;
    set_prop("sys.usb.state", "mtp,adb")?;
    Ok(())
}

/// Ask init for `config` and wait until it is in place. Going to "none"
/// also waits for adbd to be gone, so its function is free.
pub fn set(config: &str, timeout: Duration) -> Result<()> {
    if config == "mtp,adb" {
        return files_beside_adb(timeout);
    }
    set_prop("sys.usb.config", config)?;
"""

OLD_SWITCH = """pub fn switch(config: &str, timeout: Duration) -> Result<()> {
    set("none", timeout)?;
    set(config, timeout)
}
"""

NEW_SWITCH = """pub fn switch(config: &str, timeout: Duration) -> Result<()> {
    set("none", timeout)?;
    match set(config, timeout) {
        Ok(()) => Ok(()),
        Err(e) => {
            // A port left at none has adb gone with it, and a phone nobody
            // can reach: adb alone is what it offers when nothing else does.
            MTP.store(false, Ordering::Relaxed);
            if let Err(back) = set("adb", timeout) {
                return Err(e.context(format!("and the port did not come back as adb either: {back:#}")));
            }
            Err(e)
        }
    }
}
"""


def replace_once(old: str, new: str, what: str) -> None:
    text = PATH.read_text()
    if new in text:
        print(f"zz-mtp-gadget: {what}: already there")
        return
    if old in text:
        PATH.write_text(text.replace(old, new, 1))
        print(f"zz-mtp-gadget: {what}: applied")
        return
    sys.exit(f"zz-mtp-gadget: {what}: neither text found in {PATH}")


def main() -> None:
    replace_once(OLD_IMPORTS, NEW_IMPORTS, "imports")
    # A short marker: the block a pristine tree gets and the one already
    # written are the same in what matters, and a whole-text match would fail
    # on a stray byte.
    if "fn files_beside_adb(timeout: Duration) -> Result<()> {" in PATH.read_text():
        print("zz-mtp-gadget: set: already there")
    else:
        replace_once(OLD_SET, NEW_SET, "set")
    replace_once(OLD_SWITCH, NEW_SWITCH, "switch")


if __name__ == "__main__":
    main()
