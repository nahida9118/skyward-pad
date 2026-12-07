#!/usr/bin/env python3
"""Stop clearing the frame the sidebar and the detail pane already cover, and
say what the page, the panes and the status bar cost apart.

`Tablet::paint` clears the whole panel before laying the sidebar and the detail
pane onto it. Where those two are as tall as the panel and, side by side, as
wide as it, they claim every pixel of it: nothing of the frame before can
show, and the clear is a whole panel written for nothing. It is kept for a
pair that does not tile the panel.

The three timings are written to the same account as the commit meter lines.

Applied after plain-scanout-probezzzzzzzzzzzzz.py.
"""

import sys

TABLET = "crates/skyward-ui/src/tablet.rs"
DRAW = "crates/skyward-ui/src/app/draw.rs"

# 1. The clear that a tiled pair makes pointless.

src = open(TABLET).read()
CLEAR = """        out.clear(Rgba::rgb(0, 0, 0));
        out.lay(&self.sidebar, 0, 0, 1.0);
        out.lay(&self.detail, self.width as i32, 0, 1.0);
"""

COVERED = """        // As tall as the panel, and side by side as wide as it: the two panes
        // claim every pixel, so nothing of the frame before can show through
        // and the clear would be a whole panel written for nothing.
        let covered = self.width + self.detail.w == out.w
            && self.sidebar.h == out.h
            && self.detail.h == out.h;
        if !covered {
            out.clear(Rgba::rgb(0, 0, 0));
        }
        out.lay(&self.sidebar, 0, 0, 1.0);
        out.lay(&self.detail, self.width as i32, 0, 1.0);
"""

if "let covered = self.width + self.detail.w == out.w" in src:
    print(f"{TABLET}: the tiled pair is already left uncleared")
elif src.count(CLEAR) != 1:
    sys.exit(f"{TABLET}: expected one clear over the panes, found {src.count(CLEAR)}")
else:
    open(TABLET, "w").write(src.replace(CLEAR, COVERED))
    print(f"{TABLET}: a tiled pair is left uncleared")

# 2. The three parts of the page's own cost.

src = open(DRAW).read()
PARTS = """            if let Some(mut tablet) = self.tablet.take() {
                let page_at = std::time::Instant::now();
                self.compose_page(&mut tablet.detail, f, info, clock, now);
                let page_us = page_at.elapsed().as_micros() as u64;
                let paint_at = std::time::Instant::now();
                tablet.paint(out, f, self);
                let paint_us = paint_at.elapsed().as_micros() as u64;
                let bar_at = std::time::Instant::now();
                let mut t = self.theme();
                t.m.w = out.w;
                widgets::status_bar(out, &t, f, &self.bar(clock, info), t.pal.status);
                let bar_us = bar_at.elapsed().as_micros() as u64;
                self.tablet = Some(tablet);
                static PARTED: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
                if PARTED.fetch_add(1, std::sync::atomic::Ordering::Relaxed) % 30 == 0 {
                    crate::surface::kms::said(&format!(
                        "meter: parts page {} us, paint {} us, bar {} us",
                        page_us, paint_us, bar_us
                    ));
                }
"""

OLD = """            if let Some(mut tablet) = self.tablet.take() {
                self.compose_page(&mut tablet.detail, f, info, clock, now);
                tablet.paint(out, f, self);
                let mut t = self.theme();
                t.m.w = out.w;
                widgets::status_bar(out, &t, f, &self.bar(clock, info), t.pal.status);
                self.tablet = Some(tablet);
"""

if "meter: parts page" in src:
    print(f"{DRAW}: the parts of the page are already counted")
elif src.count(OLD) != 1:
    sys.exit(f"{DRAW}: expected one tablet compose, found {src.count(OLD)}")
else:
    open(DRAW, "w").write(src.replace(OLD, PARTS))
    print(f"{DRAW}: the parts of the page are counted")
