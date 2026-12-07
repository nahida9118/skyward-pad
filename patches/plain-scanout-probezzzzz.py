#!/usr/bin/env python3
"""The strip buffer's width, worked out where it is used.

The buffer per strip was asked for with the width of a strip, but that name is
made further down the function, after the buffers: the build stopped at it.
The width is one division, so it is worked out where the buffer is made.

Applied after plain-scanout-probezzzz.py, and only to the line that patch wrote.
"""

SOURCE = "crates/skyward-ui/src/surface.rs"

OLD = """                let db = card.create_dumb_buffer((strip, h), fourcc, 32).context("create dumb buffer")?;
"""
NEW = """                let db = card.create_dumb_buffer((w / layout.mixers, h), fourcc, 32).context("create dumb buffer")?;
"""

src = open(SOURCE).read()
if NEW in src:
    print(f"{SOURCE}: the strip buffer already has its width")
elif OLD not in src:
    print(f"{SOURCE}: the buffer per strip is not here, so nothing to fix")
elif src.count(OLD) != 1:
    raise SystemExit(f"{SOURCE}: the buffer per strip is on {src.count(OLD)} lines, not one")
else:
    src = src.replace(OLD, NEW)
    open(SOURCE, "w").write(src)
    print(f"{SOURCE}: the strip buffer takes its width from where it is made")
