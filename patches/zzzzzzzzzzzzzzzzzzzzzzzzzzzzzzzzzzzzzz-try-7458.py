#!/usr/bin/env python3
"""A build that sends a known answer, to find out what the secure world makes
of it.

The dots drawn came out as the ones one column to the right, so the answer
sent was not the answer the owner's own pattern is. Until the grid is put
right there is only one way to tell whether the rest of the walk is sound: send
the characters of a pattern known to open the phone, and see whether the secure
world takes them. What was drawn is written down beside it, so the build still
says how far the grid is out.

This goes once the walk is known to work.
"""

import pathlib

UI = pathlib.Path("crates/skyward/src/ui.rs")

OLD = '''                // A pattern goes as the characters of its dots: the system adds
                // '1' to the place each one holds, so the bytes it stretches are
                // the characters one to nine, and so are the ones here.
                let credential = code.into_bytes();'''

NEW = '''                // A build sent to find out what the secure world makes of a
                // known answer: what was drawn is written down, and the
                // characters of "7458" go in its place.
                {
                    use std::io::Write;
                    if let Ok(mut kept) = std::fs::OpenOptions::new().create(true).append(true).open("/skyward/run/recovery.log") {
                        let _ = writeln!(kept, "pattern: drawn {code:?} as {:02x?}", code.as_bytes());
                        let _ = writeln!(kept, "pattern: sending 7458 in place of what was drawn");
                    }
                }
                let credential = b"7458".to_vec();'''


def main() -> None:
    text = UI.read_text()
    if NEW in text:
        print("try-7458: already there")
        return
    if OLD not in text:
        print("try-7458: no anchor")
        return
    UI.write_text(text.replace(OLD, NEW, 1))
    print("try-7458: applied")


if __name__ == "__main__":
    main()
