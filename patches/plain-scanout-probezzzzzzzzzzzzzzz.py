#!/usr/bin/env python3
"""Lay an opaque layer on at full strength by moving its pixels, not mixing.

`Canvas::lay` walks every opaque pixel of a layer through `mix` even when the
layer is laid on at all of its strength: at 256 256ths `mix` returns the
layer's own pixel, so the arithmetic writes the frame one pixel at a time to
land on what a row copy lands on at once. The panes of a tablet frame are laid
that way, which is where a frame of it was spending most of its time.

What is laid at less than full strength still mixes, and so does a layer with
any clear pixel in the row.

Applied after plain-scanout-probezzzzzzzzzzzzzz.py.
"""

import sys

SOURCE = "crates/skyward-ui/src/canvas.rs"

src = open(SOURCE).read()
if "if strength >= 256 {\n                    dst.copy_from_slice(src);" in src:
    print(f"{SOURCE}: an opaque layer is already moved whole")
    sys.exit(0)

ANCHOR = """            if src.as_chunks::<4>().0.iter().fold(255, |all, s| all & s[3]) == 255 {
                // Where the layer is opaque, each pixel mixes at the same
                // strength.
"""

MORE = """            if src.as_chunks::<4>().0.iter().fold(255, |all, s| all & s[3]) == 255 {
                // At all of its strength an opaque layer is the frame itself:
                // mixing at 256 256ths hands back the layer's own pixel, so
                // the row is moved as it stands.
                if strength >= 256 {
                    dst.copy_from_slice(src);
                    continue;
                }
                // Where the layer is opaque, each pixel mixes at the same
                // strength.
"""

if src.count(ANCHOR) != 1:
    sys.exit(f"{SOURCE}: expected one opaque branch in lay, found {src.count(ANCHOR)}")

open(SOURCE, "w").write(src.replace(ANCHOR, MORE))
print(f"{SOURCE}: an opaque layer at full strength is moved whole")
