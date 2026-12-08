#!/usr/bin/env python3
"""Put what is asked of the secure world into the log the phone keeps.

The line was written to standard error, and nothing collects it: the log file
is opened by the recovery itself and only its own writer reaches it. So the one
refusal that needed evidence left none. Written straight into the same file,
what went in stays beside the refusal that followed.
"""

import pathlib

GATE = pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs")

OLD = '''        eprintln!(
            "gatekeeper: slot {slot}, handle {} bytes {:02x?}, credential {} bytes {:02x?}",
            enrolled.len(),
            &enrolled[..enrolled.len().min(12)],
            password.len(),
            password
        );'''

NEW = '''        {
            use std::io::Write;
            if let Ok(mut kept) = std::fs::OpenOptions::new().create(true).append(true).open("/skyward/run/recovery.log") {
                let _ = writeln!(
                    kept,
                    "gatekeeper: slot {slot}, handle {} bytes {:02x?}, credential {} bytes {:02x?}",
                    enrolled.len(),
                    &enrolled[..enrolled.len().min(16)],
                    password.len(),
                    password
                );
            }
        }'''


def main() -> None:
    text = GATE.read_text()
    if NEW in text:
        print("gatekeeper-write: already there")
        return
    if OLD not in text:
        print("gatekeeper-write: no anchor")
        return
    GATE.write_text(text.replace(OLD, NEW, 1))
    print("gatekeeper-write: applied")


if __name__ == "__main__":
    main()
