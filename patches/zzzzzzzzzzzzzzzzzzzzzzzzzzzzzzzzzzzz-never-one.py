#!/usr/bin/env python3
"""Keep the check the fourth, whatever any patch before this one says.

The interface declares its methods in one order: taking every credential away,
taking one away, enrolling, checking. Numbering the check by hand once put it
at one, and one takes every credential away -- it answered success and the
enrolments were gone from the secure world, so the phone could not be unlocked
at all any more.

Nothing here decides anything; it only refuses to leave the number at one.
"""

import pathlib

GATE = pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs")


def main() -> None:
    text = GATE.read_text()
    if "const VERIFY: u32 = 1;" not in text:
        print("never-one: the check is already where it belongs")
        return
    GATE.write_text(text.replace("const VERIFY: u32 = 1;", "const VERIFY: u32 = 4;", 1))
    print("never-one: put the check back at the fourth")


if __name__ == "__main__":
    main()
