#!/usr/bin/env python3
"""Draw the page at the panel's own size again, and say where a frame's time goes.

Eight tenths met a frame's time and the display scaled it, but a frame's work
barely moved — 15.6 ms against 15.0 at the panel's own size, for 0.64 of the
area — and part of the page's buttons were not shown. So the area is not what a
frame costs, and the page goes back to the panel's size.

Dimming a page by nothing did walk every pixel of it every frame to leave it as
it was: `dim` short-circuited only at full dimming. That pass is now skipped.

Where the time does go is then measured inside the frame: the page's layout and
drawing, the dimming pass over it, and the dimming's own share.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"
DRAW = "crates/skyward-ui/src/app/draw.rs"
CANVAS = "crates/skyward-ui/src/canvas.rs"

src = open(SOURCE).read()
# Its own meter line inside the frame says it has run, whichever size the
# page's constant is left at afterwards.
if "RENDER_TENTHS: u32 = 10;" in src or "meter: page " in open(DRAW).read():
    print(f"{SOURCE}: the page is already drawn at the panel's own size")
    sys.exit(0)

if src.count("const RENDER_TENTHS: u32 = 9;") != 1:
    sys.exit(f"{SOURCE}: expected one RENDER_TENTHS of nine")

PAIRS = []

PAIRS.append((SOURCE, """        const RENDER_TENTHS: u32 = 9;
""",
"""        const RENDER_TENTHS: u32 = 10;
"""))

# What the whole page cost, and what the dimming pass over it cost.
PAIRS.append((DRAW, """    pub fn compose(&mut self, out: &mut Canvas, f: &Fonts, info: &DeviceInfo, clock: &str, now: u64) {
        let charge = self.charging.as_ref().map_or(0.0, |c| c.shown.level(now));
""",
"""    pub fn compose(&mut self, out: &mut Canvas, f: &Fonts, info: &DeviceInfo, clock: &str, now: u64) {
        let page_at = std::time::Instant::now();
        let charge = self.charging.as_ref().map_or(0.0, |c| c.shown.level(now));
"""))

PAIRS.append((DRAW, """        out.dim(self.curtain.level(now));
    }

    /// The charging screen, `level` of the way over the page drawn on `out`.
""",
"""        let page_us = page_at.elapsed().as_micros() as u64;
        let dim_at = std::time::Instant::now();
        out.dim(self.curtain.level(now));
        let dim_us = dim_at.elapsed().as_micros() as u64;
        static METERED: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
        if METERED.fetch_add(1, std::sync::atomic::Ordering::Relaxed) % 30 == 0 {
            crate::surface::kms::said(&format!(
                "meter: page {} us, dim {} us, {}x{}",
                page_us, dim_us, out.w, out.h
            ));
        }
    }

    /// The charging screen, `level` of the way over the page drawn on `out`.
"""))

# What laying the page out and drawing it cost, of that page's time.
PAIRS.append((DRAW, """        self.render(f, info, if opening { 0 } else { self.w });
""",
"""        let render_at = std::time::Instant::now();
        self.render(f, info, if opening { 0 } else { self.w });
        static RENDERED: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
        if RENDERED.fetch_add(1, std::sync::atomic::Ordering::Relaxed) % 30 == 0 {
            crate::surface::kms::said(&format!("meter: render {} us, page {}x{}", render_at.elapsed().as_micros(), out.w, out.h));
        }
"""))

# Dimming a page by nothing walked every pixel to leave it as it was.
PAIRS.append((CANVAS, """    pub fn dim(&mut self, level: f32) {
        let keep = (level.clamp(0.0, 1.0) * 256.0).round() as u32;
        if keep >= 256 {
            return;
        }
""",
"""    pub fn dim(&mut self, level: f32) {
        let keep = (level.clamp(0.0, 1.0) * 256.0).round() as u32;
        // Dimmed by nothing, or wholly, the page is already what it should be:
        // walking every pixel to leave it as it was took a frame milliseconds
        // it did not have.
        if keep == 0 || keep >= 256 {
            return;
        }
"""))

texts = {SOURCE: src, DRAW: open(DRAW).read(), CANVAS: open(CANVAS).read()}
for path, anchor, more in PAIRS:
    found = texts[path].count(anchor)
    if found != 1:
        sys.exit(f"{path}: expected one of {anchor.splitlines()[0].strip()!r}, found {found}")
for path, anchor, more in PAIRS:
    texts[path] = texts[path].replace(anchor, more)
for path, text in texts.items():
    open(path, "w").write(text)
print("the page is drawn at the panel's own size, and a frame says where its time goes")
