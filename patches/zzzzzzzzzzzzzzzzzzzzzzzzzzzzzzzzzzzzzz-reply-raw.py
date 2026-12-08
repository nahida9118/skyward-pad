#!/usr/bin/env python3
"""The reply from the secure world is written down before it is read.

The note is printed only once its header has been taken, so a reply whose
header is not the shape this build expects leaves nothing behind at all: the
log then shows what was asked and not one word of what came back. Writing the
bytes of the whole reply first means the answer is there whether or not it can
be read.
"""

import pathlib

GATEKEEPER = pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs")

OLD = '''            Gatekeeper::Newer(device) => {
                let reply = device.transact(VERIFY, &ask(slot, enrolled, password)).context(what)?;
                note(&mut reply.read())
            }'''

NEW = '''            Gatekeeper::Newer(device) => {
                let reply = device.transact(VERIFY, &ask(slot, enrolled, password)).context(what)?;
                // The whole reply, before any of it is taken apart: a header
                // this build does not know still leaves what came back.
                {
                    use std::io::Write;
                    if let Ok(mut kept) = std::fs::OpenOptions::new().create(true).append(true).open("/skyward/run/recovery.log") {
                        let bytes = reply.bytes();
                        let _ = writeln!(kept, "gatekeeper: reply {} bytes {:02x?}", bytes.len(), bytes);
                    }
                }
                note(&mut reply.read())
            }'''


def main() -> None:
    text = GATEKEEPER.read_text()
    if NEW in text:
        print("reply-raw: already there")
        return
    if OLD not in text:
        print("reply-raw: no anchor")
        return
    GATEKEEPER.write_text(text.replace(OLD, NEW, 1))
    print("reply-raw: applied")


if __name__ == "__main__":
    main()
