#!/usr/bin/env python3
"""Let a frame of the page write to the same account the commits do.

The account's own writer lives inside the probe module, which is private to
`kms`: a frame drawn in `app::draw`, or the loop in `skyward`, cannot name it.
This puts one public way in, so the page and the frame can say what they cost
where the commit meter lines already go.

Applied after plain-scanout-probezzzzzzzzzzzz.py.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"

src = open(SOURCE).read()
if "\n    pub fn said(said: &str) {\n" in src:
    print(f"{SOURCE}: the account is already open to a frame")
    sys.exit(0)

ANCHOR = """    /// TEMPORARY, while the display is under question: what the frames do is
    /// taken from a file on a partition that outlives a reboot, and what a
    /// commit did is written there before it is made, so that a commit the
    /// phone does not come back from is told of at the next start.
    mod probe {
"""

MORE = """    /// Write a line to the account, for a frame that counted something of its
    /// own: the same file the commits are told of.
    pub fn said(said: &str) {
        probe::said(said);
    }

""" + ANCHOR

if src.count(ANCHOR) != 1:
    sys.exit(f"{SOURCE}: expected one probe module, found {src.count(ANCHOR)}")

open(SOURCE, "w").write(src.replace(ANCHOR, MORE))
print(f"{SOURCE}: the account is open to a frame")
