#!/usr/bin/env python3
"""Read the calibration where it is, and say how far the talk with SSC got.

`prepare` mounts persist read-only to copy its calibration into RAM, but the
phone's own table has usually mounted it already at /mnt/vendor/persist, and
the kernel answers a second mount of one partition with other options:

    orientation services not prepared: mount /dev/block/by-name/persist on
    /skyward/run/sensor-persist-ro as ext4 with ro,noload: Device or resource
    busy (os error 16)

So the partition is looked for in /proc/self/mounts first, and the copy is read
from where it is. With the copy empty, sscrpcd was handed an empty
/mnt/vendor/persist and the sensor processor had no registry to publish a
sensor from.

The rest of it is a look inside: which stage of the talk with SSC works — the
service found, the sensor named, the subscription taken, the first sample —
each said once to the kernel log.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward/src/orientation.rs")

OLD_IMPORTS = """use std::io;
use std::os::fd::{AsRawFd, FromRawFd, OwnedFd, RawFd};
"""

NEW_IMPORTS = """use std::io;
use std::os::fd::{AsRawFd, FromRawFd, OwnedFd, RawFd};
use std::sync::atomic::{AtomicBool, Ordering};

/// What has been said once already: how far the talk with SSC got. A recovery
/// has no logd, and a sensor that never answers reads the same as one that was
/// never found if nothing is said at all.
static TOLD_SERVICE: AtomicBool = AtomicBool::new(false);
static TOLD_NAMES: AtomicBool = AtomicBool::new(false);
static TOLD_SUBSCRIBED: AtomicBool = AtomicBool::new(false);
static TOLD_SAMPLE: AtomicBool = AtomicBool::new(false);

fn told(flag: &AtomicBool) -> bool {
    !flag.swap(true, Ordering::Relaxed)
}
"""

OLD_MOUNT = """            fs::create_dir_all(readonly)?;
            skyward_block::mount::mount(
                &Path::new(skyward_block::BY_NAME).join(&calibration.partition),
                readonly, "ext4", &["ro".into(), "noload".into()],
            )?;
            let copied = copy_calibration(&readonly.join(&calibration.path), &state.join(&calibration.path));
            let unmounted = skyward_block::mount::umount(readonly);
            copied?;
            unmounted?;
"""

NEW_MOUNT = """            // The phone's own table usually has this partition mounted
            // already, and the kernel answers "Device or resource busy" to a
            // second mount of it with other options: read it where it is.
            let mounted = mounted_at(&calibration.partition);
            let from = match &mounted {
                Some(at) => at.as_path(),
                None => {
                    fs::create_dir_all(readonly)?;
                    skyward_block::mount::mount(
                        &Path::new(skyward_block::BY_NAME).join(&calibration.partition),
                        readonly, "ext4", &["ro".into(), "noload".into()],
                    )?;
                    readonly
                }
            };
            let copied = copy_calibration(&from.join(&calibration.path), &state.join(&calibration.path));
            copied?;
            if mounted.is_none() {
                skyward_block::mount::umount(readonly)?;
            }
"""

HELPER_ANCHOR = """#[cfg(any(target_os = "android", test))]
fn copy_calibration("""

HELPER = """/// Where the phone's own table has the partition mounted, if it has: the
/// calibration is read from there rather than mounted a second time.
#[cfg(any(target_os = "android", test))]
fn mounted_at(partition: &str) -> Option<std::path::PathBuf> {
    use std::path::{Path, PathBuf};
    let device = std::fs::canonicalize(Path::new(skyward_block::BY_NAME).join(partition)).ok()?;
    std::fs::read_to_string("/proc/self/mounts").ok()?.lines().find_map(|line| {
        let mut fields = line.split_whitespace();
        let from = fields.next()?;
        let at = fields.next()?;
        (std::fs::canonicalize(from).ok()? == device).then(|| PathBuf::from(at))
    })
}

#[cfg(any(target_os = "android", test))]
fn copy_calibration("""

OLD_SERVICE = """                    self.server = Some(Address { family: AF_QRTR as u16, node: words[3], port: words[4] });
"""
NEW_SERVICE = """                    self.server = Some(Address { family: AF_QRTR as u16, node: words[3], port: words[4] });
                    if told(&TOLD_SERVICE) {
                        let _ = skyward_sys::kmsg(&format!("SSC answers at node {} port {}", words[3], words[4]));
                    }
"""

OLD_NAMES = """                    let fields = fields(payload)?;
                    if !fields.iter().any(|&(tag, wire, value)| tag == 1 && wire == 2 && value == b"accel") { continue; }
"""
NEW_NAMES = """                    let fields = fields(payload)?;
                    if told(&TOLD_NAMES) {
                        let names: Vec<_> = fields.iter()
                            .filter(|&&(tag, wire, _)| tag == 1 && wire == 2)
                            .map(|&(_, _, value)| String::from_utf8_lossy(value).into_owned())
                            .collect();
                        let _ = skyward_sys::kmsg(&format!("SSC names {} sensors: {}", names.len(), names.join(", ")));
                    }
                    if !fields.iter().any(|&(tag, wire, value)| tag == 1 && wire == 2 && value == b"accel") { continue; }
"""

OLD_SUBSCRIBE = """                        self.sensor = Some(uid);
"""
NEW_SUBSCRIBE = """                        self.sensor = Some(uid);
                        if told(&TOLD_SUBSCRIBED) {
                            let _ = skyward_sys::kmsg(&format!("SSC subscribes to {uid:?}"));
                        }
"""

OLD_SAMPLE = """                } else if Some(uid) == self.sensor && message == 1025 {
                    samples.push(acceleration(payload)?);
                    self.heard = now;
"""
NEW_SAMPLE = """                } else if Some(uid) == self.sensor && message == 1025 {
                    let sample = acceleration(payload)?;
                    if told(&TOLD_SAMPLE) {
                        let _ = skyward_sys::kmsg(&format!("SSC first sample {sample:?}"));
                    }
                    samples.push(sample);
                    self.heard = now;
"""


def once(old: str, new: str, what: str) -> None:
    text = PATH.read_text()
    if new in text:
        print(f"zzz-orientation-wiring: {what}: already there")
        return
    if text.count(old) != 1:
        sys.exit(f"zzz-orientation-wiring: {what}: {text.count(old)} matches in {PATH}")
    PATH.write_text(text.replace(old, new, 1))
    print(f"zzz-orientation-wiring: {what}: applied")


def main() -> None:
    # A later patch may have taken the whole reply apart: then the pieces
    # this one would write are already gone and there is nothing left to do.
    if "candidates: Vec<[u64; 2]>" in PATH.read_text():
        print("zzz-orientation-wiring: the reply is already taken apart")
        return
    # The imports go in as one block; a later patch that adds a line among
    # the statics would break that block apart, so the statics themselves
    # say whether it is in already.
    if "static TOLD_SERVICE" in PATH.read_text():
        print("zzz-orientation-wiring: imports: already there")
    else:
        once(OLD_IMPORTS, NEW_IMPORTS, "imports")
    once(HELPER_ANCHOR, HELPER, "helper")
    once(OLD_MOUNT, NEW_MOUNT, "mount")
    once(OLD_SERVICE, NEW_SERVICE, "service")
    if "SSC report: {}" in PATH.read_text() or "SSC suid {seen}" in PATH.read_text():
        print("zzz-orientation-wiring: names: already there")
    else:
        once(OLD_NAMES, NEW_NAMES, "names")
    if "gave no UID" in PATH.read_text():
        print("zzz-orientation-wiring: subscribe: already there")
    else:
        once(OLD_SUBSCRIBE, NEW_SUBSCRIBE, "subscribe")
    once(OLD_SAMPLE, NEW_SAMPLE, "sample")


if __name__ == "__main__":
    main()
