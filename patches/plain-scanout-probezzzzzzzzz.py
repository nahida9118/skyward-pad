#!/usr/bin/env python3
"""Say a frame's split without asking the kernel log for room.

The meter line that said what drawing the page cost went to /dev/kmsg, and the
`?` on it could end the loop that keeps touch and the page going: a write the
kernel log refuses would stop a frame, and with it everything the loop does.
The same figure now rides on the line the frame already prints.

Applied after plain-scanout-probezzzzzzzz.py.
"""

import sys

SCREEN = "crates/skyward/src/ui.rs"

PAIRS = []

PAIRS.append(("""                let t0 = Instant::now();
                if let Some(turn) = &mut self.turn {
""",
"""                let t0 = Instant::now();
                let mut compose_us = 0u64;
                if let Some(turn) = &mut self.turn {
"""))

PAIRS.append(("""                } else {
                    let composed = Instant::now();
                    self.app.compose(&mut self.screen, &self.fonts, &self.info, &self.shown_clock, now);
                    let compose_us = composed.elapsed().as_micros() as u64;
                    present(&mut self.surface, &self.screen, self.rotation, &mut self.native)?;
                    static COMPOSED: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
                    let counted = COMPOSED.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                    if counted % 30 == 0 {
                        skyward_sys::kmsg(&format!(
                            "meter: compose {} us, whole frame {} ms",
                            compose_us,
                            t0.elapsed().as_millis()
                        ))?;
                    }
                }
""",
"""                } else {
                    let composed = Instant::now();
                    self.app.compose(&mut self.screen, &self.fonts, &self.info, &self.shown_clock, now);
                    compose_us = composed.elapsed().as_micros() as u64;
                    present(&mut self.surface, &self.screen, self.rotation, &mut self.native)?;
                }
"""))

PAIRS.append(("""                eprintln!("frame {:?} in {} ms", self.app.screen(), t0.elapsed().as_millis());
""",
"""                eprintln!("frame {:?} in {} ms, compose {} us", self.app.screen(), t0.elapsed().as_millis(), compose_us);
"""))

src = open(SCREEN).read()
if ", compose {} us" in src:
    print(f"{SCREEN}: the frame already says what drawing cost")
else:
    for anchor, more in PAIRS:
        found = src.count(anchor)
        if found != 1:
            sys.exit(f"{SCREEN}: expected one of {anchor.splitlines()[0].strip()!r}, found {found}")
    for anchor, more in PAIRS:
        src = src.replace(anchor, more)
    open(SCREEN, "w").write(src)
    print(f"{SCREEN}: the frame says what drawing cost, and asks no more of the log")
