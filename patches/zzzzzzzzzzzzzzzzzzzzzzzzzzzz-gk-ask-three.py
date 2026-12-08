#!/usr/bin/env python3
"""Ask the credential service the way its interface is written.

`android.hardware.gatekeeper.IGatekeeper` has no user number among the fields
of `verify`: the call is a challenge, the handle, and what was typed. Which
user is being checked is carried by the handle itself, so a phone with one
handle for the lock screen and another for the secret behind it needs no
number in the call.

Skyward put a number in front of the challenge. The service reads fields in
order, so the challenge came out as that number, the handle came out as
nothing, and the typed bytes came out where the handle belonged. Whatever was
typed, the answer could only be -1.

The number still names which handle to read; it just does not travel.
"""

import pathlib

GATE = pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs")

OLD_ASK = '''fn ask(slot: u32, enrolled: &[u8], password: &[u8]) -> Parcel {
    let mut call = Parcel::call(INTERFACE);
    call.i32(slot as i32);
    call.i64(0);'''

NEW_ASK = '''fn ask(_slot: u32, enrolled: &[u8], password: &[u8]) -> Parcel {
    let mut call = Parcel::call(INTERFACE);
    call.i64(0);'''

OLD_TEST = '''        assert_eq!(r.string().unwrap(), INTERFACE);
        assert_eq!(r.i32().unwrap(), 100_000);
        assert_eq!(r.i64().unwrap(), 0, "no challenge");'''

NEW_TEST = '''        assert_eq!(r.string().unwrap(), INTERFACE);
        assert_eq!(r.i64().unwrap(), 0, "no challenge");'''


def main() -> None:
    text = GATE.read_text()
    if NEW_ASK in text:
        print("gk-ask-three: already there")
        return
    if OLD_ASK not in text:
        print("gk-ask-three: no anchor")
        return
    text = text.replace(OLD_ASK, NEW_ASK, 1)
    text = text.replace(OLD_TEST, NEW_TEST, 1)
    GATE.write_text(text)
    print("gk-ask-three: applied")


if __name__ == "__main__":
    main()
