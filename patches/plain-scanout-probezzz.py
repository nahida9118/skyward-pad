#!/usr/bin/env python3
"""Two ways of binding the buffers to the four strips.

The first commit returns and the next one ends the phone in
`_sde_crtc_blend_setup`, at the tail of the function where the stage and mixer
bookkeeping is settled, in `sde_crtc_atomic_begin`. The layout itself is not the
problem: the mode set made in the same start lays the same four strips on the
same planes and completes. The difference is that the frame after it is a plane
commit which binds a different framebuffer, with all four planes sharing one.

So the switch gains two more words, tested without another build:

  samefb   every frame goes into the first buffer, and the commit binds that
           same buffer: a commit that changes nothing but still goes through.
  splitfb  every plane binds a buffer of its own, one per strip.

Applied after plain-scanout-probezz.py; on a tree where that has not run, there
is nothing for it to change.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"

PAIRS = []

PAIRS.append((
    """        struct State {
            /// Whether the frame goes where the first commit put it, and
            /// nothing more is committed.
            plain: bool,
            /// Whether a commit may still be made this start.
            commit: bool,
            made: u32,
        }
""",
    """        struct State {
            /// Whether the frame goes where the first commit put it, and
            /// nothing more is committed.
            plain: bool,
            /// Whether a commit may still be made this start.
            commit: bool,
            made: u32,
            /// The word the switch held when this start began.
            mode: String,
        }
""",
))

PAIRS.append((
    """        pub fn plain() -> bool {
            state().plain
        }
""",
    """        pub fn plain() -> bool {
            state().plain
        }

        /// The word the switch held when this start began.
        pub fn mode() -> String {
            state().mode.clone()
        }
""",
))

PAIRS.append((
    """            let plain = !(mode == "commit" && endings < ENDINGS);
""",
    """            // The two experiments below commit too, differing only in which
            // buffer each plane binds.
            let commits = matches!(mode.as_str(), "commit" | "samefb" | "splitfb");
            let plain = !(commits && endings < ENDINGS);
""",
))

PAIRS.append((
    """            State { plain, commit: !plain, made: 0 }
""",
    """            State { plain, commit: !plain, made: 0, mode }
""",
))

PAIRS.append((
    """        bufs: [Buf; 3],
""",
    """        bufs: Vec<Buf>,
""",
))

PAIRS.append((
    """            let bufs = [make()?, make()?, make()?];
""",
    """            // In split mode every plane binds a buffer of its own, so there
            // is one per strip; otherwise the frame goes into one of three.
            let split = probe::mode() == "splitfb";
            let bufs: Vec<Buf> = if split {
                (0..strips).map(|_| make()).collect::<Result<Vec<_>>>()?
            } else {
                vec![make()?, make()?, make()?]
            };
""",
))

PAIRS.append((
    """                req.add_property(*plane, fb_prop, property::Value::Framebuffer(Some(bufs[0].fb)));
""",
    """                let fb = bufs[if split { i } else { 0 }].fb;
                req.add_property(*plane, fb_prop, property::Value::Framebuffer(Some(fb)));
""",
))

PAIRS.append((
    """            let order = self.order;
            let buf = &self.bufs[self.back];
            let pitch = buffer::Buffer::pitch(&buf.db) as usize;
            let row = self.w as usize * 4;
            let dst = unsafe { std::slice::from_raw_parts_mut(buf.map, buf.len) };
            for y in 0..self.h as usize {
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
            }
""",
    """            let order = self.order;
            let row = self.w as usize * 4;
            // In split mode every plane reads a buffer of its own, so each is
            // filled; otherwise the frame goes into the one buffer the commit
            // below binds, the next in turn.
            let split = probe::mode() == "splitfb";
            let pick = if probe::mode() == "samefb" { 0 } else { self.back };
            let count = if split { self.bufs.len() } else { 1 };
            for n in 0..count {
                let buf = &self.bufs[if split { n } else { pick }];
                let pitch = buffer::Buffer::pitch(&buf.db) as usize;
                let dst = unsafe { std::slice::from_raw_parts_mut(buf.map, buf.len) };
                for y in 0..self.h as usize {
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
                }
            }
""",
))

PAIRS.append((
    """            for &(plane, fb_prop, _) in &self.planes {
                req.add_property(plane, fb_prop, property::Value::Framebuffer(Some(buf.fb)));
            }
""",
    """            for (i, &(plane, fb_prop, _)) in self.planes.iter().enumerate() {
                let fb = self.bufs[if split { i } else { pick }].fb;
                req.add_property(plane, fb_prop, property::Value::Framebuffer(Some(fb)));
            }
""",
))

src = open(SOURCE).read()
if '== "splitfb"' in src:
    print(f"{SOURCE}: the buffers are already bound the two ways")
elif "kmsg from $(cat /proc/uptime)" not in src:
    print(f"{SOURCE}: the probe is not holding anything, so nothing to bind")
else:
    for anchor, more in PAIRS:
        if src.count(anchor) != 1:
            sys.exit(f"{SOURCE}: expected exactly one of {anchor.splitlines()[0].strip()!r}, found {src.count(anchor)}")
    for anchor, more in PAIRS:
        src = src.replace(anchor, more)
    open(SOURCE, "w").write(src)
    print(f"{SOURCE}: the frame goes into one buffer, or into one per strip")
