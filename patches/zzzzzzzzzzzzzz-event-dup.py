#!/usr/bin/env python3
"""Take out the second print of the same event.

Two prints of one event ended up in the same arm: the paced one that names the
arrival and reads the payload, and an older one that reads `fields`, a name
that is not bound in that scope. The crate has not built since.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward/src/orientation.rs")

DOUBLED = '''                    if EVENTS.fetch_add(1, Ordering::Relaxed) < 3 {
                        let _ = skyward_sys::kmsg(&format!("SSC event for {uid:?}: {} fields, {} bytes", fields.len(), payload.len()));
                    }
'''


def main() -> None:
    text = PATH.read_text()
    if DOUBLED not in text:
        print("zzzzzzzzzzzzzz-event-dup: already there")
        return
    if text.count(DOUBLED) != 1:
        sys.exit(f"zzzzzzzzzzzzzz-event-dup: {text.count(DOUBLED)} matches in {PATH}")
    PATH.write_text(text.replace(DOUBLED, "", 1))
    print("zzzzzzzzzzzzzz-event-dup: applied")


if __name__ == "__main__":
    main()
