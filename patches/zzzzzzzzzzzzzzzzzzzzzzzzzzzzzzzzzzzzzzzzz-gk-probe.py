#!/usr/bin/env python3
"""Three more ways in, to see whether the secure world compares anything.

Every credential this build has sent — thirty-two bytes of "7458", thirty-two
of "8569", sixty-four of the hash the phone itself would send — came back as
the same twenty bytes. That is what a service that never reaches the
comparison would answer, and also what one that refuses everything would. The
two cannot be told apart from one answer, so this sends three more in the same
unlock: the same call with a password of zeroes, with another user, and with a
handle of zeroes. If all four answers are the same bytes, nothing is being
compared. If any differs, it is.
"""

import pathlib

GATEKEEPER = pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs")

OLD = '''            Gatekeeper::Newer(device) => {
                let reply = device.transact(VERIFY, &ask(slot, enrolled, password)).context(what)?;'''

NEW = '''            Gatekeeper::Newer(device) => {
                // Three more ways in, sent before the one that counts: the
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
                let reply = device.transact(VERIFY, &ask(slot, enrolled, password)).context(what)?;'''


def main() -> None:
    text = GATEKEEPER.read_text()
    if NEW in text:
        print("gk-probe: already there")
        return
    if OLD not in text:
        print("gk-probe: no anchor")
        return
    GATEKEEPER.write_text(text.replace(OLD, NEW, 1))
    print("gk-probe: applied")


if __name__ == "__main__":
    main()
