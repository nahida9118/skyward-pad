#!/usr/bin/env python3
"""Keep the panel in the mode it came up in while the commits are let through.

The first commit the recovery makes on caihong returns fine, and the phone is
gone inside the driver's blend setup a thousandth of a second later. A tenth of
a millisecond before that, the driver sends the panel its switch to 144 Hz, and
the panel's own driver answers `oplus_panel_switch_vid_mode not support`. So a
phone told to let the commits through keeps the mode it came up in, and the
switch to the fastest is left out: one thing at a time.

A phone not told to keeps the fastest, as before.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"

ANCHOR = """        fn to_fastest(&self) -> Result<()> {
            let Some(fastest) = self.fastest else { return Ok(()) };
"""

MORE = """        fn to_fastest(&self) -> Result<()> {
            let Some(fastest) = self.fastest else { return Ok(()) };
            // TEMPORARY, while the display is under question: a phone told to
            // let the commits through keeps the mode it came up in, because
            // the switch to the fastest is the last thing before the death.
            if !probe::plain() {
                return Ok(());
            }
"""

src = open(SOURCE).read()
if "keeps the mode it came up in" in src:
    print(f"{SOURCE}: the fastest is already left out where the commits are let through")
elif "skyward-kms-mode" not in src:
    print(f"{SOURCE}: the probe is not here, so nothing to tell")
else:
    if src.count(ANCHOR) != 1:
        sys.exit(f"{SOURCE}: expected exactly one to_fastest, found {src.count(ANCHOR)}")
    open(SOURCE, "w").write(src.replace(ANCHOR, MORE))
    print(f"{SOURCE}: the fastest is left out where the commits are let through")
