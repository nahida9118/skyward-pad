#!/usr/bin/env python3
"""Take the three extra calls back out of the unlock.

They were sent to tell apart a service that refuses everything from one that
never reaches the comparison. It does compare: the answers came back -38 for a
wrong secret, -30 for a right secret with an unknown handle, and -10020 for a
right secret with the right handle. What they do now is put three wrong answers
against the slot every time the pattern is drawn, which is not something to keep
in a build that is meant to be used.
"""

import pathlib

GATEKEEPER = pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs")

PROBE = '''                // Three more ways in, sent before the one that counts: the
                // same call with a password of zeroes, with the next user, and
                // with a handle of zeroes. A service that compares what it is
                // given answers these differently; one that never gets that
                // far answers them the same as everything else.
                {
                    let zero_password = vec![0u8; password.len()];
                    let zero_handle = vec![0u8; enrolled.len()];
                    for (what, at, handle, secret) in [
                        ("zero password", slot, enrolled, zero_password.as_slice()),
                        ("next user", slot + 1, enrolled, password),
                        ("zero handle", slot, zero_handle.as_slice(), password),
                    ] {
                        use std::io::Write;
                        let line = match device.transact(VERIFY, &ask(at, handle, secret)) {
                            Ok(reply) => {
                                let bytes = reply.bytes();
                                format!("gatekeeper: probe {what} at {at}: reply {} bytes {bytes:02x?}", bytes.len())
                            }
                            Err(e) => format!("gatekeeper: probe {what} at {at}: no reply, {e}"),
                        };
                        if let Ok(mut kept) = std::fs::OpenOptions::new().create(true).append(true).open("/skyward/run/recovery.log") {
                            let _ = writeln!(kept, "{line}");
                        }
                    }
                }
'''


def main() -> None:
    text = GATEKEEPER.read_text()
    if PROBE not in text:
        print("drop-probe: nothing to take out")
        return
    GATEKEEPER.write_text(text.replace(PROBE, "", 1))
    print("drop-probe: taken out")


if __name__ == "__main__":
    main()
