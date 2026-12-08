#!/usr/bin/env python3
"""The pattern drawn is the pattern sent, once and for all.

The last build sent a fixed "7458" to find out what the secure world made of a
known answer. What it made of it was its own refusal, and the phone's own
verifier was then asked the same question from ColorOS: the pattern is "8569",
which is exactly what the dots the finger traced are called. So the fixed
answer goes, and what is drawn is sent, written down beside it.
"""

import pathlib

UI = pathlib.Path("crates/skyward/src/ui.rs")

OLD = '''                // A build sent to find out what the secure world makes of a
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

NEW = '''                // A pattern goes as the characters of its dots: the system adds
                // '1' to the place each one holds, so the bytes it stretches are
                // the characters one to nine, and so are the ones here.
                {
                    use std::io::Write;
                    if let Ok(mut kept) = std::fs::OpenOptions::new().create(true).append(true).open("/skyward/run/recovery.log") {
                        let _ = writeln!(kept, "pattern: sending {code:?} as {:02x?}", code.as_bytes());
                    }
                }
                let credential = code.into_bytes();'''


def main() -> None:
    text = UI.read_text()
    if NEW in text:
        print("send-drawn: already there")
        return
    if OLD not in text:
        print("send-drawn: no anchor")
        return
    UI.write_text(text.replace(OLD, NEW, 1))
    print("send-drawn: applied")


if __name__ == "__main__":
    main()
