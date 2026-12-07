#!/usr/bin/env python3
"""A frame that is late no longer ends the page.

The frame after the mode set went through and the page after it waited for that
frame's flip for two seconds, never got it, and gave up the page: the screen
kept what it had, and with nothing reading the touch it stopped answering. A
flip that comes late is worth telling of and carrying on from, so this makes the
wait say so and go on, and lets a start make enough frames to tell whether they
keep reaching the panel without a flip ever coming.

Applied after plain-scanout-probezzzzz.py.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"

PAIRS = [
    (
        """        const TRIES: u32 = 3;
""",
        """        const TRIES: u32 = 40;
""",
    ),
    (
        """                Err(e) => {
                    probe::said(&format!("the frame before never came: {e}"));
                    return Err(e);
                }
""",
        """                Err(e) => {
                    probe::said(&format!("the frame before never came, going on: {e}"));
                    self.flipping = false;
                }
""",
    ),
    (
        """            if state.made >= TRIES {
                state.commit = false;
                state.plain = true;
""",
        """            if state.made >= TRIES {
                state.commit = false;
                // A frame per strip goes into buffers of its own, one strip
                // wide: the plain path writes a whole row into the first of
                // them and would run past its end.
                let strips = state.mode == "strips";
                state.plain = !strips;
""",
    ),
]

src = open(SOURCE).read()
if "never came, going on" in src:
    print(f"{SOURCE}: a frame that is late is already gone on from")
else:
    for anchor, more in PAIRS:
        if src.count(anchor) != 1:
            sys.exit(f"{SOURCE}: expected one of {anchor.splitlines()[0].strip()!r}, found {src.count(anchor)}")
    for anchor, more in PAIRS:
        src = src.replace(anchor, more)
    open(SOURCE, "w").write(src)
    print(f"{SOURCE}: a late frame is told of and gone on from, and a start makes forty")
