#!/usr/bin/env python3
"""Hand the frame out in two halves, leaving the part of it the panel already
holds, and say what the present and the page's pixels cost.

The present copies the whole frame into the panel's buffer every frame. The
sidebar is the same on every frame it was not drawn again, and the panel still
holds it: that part is not written again. The rest goes out in two halves, one
on a thread of its own, so the write to the panel's memory is filled from two
cores rather than one.

A frame that is shown also writes a line to stderr on every turn of the loop,
where the recovery's stderr goes; the account holds the same numbers, so it is
written once, at the first frame.

Applied after plain-scanout-probezzzzzzzzzzzzzzzz.py.
"""

import sys

UI = "crates/skyward/src/ui.rs"
DRAW = "crates/skyward-ui/src/app/draw.rs"
TABLET = "crates/skyward-ui/src/tablet.rs"
SURFACE = "crates/skyward-ui/src/surface.rs"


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


# 1. The surface takes a hold, and the plain present leaves that part alone.

edit(SURFACE, [
    ("""    /// Wait until the frame presented last is on the panel.
    fn settle(&mut self) -> Result<()>;""",
     """    /// Wait until the frame presented last is on the panel.
    fn settle(&mut self) -> Result<()>;
    /// The part of the frame the panel already holds, so that it is not
    /// written again: columns `0..left`, from row `top` down.
    fn hold(&mut self, _left: u32, _top: u32) {}"""),
    ("""    pub struct KmsSurface {
        card: Card,""",
     """    /// The part of the frame the panel already holds: columns `0..left`, from
    /// row `top` down, as the last frame that said so left it.
    static HELD_LEFT: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);
    static HELD_TOP: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);

    pub struct KmsSurface {
        card: Card,"""),
    ("""    impl Surface for KmsSurface {
        fn size(&self) -> (u32, u32) {""",
     """    impl Surface for KmsSurface {
        fn hold(&mut self, left: u32, top: u32) {
            HELD_LEFT.store(left, std::sync::atomic::Ordering::Relaxed);
            HELD_TOP.store(top, std::sync::atomic::Ordering::Relaxed);
        }

        fn size(&self) -> (u32, u32) {"""),
    ("""                for y in 0..self.h as usize {
                    let src = &canvas.data[y * row..(y + 1) * row];
                    let out = &mut dst[y * pitch..y * pitch + row];
                    match order {
                        Order::Rgba => out.copy_from_slice(src),
                        Order::Bgra => {
                            for (o, s) in out.as_chunks_mut::<4>().0.iter_mut().zip(src.as_chunks::<4>().0) {
                                *o = [s[2], s[1], s[0], s[3]];
                            }
                        }
                    }
                }""",
     """                // The part of the frame the panel holds already is left as it
                // is, and the rest goes out in two halves, a thread's and its
                // own.
                let (held_cols, held_rows) = match probe::plain() {
                    true => (
                        (HELD_LEFT.load(std::sync::atomic::Ordering::Relaxed) as usize * 4).min(row),
                        HELD_TOP.load(std::sync::atomic::Ordering::Relaxed) as usize,
                    ),
                    false => (0, 0),
                };
                let put = |dst: &mut [u8], r0: usize, rows: usize| {
                    for k in 0..rows {
                        let y = r0 + k;
                        let from = if y >= held_rows { held_cols } else { 0 };
                        let src = &canvas.data[y * row + from..(y + 1) * row];
                        let out = &mut dst[k * pitch + from..k * pitch + row];
                        match order {
                            Order::Rgba => out.copy_from_slice(src),
                            Order::Bgra => {
                                for (o, s) in out.as_chunks_mut::<4>().0.iter_mut().zip(src.as_chunks::<4>().0) {
                                    *o = [s[2], s[1], s[0], s[3]];
                                }
                            }
                        }
                    }
                };
                let all = self.h as usize;
                let half = all / 2;
                let (low, high) = dst.split_at_mut(half * pitch);
                std::thread::scope(|s| {
                    s.spawn(move || put(high, half, all - half));
                    put(low, 0, half);
                });"""),
], "fn hold(&mut self, left: u32, top: u32)")

# 2. The panes say what part of the frame they left as it was.

edit(TABLET, [
    ("""    /// Whether the sidebar below the rows the status bar is drawn over is on
    /// the frame as it was last drawn: left alone, it is not put again.
    laid: bool,
}""",
     """    /// Whether the sidebar below the rows the status bar is drawn over is on
    /// the frame as it was last drawn: left alone, it is not put again.
    laid: bool,
    /// The part of the frame left as the panel already holds it: the columns
    /// of the sidebar, from the rows the status bar is drawn over down.
    held: (u32, u32),
}"""),
    ("""            gesture: Gesture::Idle, cached: None, laid: false,""",
     """            gesture: Gesture::Idle, cached: None, laid: false, held: (0, 0),"""),
    ("""    pub fn forget(&mut self) {
        self.laid = false;
    }""",
     """    pub fn forget(&mut self) {
        self.laid = false;
        self.held = (0, 0);
    }

    /// The part of the frame the panel holds already, which the present leaves
    /// alone: the columns of the sidebar, from the rows the status bar is drawn
    /// over down.
    pub fn held(&self) -> (u32, u32) {
        self.held
    }"""),
    ("""        self.laid = true;""",
     """        self.held = if top < out.h { (self.width, top) } else { (0, 0) };
        self.laid = true;"""),
], "pub fn held(&self) -> (u32, u32)")

# 3. The frame hands that part to the surface, and the page says what its
#    pixels cost apart from its ink.

edit(DRAW, [
    ("""    pub fn forget_panes(&mut self) {
        if let Some(t) = self.tablet.as_mut() {
            t.forget();
        }
    }""",
     """    pub fn forget_panes(&mut self) {
        if let Some(t) = self.tablet.as_mut() {
            t.forget();
        }
    }

    /// The part of the frame the panel holds already, for the present to leave
    /// as it is.
    pub fn held(&self) -> (u32, u32) {
        self.tablet.as_ref().map_or((0, 0), |t| t.held())
    }"""),
    ("""        let m = t.m;
        let screen = self.screen();
        let (scroll, offset, pressing) = (view.scroll, view.offset, view.pressing);""",
     """        let m = t.m;
        let paint_at = std::time::Instant::now();
        let mut pixels_us = 0u64;
        let screen = self.screen();
        let (scroll, offset, pressing) = (view.scroll, view.offset, view.pressing);"""),
    ("""            glow::ink_wordmark(out, &field, &glow.look().ink, &art.wordmark, 1.0 - 0.1 * l, 1.0 - l, fade, dither);
        } else {""",
     """            glow::ink_wordmark(out, &field, &glow.look().ink, &art.wordmark, 1.0 - 0.1 * l, 1.0 - l, fade, dither);
            pixels_us = paint_at.elapsed().as_micros() as u64;
        } else {"""),
    ("""                // Off a long list, its rows' canvases are not kept.
                self.spare.clear();
            }
            press_row(out);""",
     """                // Off a long list, its rows' canvases are not kept.
                self.spare.clear();
            }
            pixels_us = paint_at.elapsed().as_micros() as u64;
            press_row(out);"""),
    ("""        let level = view.title;
        let blur = if frame.hero.is_some() { 0.0 } else { (1.0 - level) * m.dp(TITLE_BLUR_DP) };
        draw_faded(out, small, 0.0, 0.0, t.pal.text, level, blur);
    }""",
     """        let level = view.title;
        let blur = if frame.hero.is_some() { 0.0 } else { (1.0 - level) * m.dp(TITLE_BLUR_DP) };
        draw_faded(out, small, 0.0, 0.0, t.pal.text, level, blur);
        static PAINTED: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
        if PAINTED.fetch_add(1, std::sync::atomic::Ordering::Relaxed) % 30 == 0 {
            crate::surface::kms::said(&format!(
                "meter: paint pixels {} us, all {} us",
                pixels_us,
                paint_at.elapsed().as_micros()
            ));
        }
    }"""),
], "meter: paint pixels")

# 4. The loop hands the hold over and says what the present cost.

edit(UI, [
    ("""                    turn.paint(out, self.app.theme().pal.bg, now);
                    self.surface.present(out)?;""",
     """                    turn.paint(out, self.app.theme().pal.bg, now);
                    self.surface.hold(0, 0);
                    self.surface.present(out)?;"""),
    ("""                    present(&mut self.surface, &self.screen, self.rotation, &mut self.native)?;""",
     """                    let (hold_left, hold_top) = self.app.held();
                    self.surface.hold(hold_left, hold_top);
                    let presenting = Instant::now();
                    present(&mut self.surface, &self.screen, self.rotation, &mut self.native)?;
                    let present_us = presenting.elapsed().as_micros() as u64;"""),
    ("""                            "meter: compose {} us, whole frame {} ms",
                            compose_us,
                            t0.elapsed().as_millis()""",
     """                            "meter: compose {} us, present {} us, whole frame {} ms",
                            compose_us,
                            present_us,
                            t0.elapsed().as_millis()"""),
    ("""                self.first_frame = false;
                eprintln!("frame {:?} in {} ms, compose {} us", self.app.screen(), t0.elapsed().as_millis(), compose_us);""",
     """                // A line a frame is a write a frame to wherever the recovery's
                // stderr goes; the account holds the same numbers, so it is
                // written once.
                if self.first_frame {
                    eprintln!("frame {:?} in {} ms, compose {} us", self.app.screen(), t0.elapsed().as_millis(), compose_us);
                }
                self.first_frame = false;"""),
], "let present_us = presenting")
