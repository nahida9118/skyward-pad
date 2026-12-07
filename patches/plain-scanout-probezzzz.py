#!/usr/bin/env python3
"""A frame that really binds other framebuffers, one per strip.

The two experiments before this one both turned out to bind what the mode set
had already bound, so neither made a frame that changes anything: the commit
went through and no flip came, because there was nothing to flip to. The frame
that does change the binding is the one that ends the phone in the blend setup,
and it does so with all four planes sharing one framebuffer.

  strips   every plane owns two buffers of its own, one strip wide. The mode set
           binds the first set, the frame after it binds the second: the binding
           really changes, and no two planes share a framebuffer.

Applied after plain-scanout-probezzz.py; on a tree where that has not run, there
is nothing for it to change.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"

PAIRS = []

PAIRS.append((
    """            let commits = matches!(mode.as_str(), "commit" | "samefb" | "splitfb");
""",
    """            let commits = matches!(mode.as_str(), "commit" | "samefb" | "splitfb" | "strips");
""",
))

PAIRS.append((
    """            let split = probe::mode() == "splitfb";
            let bufs: Vec<Buf> = if split {
""",
    """            let split = probe::mode() == "splitfb";
            let strips_mode = probe::mode() == "strips";
            let make_strip = || -> Result<Buf> {
                let db = card.create_dumb_buffer((strip, h), fourcc, 32).context("create dumb buffer")?;
                let fb = card.add_planar_framebuffer(&Planar(&db), FbCmd2Flags::empty()).context("add framebuffer")?;
                let len = buffer::Buffer::pitch(&db) as usize * h as usize;
                let offset = drm_ffi::mode::dumbbuffer::map(card.as_fd(), buffer::Buffer::handle(&db).into(), 0, 0).context("map dumb buffer")?.offset;
                let fd = card.as_fd().as_raw_fd();
                let map = unsafe { libc::mmap(std::ptr::null_mut(), len, libc::PROT_READ | libc::PROT_WRITE, libc::MAP_SHARED, fd, offset as libc::off_t) };
                if map == libc::MAP_FAILED {
                    return Err(std::io::Error::last_os_error()).context("mmap dumb buffer");
                }
                Ok(Buf { db, fb, map: map.cast(), len })
            };
            let bufs: Vec<Buf> = if strips_mode {
                (0..strips * 2).map(|_| make_strip()).collect::<Result<Vec<_>>>()?
            } else if split {
""",
))

PAIRS.append((
    """                let fb = bufs[if split { i } else { 0 }].fb;
""",
    """                let fb = bufs[if split || strips_mode { i } else { 0 }].fb;
                let src_x = if strips_mode { 0 } else { x };
""",
))

PAIRS.append((
    """                req.add_property(*plane, props.handle("SRC_X")?, property::Value::UnsignedRange((x as u64) << 16));
""",
    """                req.add_property(*plane, props.handle("SRC_X")?, property::Value::UnsignedRange((src_x as u64) << 16));
""",
))

PAIRS.append((
    """            let order = self.order;
            let row = self.w as usize * 4;
            // In split mode every plane reads a buffer of its own, so each is
""",
    """            let order = self.order;
            let row = self.w as usize * 4;
            if probe::mode() == "strips" {
                // Each plane owns two buffers of its own, one strip wide, and
                // reads only its own columns: the frame after the mode set
                // binds the other set, so the binding really changes.
                let planes = self.planes.len().max(1);
                let cols = self.w as usize / planes;
                let set = self.back % 2 * planes;
                for n in 0..planes {
                    let buf = &self.bufs[set + n];
                    let pitch = buffer::Buffer::pitch(&buf.db) as usize;
                    let dst = unsafe { std::slice::from_raw_parts_mut(buf.map, buf.len) };
                    let x0 = n * cols * 4;
                    for y in 0..self.h as usize {
                        let src = &canvas.data[y * row + x0..y * row + x0 + cols * 4];
                        let out = &mut dst[y * pitch..y * pitch + cols * 4];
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
            } else {
            // In split mode every plane reads a buffer of its own, so each is
""",
))

PAIRS.append((
    """            // Temporary, with PLAIN_SCANOUT: nothing is committed, and the
            // frame already written above is what the panel shows.
""",
    """            }
            // Temporary, with PLAIN_SCANOUT: nothing is committed, and the
            // frame already written above is what the panel shows.
""",
))

PAIRS.append((
    """            for (i, &(plane, fb_prop, _)) in self.planes.iter().enumerate() {
                let fb = self.bufs[if split { i } else { pick }].fb;
                req.add_property(plane, fb_prop, property::Value::Framebuffer(Some(fb)));
            }
""",
    """            for (i, &(plane, fb_prop, _)) in self.planes.iter().enumerate() {
                let fb = if probe::mode() == "strips" {
                    self.bufs[self.back % 2 * self.planes.len().max(1) + i].fb
                } else if probe::mode() == "splitfb" {
                    self.bufs[i].fb
                } else if probe::mode() == "samefb" {
                    self.bufs[0].fb
                } else {
                    self.bufs[self.back].fb
                };
                req.add_property(plane, fb_prop, property::Value::Framebuffer(Some(fb)));
            }
""",
))

PAIRS.append((
    """            self.back = (self.back + 1) % self.bufs.len();
""",
    """            let sets = if probe::mode() == "strips" { 2 } else { self.bufs.len() };
            self.back = (self.back + 1) % sets;
""",
))

src = open(SOURCE).read()
if '"strips"' in src:
    print(f"{SOURCE}: a frame already binds one buffer per strip")
elif '== "splitfb"' not in src:
    print(f"{SOURCE}: the buffers are not bound two ways yet, so nothing to add")
else:
    for anchor, more in PAIRS:
        if src.count(anchor) != 1:
            sys.exit(f"{SOURCE}: expected exactly one of {anchor.splitlines()[0].strip()!r}, found {src.count(anchor)}")
    for anchor, more in PAIRS:
        src = src.replace(anchor, more)
    open(SOURCE, "w").write(src)
    print(f"{SOURCE}: the frame after the mode set binds the other set, one buffer per strip")
