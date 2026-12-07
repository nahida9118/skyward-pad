#!/usr/bin/env python3
"""Hold the first commit, so the host is listening when the phone goes down.

The phone dies inside the first commit the recovery makes: the ioctl returns,
`end committed` is written, and nothing more is ever written, because the whole
kernel is gone a moment later in `_sde_crtc_blend_setup`, in the commit's own
worker thread. The boot takes ten seconds to reach that frame and adb is only up
for the last one or two of them, so the stream is attached too late to carry
the kernel's account of the death.

So the first commit is held for twenty seconds: the account says it is holding,
the host has twenty seconds to attach, and the crash is caught whole.

It also writes down whether an oops panics the kernel, which is what tells a
death of the whole phone apart from a thread that died and left the rest of it
standing.

Applied after plain-scanout-probe.py, whose text it changes; on a tree where
that has not run, there is nothing for it to change.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"

HOLD_ANCHOR = """            let began = Instant::now();
            probe::begin(&format!("{}x{} planes={} on={}", self.w, self.h, self.planes.len(), self.power == Power::On));
"""

HOLD_MORE = """            // The first commit in commit mode is the one the phone does not
            // come back from, and it comes ten seconds into a boot: held here,
            // it gives the host the time to take up what the kernel says.
            {
                static HELD: std::sync::Once = std::sync::Once::new();
                HELD.call_once(|| {
                    if !probe::plain() {
                        probe::said("holding the first commit for 20 s");
                        std::thread::sleep(std::time::Duration::from_secs(20));
                    }
                });
            }
            let began = Instant::now();
            probe::begin(&format!("{}x{} planes={} on={}", self.w, self.h, self.planes.len(), self.power == Power::On));
"""

BOOT_ANCHOR = """            say(&format!("boot mode={mode:?} plain={plain} endings={endings} tries={}", TRIES));
"""

BOOT_MORE = """            let panics = fs::read_to_string("/proc/sys/kernel/panic_on_oops").unwrap_or_default();
            say(&format!("panic_on_oops={}", panics.trim()));
            say(&format!("boot mode={mode:?} plain={plain} endings={endings} tries={}", TRIES));
"""

src = open(SOURCE).read()
if "holding the first commit" in src:
    print(f"{SOURCE}: the first commit is already held")
elif "skyward-kms-mode" not in src:
    print(f"{SOURCE}: the probe is not here, so nothing to hold")
else:
    for anchor, name in ((HOLD_ANCHOR, "begin of a frame"), (BOOT_ANCHOR, "boot line")):
        if src.count(anchor) != 1:
            sys.exit(f"{SOURCE}: expected exactly one {name}, found {src.count(anchor)}")
    src = src.replace(HOLD_ANCHOR, HOLD_MORE).replace(BOOT_ANCHOR, BOOT_MORE)
    open(SOURCE, "w").write(src)
    print(f"{SOURCE}: the first commit is held for twenty seconds, and a panic on oops is written down")
