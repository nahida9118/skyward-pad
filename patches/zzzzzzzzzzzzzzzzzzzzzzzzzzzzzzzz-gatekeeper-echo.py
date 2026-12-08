#!/usr/bin/env python3
"""Say what is asked of the secure world before asking it.

A refusal carries no reason, so the only way to tell a wrong credential from a
wrong handle is to write down what went in: the slot, the first bytes of the
handle, and every byte of what was stretched for. One drawing then answers two
questions at once -- whether the dots left the page as places, and whether the
handle is the one this phone enrolled.
"""

import pathlib

GATE = pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs")

OLD = '''        let what = "have the secure world check the credential";
        match self {'''

NEW = '''        let what = "have the secure world check the credential";
        eprintln!(
            "gatekeeper: slot {slot}, handle {} bytes {:02x?}, credential {} bytes {:02x?}",
            enrolled.len(),
            &enrolled[..enrolled.len().min(12)],
            password.len(),
            password
        );
        match self {'''


def main() -> None:
    text = GATE.read_text()
    if NEW in text:
        print("gatekeeper-echo: already there")
        return
    if OLD not in text:
        print("gatekeeper-echo: no anchor")
        return
    GATE.write_text(text.replace(OLD, NEW, 1))
    print("gatekeeper-echo: applied")


if __name__ == "__main__":
    main()
