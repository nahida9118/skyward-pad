#!/usr/bin/env python3
"""Draw the page at nine tenths instead of eight, and say what drawing cost.

Eight tenths met the frame's time on caihong — a frame every 16.6 ms, 60 a
second — but the copy into the buffer the panel reads only fell from 1.9 ms to
0.95 ms, and the frame's work stayed near what it was at the panel's own size.
Either drawing goes with the area drawn and the rest of the work hides it, or
drawing is mostly what does not go with the area, and shrinking bought only the
copy. The log says which: the page's own time now goes where the frame's other
meter lines go, so one run settles it.

Applied after plain-scanout-probezzzzzzzzzz.py.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"
SCREEN = "crates/skyward/src/ui.rs"

src = open(SOURCE).read()
# A later script may move the size again: whichever size the constant ends at,
# this one has done its work once a size of its own is there.
if "RENDER_TENTHS: u32 = 9;" in src or "RENDER_TENTHS: u32 = 10;" in src:
    print(f"{SOURCE}: the page is already drawn at a tenths of the panel's size")
    sys.exit(0)

if src.count("const RENDER_TENTHS: u32 = 8;") != 1:
    sys.exit(f"{SOURCE}: expected one RENDER_TENTHS of eight")

PAIRS = []

PAIRS.append((SOURCE, """        const RENDER_TENTHS: u32 = 8;
""",
"""        const RENDER_TENTHS: u32 = 9;
"""))

PAIRS.append((SCREEN, """                } else {
                    let composed = Instant::now();
                    self.app.compose(&mut self.screen, &self.fonts, &self.info, &self.shown_clock, now);
                    compose_us = composed.elapsed().as_micros() as u64;
                    present(&mut self.surface, &self.screen, self.rotation, &mut self.native)?;
                }
""",
"""                } else {
                    let composed = Instant::now();
                    self.app.compose(&mut self.screen, &self.fonts, &self.info, &self.shown_clock, now);
                    compose_us = composed.elapsed().as_micros() as u64;
                    present(&mut self.surface, &self.screen, self.rotation, &mut self.native)?;
                    // What drawing the page cost, where the frame's other meter
                    // lines go: that log takes the line and never fails a frame.
                    static COMPOSED: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
                    let counted = COMPOSED.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                    if counted % 30 == 0 {
                        skyward_ui::surface::kms::said(&format!(
                            "meter: compose {} us, whole frame {} ms",
                            compose_us,
                            t0.elapsed().as_millis()
                        ));
                    }
                }
"""))

texts = {SOURCE: src, SCREEN: open(SCREEN).read()}
for path, anchor, more in PAIRS:
    found = texts[path].count(anchor)
    if found != 1:
        sys.exit(f"{path}: expected one of {anchor.splitlines()[0].strip()!r}, found {found}")
for path, anchor, more in PAIRS:
    texts[path] = texts[path].replace(anchor, more)
for path, text in texts.items():
    open(path, "w").write(text)
print("the page is drawn at nine tenths, and says what drawing costs")
