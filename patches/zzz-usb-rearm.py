#!/usr/bin/env python3
"""Put the port back after the phone has taken it away.

`sys.usb.config=adb` is asked for once, at boot. ColorOS's charging code writes
`none` when the cable comes out, and init's rule for it then stops adbd and
takes the gadget off the controller. Plugging the cable back in asks nobody for
anything, so the phone stays invisible: `lsusb` on the computer shows nothing at
all until the recovery is restarted.

So the recovery looks once every couple of seconds, and rebuilds the port when
the cable is in and the port is not what it rests at — reading the gadget's UDC
as well, because the property can still say `adb` while the gadget is off it.
"""

import pathlib
import sys

USB = pathlib.Path("crates/skyward-sys/src/usb.rs")
UI = pathlib.Path("crates/skyward/src/ui.rs")

ANCHOR = """/// Where the recovery's init built the phone's USB gadget, and the one
"""

WATCHDOG = """/// When the watchdog last looked, so it looks once in a while and not once a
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

"""

OLD_CALL = """        if self.drive_at.elapsed().as_secs() >= 1 {
            drive_told = look_for_drive(&mut self.plugged, &mut self.seen)?;
"""
NEW_CALL = """        if self.drive_at.elapsed().as_secs() >= 1 {
            if self.app.screen() != Screen::Fastboot {
                skyward_sys::usb::keep_armed(USB_TIMEOUT);
            }
            drive_told = look_for_drive(&mut self.plugged, &mut self.seen)?;
"""


def once(path: pathlib.Path, old: str, new: str, what: str) -> None:
    text = path.read_text()
    if new in text:
        print(f"zzz-usb-rearm: {what}: already there")
        return
    if text.count(old) != 1:
        sys.exit(f"zzz-usb-rearm: {what}: {text.count(old)} matches in {path}")
    path.write_text(text.replace(old, new, 1))
    print(f"zzz-usb-rearm: {what}: applied")


def main() -> None:
    once(USB, ANCHOR, WATCHDOG + ANCHOR, "watchdog")
    once(UI, OLD_CALL, NEW_CALL, "call")


if __name__ == "__main__":
    main()
