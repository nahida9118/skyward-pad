#!/usr/bin/env python3
"""Keep the kernel's account where the phone's death cannot take it.

The first commit in commit mode returns, writes `end committed`, and the phone
is gone: the kernel panics on the oops in the commit's own worker, and the panic
takes the ring buffer with it before anyone can read it. Streaming it out over
adb cannot work either, because skyward takes the USB port to "none" as it
starts and adbd goes with it, seven seconds into a boot and twenty before the
commit.

So two things are done before the frame is committed. An oops is told not to
panic, so the kernel prints it and the rest of the machine stands long enough to
be read. And the ring is copied once a second onto the persist partition, which
both systems mount, so it outlives a reboot into either.

Applied after plain-scanout-probez.py, which puts the hold in place; on a tree
where that has not run, there is nothing for it to change.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"

HOLD_ANCHOR = """                    if !probe::plain() {
                        probe::said("holding the first commit for 20 s");
                        std::thread::sleep(std::time::Duration::from_secs(20));
                    }
"""

HOLD_MORE = """                    if !probe::plain() {
                        probe::said("holding the first commit for 20 s");
                        // An oops ends the phone before the ring buffer can be
                        // read, so it is told not to panic, twice: once for the
                        // oops itself, once for the stall an oops can leave.
                        for path in
                            ["/proc/sys/kernel/panic_on_oops", "/proc/sys/kernel/panic_on_rcu_stall"]
                        {
                            let _ = std::fs::write(path, "0");
                        }
                        // And the ring is copied onto the persist partition,
                        // which outlives a reboot into either system, once a
                        // second, so what the kernel says is still there when
                        // the phone has to be forced off and started again.
                        let _ = std::process::Command::new("/system/bin/sh")
                            .arg("-c")
                            .arg(concat!(
                                "echo \\"=== kmsg from $(cat /proc/uptime)\\" >> /mnt/vendor/persist/kmsg.log; ",
                                "/system/bin/dmesg -w >> /mnt/vendor/persist/kmsg.log 2>&1 & ",
                                "while :; do /system/bin/sync; /system/bin/sleep 1; done"
                            ))
                            .spawn();
                        probe::said(&format!(
                            "panic_on_oops now {}",
                            std::fs::read_to_string("/proc/sys/kernel/panic_on_oops")
                                .unwrap_or_default()
                                .trim()
                        ));
                        std::thread::sleep(std::time::Duration::from_secs(20));
                    }
"""

src = open(SOURCE).read()
if "kmsg from $(cat /proc/uptime)" in src:
    print(f"{SOURCE}: the ring is already copied where a reboot cannot take it")
elif "holding the first commit for 20 s" not in src:
    print(f"{SOURCE}: nothing holds the first commit, so nothing to keep")
else:
    if src.count(HOLD_ANCHOR) != 1:
        sys.exit(f"{SOURCE}: expected exactly one hold, found {src.count(HOLD_ANCHOR)}")
    src = src.replace(HOLD_ANCHOR, HOLD_MORE)
    open(SOURCE, "w").write(src)
    print(f"{SOURCE}: an oops no longer panics, and the ring is copied onto persist once a second")
