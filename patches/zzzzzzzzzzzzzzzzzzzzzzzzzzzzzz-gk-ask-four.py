#!/usr/bin/env python3
"""Put the user number back in the call: the interface does carry it.

Dropping it made the service read the challenge where the number should be and
then a length where the handle began. That length was taken from the wrong
bytes and came out enormous, so the driver refused the call outright -- error
-12, no memory. A call that cannot even be read is not a call the secure world
refused; the refusal with -1 was a real answer, and the number belongs there.

What was wrong was not the number but the note: it arrives as a run of bytes,
and that is read now.
"""

import pathlib

GATE = pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs")

OLD_ASK = '''fn ask(_slot: u32, enrolled: &[u8], password: &[u8]) -> Parcel {
    let mut call = Parcel::call(INTERFACE);
    call.i64(0);'''

NEW_ASK = '''fn ask(slot: u32, enrolled: &[u8], password: &[u8]) -> Parcel {
    let mut call = Parcel::call(INTERFACE);
    call.i32(slot as i32);
    call.i64(0);'''

OLD_TEST = '''        assert_eq!(r.string().unwrap(), INTERFACE);
        assert_eq!(r.i64().unwrap(), 0, "no challenge");'''

NEW_TEST = '''        assert_eq!(r.string().unwrap(), INTERFACE);
        assert_eq!(r.i32().unwrap(), 100_000);
        assert_eq!(r.i64().unwrap(), 0, "no challenge");'''


def main() -> None:
    text = GATE.read_text()
    if NEW_ASK in text:
        print("gk-ask-four: already there")
        return
    if OLD_ASK not in text:
        print("gk-ask-four: no anchor")
        return
    text = text.replace(OLD_ASK, NEW_ASK, 1)
    text = text.replace(OLD_TEST, NEW_TEST, 1)
    GATE.write_text(text)
    print("gk-ask-four: applied")


if __name__ == "__main__":
    main()
