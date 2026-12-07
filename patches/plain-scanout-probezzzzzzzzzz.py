#!/usr/bin/env python3
"""Draw the page smaller, and let the display scale it up.

Drawing the page is what a frame costs — 13 ms of the 15 ms it took on
caihong, against 1.9 ms for the copy into the buffer the panel reads — and
drawing goes with the area drawn. So the page is drawn at eight tenths of the
panel's size, 2400x1696 of 3000x2120: 0.64 of the area, and the display
processor scales each strip up to the strip it covers, costing the CPU nothing.
Where the display refuses to scale a plane's source, the page is drawn at the
panel's own size, as it was.

The frames are also paced by what is left of a frame's time, counted from after
the wait rather than from before it. Counting from before, the wait was counted
again by the frame after, and frames settled at (pace + work) / 2 — 24 ms, 41 a
second, with a pace of 33 ms.

Applied after plain-scanout-probezzzzzzzzz.py.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"

PAIRS = []

# A page drawn smaller, and the fallback to the panel's own size.
PAIRS.append(("""    impl KmsSurface {
        pub fn open(path: &str) -> Result<Self> {
            let card = open_card(path)?;
""",
"""    impl KmsSurface {
        /// The page is drawn at this many tenths of the panel's size, and the
        /// display processor scales each strip up to the strip it covers.
        const RENDER_TENTHS: u32 = 8;

        pub fn open(path: &str) -> Result<Self> {
            // What a frame costs is drawing it, and that goes with the area
            // drawn; the display processor's scaling costs the CPU nothing.
            // Where the display refuses to scale a plane's source, the page is
            // drawn at the panel's own size, as it was.
            match Self::open_at(path, Self::RENDER_TENTHS) {
                Ok(surface) => Ok(surface),
                Err(scaled) => Self::open_at(path, 10).map_err(|_| scaled),
            }
        }

        fn open_at(path: &str, tenths: u32) -> Result<Self> {
            let card = open_card(path)?;
"""))

PAIRS.append(("""            let strips = layout.mixers as usize;
            if w % layout.mixers != 0 {
                return Err(anyhow!("{w} pixels do not split into {strips} strips"));
            }
""",
"""            let strips = layout.mixers as usize;
            if w % layout.mixers != 0 {
                return Err(anyhow!("{w} pixels do not split into {strips} strips"));
            }
            // The page is drawn at `tenths` of the panel's size, in whole
            // pixels and whole strips, each strip's source scaled up to the
            // strip it covers.
            let strip_r = (w / layout.mixers) * tenths / 10;
            let (rw, rh) = (strip_r * layout.mixers, h * tenths / 10);
            if strip_r == 0 || rh == 0 {
                return Err(anyhow!("{w}x{h} cannot be drawn at {tenths} tenths"));
            }
"""))

# The buffers hold the page as drawn, not the panel's size.
PAIRS.append(("""            let make = || -> Result<Buf> {
                let db = card.create_dumb_buffer((w, h), fourcc, 32).context("create dumb buffer")?;
                let fb = card.add_planar_framebuffer(&Planar(&db), FbCmd2Flags::empty()).context("add framebuffer")?;
                let len = buffer::Buffer::pitch(&db) as usize * h as usize;
""",
"""            let make = || -> Result<Buf> {
                let db = card.create_dumb_buffer((rw, rh), fourcc, 32).context("create dumb buffer")?;
                let fb = card.add_planar_framebuffer(&Planar(&db), FbCmd2Flags::empty()).context("add framebuffer")?;
                let len = buffer::Buffer::pitch(&db) as usize * rh as usize;
"""))

PAIRS.append(("""                let db = card.create_dumb_buffer((w / layout.mixers, h), fourcc, 32).context("create dumb buffer")?;
                let fb = card.add_planar_framebuffer(&Planar(&db), FbCmd2Flags::empty()).context("add framebuffer")?;
                let len = buffer::Buffer::pitch(&db) as usize * h as usize;
""",
"""                let db = card.create_dumb_buffer((rw / layout.mixers, rh), fourcc, 32).context("create dumb buffer")?;
                let fb = card.add_planar_framebuffer(&Planar(&db), FbCmd2Flags::empty()).context("add framebuffer")?;
                let len = buffer::Buffer::pitch(&db) as usize * rh as usize;
"""))

# Each strip reads its own corner of the page and is scaled up to its strip.
PAIRS.append(("""            let strip = w / layout.mixers;
            let mut planes = Vec::new();
            for (i, (plane, _, props, _)) in candidates.iter().enumerate() {
                let x = strip * i as u32;
""",
"""            let strip = w / layout.mixers;
            let mut planes = Vec::new();
            for (i, (plane, _, props, _)) in candidates.iter().enumerate() {
                let x = strip * i as u32;
                let xr = strip_r * i as u32;
"""))

PAIRS.append(("""                let src_x = if strips_mode { 0 } else { x };
""",
"""                let src_x = if strips_mode { 0 } else { xr };
"""))

PAIRS.append(("""                req.add_property(*plane, props.handle("SRC_W")?, property::Value::UnsignedRange((strip as u64) << 16));
                req.add_property(*plane, props.handle("SRC_H")?, property::Value::UnsignedRange((h as u64) << 16));
""",
"""                req.add_property(*plane, props.handle("SRC_W")?, property::Value::UnsignedRange((strip_r as u64) << 16));
                req.add_property(*plane, props.handle("SRC_H")?, property::Value::UnsignedRange((rh as u64) << 16));
"""))

PAIRS.append(("""                "{:?} connector {} mode {:?} {w}x{h} {} Hz, crtc {}, planes {ids:?} {:?}{}",
""",
"""                "{:?} connector {} mode {:?} {w}x{h} {} Hz, drawn at {rw}x{rh}, crtc {}, planes {ids:?} {:?}{}",
"""))

# The surface is the page as drawn, which is what a frame is written into.
PAIRS.append(("""                power: Power::On,
                slow: false,
                w,
                h,
                order,
""",
"""                power: Power::On,
                slow: false,
                w: rw,
                h: rh,
                order,
"""))

# Frames paced by what is left of a frame's time, from after the wait.
PAIRS.append(("""    const PLAIN_PACE: std::time::Duration = std::time::Duration::from_millis(33);
""",
"""    const PLAIN_PACE: std::time::Duration = std::time::Duration::from_micros(16667);
"""))

PAIRS.append(("""                let now = origin.elapsed().as_micros() as u64;
                let last = LAST.swap(now, std::sync::atomic::Ordering::Relaxed);
                let pace = PLAIN_PACE.as_micros() as u64;
                if last != 0 && now > last && now - last < pace {
                    std::thread::sleep(std::time::Duration::from_micros(pace - (now - last)));
                }
""",
"""                let now = origin.elapsed().as_micros() as u64;
                let last = LAST.load(std::sync::atomic::Ordering::Relaxed);
                let pace = PLAIN_PACE.as_micros() as u64;
                if last != 0 && now > last && now - last < pace {
                    std::thread::sleep(std::time::Duration::from_micros(pace - (now - last)));
                }
                // Counted from after the wait: counted from before it, the
                // wait was counted again by the frame after, and frames
                // settled at half a pace more than a frame takes.
                LAST.store(origin.elapsed().as_micros() as u64, std::sync::atomic::Ordering::Relaxed);
"""))

src = open(SOURCE).read()
if "RENDER_TENTHS" in src:
    print(f"{SOURCE}: the page is already drawn at a tenths of the panel's size")
else:
    for anchor, more in PAIRS:
        found = src.count(anchor)
        if found != 1:
            sys.exit(f"{SOURCE}: expected one of {anchor.splitlines()[0].strip()!r}, found {found}")
    for anchor, more in PAIRS:
        src = src.replace(anchor, more)
    open(SOURCE, "w").write(src)
    print(f"{SOURCE}: the page is drawn at eight tenths, the display scales it, and frames are paced to the time a frame has")
