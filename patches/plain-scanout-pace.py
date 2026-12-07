#!/usr/bin/env python3
"""Give the frames written straight into the scanout buffer a pace of their own.

Nothing is committed with PLAIN_SCANOUT, so no event tells the loop when the
panel has taken a frame: the loop's wait had nothing to wait for, wrote the
whole frame again at once, and held one core at full tilt. Measured on caihong:
recovery at 103% of a core, the hottest sensor near 95 °C, and the phone shut
itself down from the heat about every two minutes. At thirty frames a second it
stays cool and still reads as smooth.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"

CONST_ANCHOR = "    const PLAIN_SCANOUT: bool = true;\n"

CONST_MORE = """    const PLAIN_SCANOUT: bool = true;

    /// How often a frame goes into the buffer the panel reads where nothing
    /// is committed to pace the loop. Thirty times a second keeps the phone
    /// cool and still reads as smooth.
    const PLAIN_PACE: std::time::Duration = std::time::Duration::from_millis(33);
"""

BODY_ANCHOR = """            if PLAIN_SCANOUT && self.power == Power::On {
                self.flipping = false;
                return Ok(());
            }
"""

BODY_MORE = """            if PLAIN_SCANOUT && self.power == Power::On {
                self.flipping = false;
                // Nothing is committed, so nothing tells the loop when the
                // panel has taken the frame: left to itself it wrote the frame
                // again as fast as memory took it, one core at full tilt, and
                // the phone shut itself down from the heat within minutes.
                static ORIGIN: std::sync::OnceLock<std::time::Instant> = std::sync::OnceLock::new();
                static LAST: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
                let origin = *ORIGIN.get_or_init(std::time::Instant::now);
                let now = origin.elapsed().as_micros() as u64;
                let last = LAST.swap(now, std::sync::atomic::Ordering::Relaxed);
                let pace = PLAIN_PACE.as_micros() as u64;
                if last != 0 && now > last && now - last < pace {
                    std::thread::sleep(std::time::Duration::from_micros(pace - (now - last)));
                }
                return Ok(());
            }
"""

src = open(SOURCE).read()
if "PLAIN_PACE" in src:
    print(f"{SOURCE}: the frames already keep a pace of their own")
else:
    if src.count(CONST_ANCHOR) != 1 or src.count(BODY_ANCHOR) != 1:
        sys.exit(f"{SOURCE}: expected exactly one PLAIN_SCANOUT constant and one return")
    src = src.replace(CONST_ANCHOR, CONST_MORE).replace(BODY_ANCHOR, BODY_MORE)
    open(SOURCE, "w").write(src)
    print(f"{SOURCE}: the frames keep a pace of their own")
