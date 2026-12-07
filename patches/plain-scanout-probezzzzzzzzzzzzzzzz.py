#!/usr/bin/env python3
"""Put the panes of a tablet frame on it four bands at a time, and leave a
sidebar that was not drawn again where the frame holds it.

`Tablet::paint` lays the sidebar and the detail pane with `Canvas::lay`, which
scans every row to find whether it is opaque before moving it, and both panes
are opaque: the sidebar is cleared to the page colour before it is drawn, the
detail pane writes every pixel of itself. They tile the panel exactly, so the
scans are the frame's own cost with nothing to show for them.

The rows of the frame are cut in four and a band is written on each thread. The
sidebar is only drawn again when its selection, language or scroll changed; on
the frames between, only the rows of it the status bar is drawn over are put
again, the rest being what the frame already holds. Anything that wipes or
covers the frame tells the panes to be put again.

Applied after plain-scanout-probezzzzzzzzzzzzzzz.py (whose account it uses for
nothing).
"""

import sys

TABLET = "crates/skyward-ui/src/tablet.rs"
DRAW = "crates/skyward-ui/src/app/draw.rs"
UI = "crates/skyward/src/ui.rs"


def edit(path, pairs, done):
    src = open(path).read()
    if done in src:
        print(f"{path}: already done")
        return
    for old, new in pairs:
        if src.count(old) != 1:
            sys.exit(f"{path}: expected one {old.splitlines()[0]!r}, found {src.count(old)}")
        src = src.replace(old, new)
    open(path, "w").write(src)
    print(f"{path}: done")


PANES = '''/// Put the panes on a frame they tile, as they stand: the detail pane from
/// the sidebar's width on, and the sidebar down to row `top` — the rows of it
/// the status bar is drawn over again on every frame. Every pixel of both is
/// opaque, and the frame's rows are cut in four, a band written on each
/// thread.
fn put_panes(out: &mut Canvas, sidebar: &Canvas, detail: &Canvas, top: u32) {
    assert!(out.whole() && sidebar.whole() && detail.whole(), "panes are put whole on a whole frame");
    assert!(sidebar.w + detail.w == out.w, "the panes are as wide as the frame");
    assert!(sidebar.h == out.h && detail.h == out.h, "the panes are as tall as the frame");
    let (row, n) = (out.w as usize * 4, out.h as usize);
    let (at, dw) = (sidebar.w as usize * 4, detail.w as usize * 4);
    // The rows of the sidebar to put: what lies under them on the frame is the
    // sidebar already, where it was not drawn again.
    let down = (top as usize).min(n);
    let threads = 4usize.min(n.max(1));
    let band = n.div_ceil(threads);
    std::thread::scope(|s| {
        let mut rest = &mut out.data[..];
        let mut r0 = 0;
        while r0 < n {
            let rows = band.min(n - r0);
            let (mine, tail) = rest.split_at_mut(rows * row);
            rest = tail;
            let left = &sidebar.data[r0 * at..(r0 + rows) * at];
            let right = &detail.data[r0 * dw..(r0 + rows) * dw];
            s.spawn(move || {
                for k in 0..rows {
                    let line = &mut mine[k * row..(k + 1) * row];
                    if r0 + k < down {
                        line[..at].copy_from_slice(&left[k * at..(k + 1) * at]);
                    }
                    line[at..at + dw].copy_from_slice(&right[k * dw..(k + 1) * dw]);
                }
            });
            r0 += rows;
        }
    });
}

'''

edit(TABLET, [
    ("""    cached: Option<SidebarKey>,
}""", """    cached: Option<SidebarKey>,
    /// Whether the sidebar below the rows the status bar is drawn over is on
    /// the frame as it was last drawn: left alone, it is not put again.
    laid: bool,
}"""),
    ("""            gesture: Gesture::Idle, cached: None,""",
     """            gesture: Gesture::Idle, cached: None, laid: false,"""),
    ("""impl Tablet {
    pub fn new(width: u32, detail_width: u32, height: u32, dp: f32) -> Self {""",
     PANES + """impl Tablet {
    /// Let the panes be put on the frame again, its sidebar having been
    /// covered or wiped by something other than the page.
    pub fn forget(&mut self) {
        self.laid = false;
    }

    pub fn new(width: u32, detail_width: u32, height: u32, dp: f32) -> Self {"""),
    ("""        if self.cached != Some(key) {
            let t = if app.state.dark { Theme::dark(self.width, self.height, self.dp) }
                else { Theme::light(self.width, self.height, self.dp) };
            let (c, d) = (&mut self.sidebar, self.dp);""",
     """        let t = if app.state.dark { Theme::dark(self.width, self.height, self.dp) }
            else { Theme::light(self.width, self.height, self.dp) };
        let redrawn = self.cached != Some(key);
        if redrawn {
            let (c, d) = (&mut self.sidebar, self.dp);"""),
    ("""        if !covered {
            out.clear(Rgba::rgb(0, 0, 0));
        }""",
     """        if !covered {
            out.clear(Rgba::rgb(0, 0, 0));
            // Nothing of the frame before it is left: the sidebar goes on
            // whole again.
            self.laid = false;
        }"""),
    ("""        out.lay(&self.sidebar, 0, 0, 1.0);
        out.lay(&self.detail, self.width as i32, 0, 1.0);""",
     """        // The status bar is drawn over the sidebar's top rows on every
        // frame, so those are put again; a sidebar that was not drawn again is
        // what the frame holds below them.
        let top = match self.laid && !redrawn {
            true => widgets::bar_bottom(&t).ceil() as u32 + 1,
            false => out.h,
        };
        if self.sidebar.h == out.h && self.detail.h == out.h && self.width + self.detail.w == out.w {
            put_panes(out, &self.sidebar, &self.detail, top);
        } else {
            out.lay(&self.sidebar, 0, 0, 1.0);
            out.lay(&self.detail, self.width as i32, 0, 1.0);
        }
        self.laid = true;"""),
], "fn put_panes(")

edit(DRAW, [
    ("""    pub fn compose(&mut self, out: &mut Canvas, f: &Fonts, info: &DeviceInfo, clock: &str, now: u64) {""",
     """    /// Let the panes be put on the frame again, its sidebar having been
    /// covered or wiped by something other than the page.
    pub fn forget_panes(&mut self) {
        if let Some(t) = self.tablet.as_mut() {
            t.forget();
        }
    }

    pub fn compose(&mut self, out: &mut Canvas, f: &Fonts, info: &DeviceInfo, clock: &str, now: u64) {"""),
    ("""        if charge > 0.0 {
            self.compose_charging(out, f, info, charge, now);
        }""",
     """        if charge > 0.0 {
            self.compose_charging(out, f, info, charge, now);
            // The charging screen lies over the sidebar: it goes on again
            // under it.
            if let Some(t) = self.tablet.as_mut() {
                t.forget();
            }
        }"""),
    ("""        out.dim(self.curtain.level(now));""",
     """        let level = self.curtain.level(now);
        let keep = (level.clamp(0.0, 1.0) * 256.0).round() as u32;
        if keep > 0 && keep < 256 {
            // The frame is darkened whole, the sidebar on it with the page:
            // it is not the sidebar drawn any more.
            if let Some(t) = self.tablet.as_mut() {
                t.forget();
            }
        }
        out.dim(level);"""),
], "pub fn forget_panes(")

edit(UI, [
    ("""            self.screen.data.fill(0);""",
     """            self.screen.data.fill(0);
            // The frame is wiped: its sidebar goes on again whole.
            self.app.forget_panes();"""),
], "self.app.forget_panes();")
