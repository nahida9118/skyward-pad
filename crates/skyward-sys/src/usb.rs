//! The functions the USB port offers, which init sets up as
//! `sys.usb.config` asks: adb while the recovery waits, with files over MTP
//! beside it while file transfer is on.

use crate::{prop, set_prop, wait_prop};
use anyhow::{ensure, Context, Result};
use std::fs;
use std::os::unix::fs::symlink;
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread;
use std::time::{Duration, Instant};

static MTP: AtomicBool = AtomicBool::new(false);

/// What the port offers while nothing else has it.
pub fn resting() -> &'static str {
    if MTP.load(Ordering::Relaxed) {
        "mtp,adb"
    } else {
        "adb"
    }
}

/// Whether MTP goes beside adb while the port rests: from when its function
/// has its descriptors until it goes.
pub fn set_mtp(on: bool) {
    MTP.store(on, Ordering::Relaxed);
}

/// When the watchdog last looked, so it looks once in a while and not once a
/// frame.
static CHECKED: std::sync::Mutex<Option<Instant>> = std::sync::Mutex::new(None);
/// Whether the last failure has been told already.
static TOLD: AtomicBool = AtomicBool::new(false);

/// Whether a cable is in at all: without one the port cannot be built, and
/// trying would hold the page for the whole timeout every time.
fn cable_is_in() -> bool {
    fs::read_dir("/sys/class/power_supply")
        .into_iter()
        .flatten()
        .flatten()
        .any(|entry| fs::read_to_string(entry.path().join("online")).is_ok_and(|value| value.trim() == "1"))
}

/// Look at the port, and build it again where the phone has taken it away.
pub fn keep_armed(timeout: Duration) {
    let Ok(mut checked) = CHECKED.lock() else { return };
    if checked.is_some_and(|at| at.elapsed() < Duration::from_secs(2)) {
        return;
    }
    *checked = Some(Instant::now());
    // The property can say `adb` while the gadget is off the controller, so
    // the gadget's own word is asked as well.
    let bound = fs::read_to_string(format!("{GADGET}/UDC")).unwrap_or_default();
    if !bound.trim().is_empty() && prop("sys.usb.state").as_deref() == Some(resting()) {
        return;
    }
    if !cable_is_in() {
        return;
    }
    match switch(resting(), timeout) {
        Ok(()) => TOLD.store(false, Ordering::Relaxed),
        Err(error) => {
            if !TOLD.swap(true, Ordering::Relaxed) {
                let _ = crate::kmsg(&format!("the port did not come back: {error:#}"));
            }
        }
    }
}

/// Where the recovery's init built the phone's USB gadget, and the one
/// configuration it has.
const GADGET: &str = "/config/usb_gadget/g1";
const CONFIG: &str = "/config/usb_gadget/g1/configs/b.1";
/// What the computer is told the phone is with files beside adb, as Android's
/// own recovery tells it.
const ID_MTP_ADB: &str = "0x4ee2";

/// Take the gadget off the controller, where it is on one: the kernel takes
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
    take_off()?;
    for slot in ["f1", "f2"] {
        let _ = fs::remove_file(format!("{CONFIG}/{slot}"));
    }
    fs::write(format!("{GADGET}/idProduct"), ID_MTP_ADB).with_context(|| format!("tell the computer which phone this is at {GADGET}/idProduct"))?;
    fs::write(format!("{CONFIG}/strings/0x409/configuration"), "mtp_adb").with_context(|| format!("name the configuration at {CONFIG}"))?;
    for (slot, function) in [("f1", "ffs.mtp"), ("f2", "ffs.adb")] {
        let at = format!("{CONFIG}/{slot}");
        let _ = fs::remove_file(&at);
        symlink(format!("{GADGET}/functions/{function}"), &at).with_context(|| format!("put {function} at {slot}"))?;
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

/// Build the gadget for fastboot and hand it to the controller, leaving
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

/// Ask init for `config` and wait until it is in place. Going to "none"
/// also waits for adbd to be gone, so its function is free.
pub fn set(config: &str, timeout: Duration) -> Result<()> {
    if config == "mtp,adb" {
        return files_beside_adb(timeout);
    }
    if config == "fastboot" {
        return fastboot_beside_init(timeout);
    }
    set_prop("sys.usb.config", config)?;
    wait_prop("sys.usb.state", config, timeout)?;
    if config == "none" {
        let start = Instant::now();
        while !matches!(prop("init.svc.adbd").as_deref(), None | Some("stopped")) {
            ensure!(start.elapsed() < timeout, "adbd still runs {} ms after the port went to none", timeout.as_millis());
            thread::sleep(Duration::from_millis(10));
        }
    }
    Ok(())
}

/// Hand the port to `config` through "none", which stops the programs
/// serving it and takes every function off; init then sets the port up
/// once the programs behind the new configuration are ready.
pub fn switch(config: &str, timeout: Duration) -> Result<()> {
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
