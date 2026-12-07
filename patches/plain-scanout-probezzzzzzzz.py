#!/usr/bin/env python3
"""Where a plain frame's time goes.

Nothing the frame does changes: it only writes down, every thirtieth frame,

  meter: surface fourcc=... swizzle=... strips=... planes=...
        which of the four 32-bit RGB formats the primary planes took, and
        whether putting a frame in it has to swap red and blue pixel by pixel

  meter: copy N us for M bytes, frame K at T ms, interval U us
        what the copy into the buffer the panel reads cost, and how far
        apart the frames are going

  meter: compose N us, whole frame M ms
        what drawing the page cost, apart from the copy

Applied after plain-scanout-probezzzzzzz.py.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"
SCREEN = "crates/skyward/src/ui.rs"

PAIRS = []

PAIRS.append((SOURCE, """            let (fourcc, order) = pick
                .into_iter()
                .find(|(f, _)| candidates.iter().all(|c| c.1.contains(&(*f as u32))))
                .ok_or_else(|| anyhow!("the primary planes share none of the 32-bit RGB formats"))?;
""",
"""            let (fourcc, order) = pick
                .into_iter()
                .find(|(f, _)| candidates.iter().all(|c| c.1.contains(&(*f as u32))))
                .ok_or_else(|| anyhow!("the primary planes share none of the 32-bit RGB formats"))?;
            probe::said(&format!(
                "meter: surface fourcc={:#x} swizzle={} strips={} planes={}",
                fourcc as u32,
                matches!(&order, Order::Bgra),
                strips,
                candidates.len()
            ));
"""))

PAIRS.append((SOURCE, """        fn present(&mut self, canvas: &Canvas) -> Result<()> {
            if (canvas.w, canvas.h) != (self.w, self.h) {
                return Err(anyhow!("canvas {}x{} does not match the display {}x{}", canvas.w, canvas.h, self.w, self.h));
            }
""",
"""        fn present(&mut self, canvas: &Canvas) -> Result<()> {
            if (canvas.w, canvas.h) != (self.w, self.h) {
                return Err(anyhow!("canvas {}x{} does not match the display {}x{}", canvas.w, canvas.h, self.w, self.h));
            }
            let copy_start = std::time::Instant::now();
"""))

PAIRS.append((SOURCE, """            // Temporary, with PLAIN_SCANOUT: nothing is committed, and the
            // frame already written above is what the panel shows.
""",
"""            let copy_us = copy_start.elapsed().as_micros() as u64;
            // Temporary, with PLAIN_SCANOUT: nothing is committed, and the
            // frame already written above is what the panel shows.
"""))

PAIRS.append((SOURCE, """                if last != 0 && now > last && now - last < pace {
                    std::thread::sleep(std::time::Duration::from_micros(pace - (now - last)));
                }
                return Ok(());
""",
"""                if last != 0 && now > last && now - last < pace {
                    std::thread::sleep(std::time::Duration::from_micros(pace - (now - last)));
                }
                static METERED: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
                let counted = METERED.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                if counted % 30 == 0 {
                    probe::said(&format!(
                        "meter: copy {} us for {} bytes, frame {} at {} ms, interval {} us",
                        copy_us,
                        row * self.h as usize,
                        counted,
                        pace / 1000,
                        if last == 0 { 0 } else { now - last }
                    ));
                }
                return Ok(());
"""))

PAIRS.append((SCREEN, """                } else {
                    self.app.compose(&mut self.screen, &self.fonts, &self.info, &self.shown_clock, now);
                    present(&mut self.surface, &self.screen, self.rotation, &mut self.native)?;
                }
""",
"""                } else {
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
"""))

texts = {SOURCE: open(SOURCE).read(), SCREEN: open(SCREEN).read()}
if "meter: " in texts[SOURCE]:
    print(f"{SOURCE}: a frame already says where its time went")
else:
    for path, anchor, more in PAIRS:
        found = texts[path].count(anchor)
        if found != 1:
            sys.exit(f"{path}: expected one of {anchor.splitlines()[0].strip()!r}, found {found}")
    for path, anchor, more in PAIRS:
        texts[path] = texts[path].replace(anchor, more)
    for path, text in texts.items():
        open(path, "w").write(text)
    print("a plain frame says where its time went")
