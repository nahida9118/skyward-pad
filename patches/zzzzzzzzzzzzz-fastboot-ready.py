#!/usr/bin/env python3
"""Give init the property its fastboot rule waits for, and let sensorspd talk.

Two things came back from the tablet.

The port stayed at none because init's rule for "fastboot" waits for
`sys.usb.ffs.ready` and its rule for "none", run a moment earlier, cleared
that property; adbd is the one that writes it, and adbd is stopped. So
nothing builds the gadget and nothing binds it. One property write puts the
rule back to work — the whole gadget, its function and its binding stay
init's business.

Sensors: the calibration list on this phone holds ten sensors and the
accelerometer is not among them, so the registration the sensor processor
sees has no accelerometer to hand out. Why is not visible yet: sensorspd's
own words are lost. Its output goes to a log now, and it says what it reads
before it starts.
"""

import pathlib
import sys

RUST = pathlib.Path("crates/skyward-sys/src/usb.rs")
TOML = pathlib.Path("devices-local/caihong.toml")

HAND_BUILT = '''/// Build the gadget for fastboot and hand it to the controller, leaving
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

'''

OLD_CALL = '''    if config == "fastboot" {
        return fastboot_beside_init(timeout);
    }
'''

NEW_CALL = '''    if config == "fastboot" {
        // init's rule for this configuration waits for `sys.usb.ffs.ready`,
        // which adbd writes once its descriptors are in — and adbd is stopped,
        // while the rule for "none" has just cleared the property. Nothing
        // would build the gadget at all. The property is what the rule reads;
        // the gadget, the function and its binding stay init's business.
        set_prop("sys.usb.ffs.ready", "1")?;
    }
'''

OLD_SH = '''path = "/vendor/bin/sscrpcd"
args = ["sensorspd"]
mounts = [{ source = "/skyward/run/sensor-persist", target = "/mnt/vendor/persist" }]
'''

NEW_SH = '''path = "/system/bin/sh"
# sensorspd 自己的话此前一行都看不到，只有 adsp 那两行。它现在写进
# /skyward/sscrpcd.log，并把开始前读到的东西一并说出来：vendor 上的
# 传感器配置在不在、注册表里到底有哪些条目——persist 的
# sensors_list.txt 里没有加速度计，这一层得先有答案。
args = ["-c", 'log=/skyward/sscrpcd.log; exec >>$log 2>&1; echo "== sensors config"; ls /vendor/etc/sensors 2>&1; ls /vendor/etc/sensors/config 2>&1 | head -40; echo "== registry"; cat /mnt/vendor/persist/sensors/sns_reg_version 2>&1; ls /mnt/vendor/persist/sensors/registry/registry 2>&1 | tr "\\n" " "; echo; echo "== accel"; grep -rl -i accel /vendor/etc/sensors 2>/dev/null | head; echo "== start"; exec /vendor/bin/sscrpcd sensorspd']
mounts = [{ source = "/skyward/run/sensor-persist", target = "/mnt/vendor/persist" }]
'''


def once(path: pathlib.Path, old: str, new: str, what: str) -> None:
    text = path.read_text()
    if new in text:
        print(f"zzzzzzzzzzzzz-fastboot-ready: {what}: already there")
        return
    if text.count(old) != 1:
        sys.exit(f"zzzzzzzzzzzzz-fastboot-ready: {what}: {text.count(old)} matches in {path}")
    path.write_text(text.replace(old, new, 1))
    print(f"zzzzzzzzzzzzz-fastboot-ready: {what}: applied")


def main() -> None:
    text = RUST.read_text()
    if HAND_BUILT in text:
        RUST.write_text(text.replace(HAND_BUILT, "", 1))
        print("zzzzzzzzzzzzz-fastboot-ready: hand-built gadget: taken out")
    else:
        print("zzzzzzzzzzzzz-fastboot-ready: hand-built gadget: none")
    text = RUST.read_text()
    if NEW_CALL in text:
        print("zzzzzzzzzzzzz-fastboot-ready: call: already there")
    elif OLD_CALL in text:
        once(RUST, OLD_CALL, NEW_CALL, "call")
    else:
        print("zzzzzzzzzzzzz-fastboot-ready: call: taken over already")
    once(TOML, OLD_SH, NEW_SH, "sensorspd")


if __name__ == "__main__":
    main()
