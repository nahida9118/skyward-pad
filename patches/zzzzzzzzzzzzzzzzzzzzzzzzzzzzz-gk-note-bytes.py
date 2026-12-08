#!/usr/bin/env python3
"""Read the note the way the service hands it over: as bytes, not as a parcelable.

`GatekeeperResponse.data` is a byte array. What it holds is the attestation
the key service wants, written out the way the interface writes one: a version
byte, five fields, a MAC. Skyward read that field as a parcelable of its own --
a presence mark, a length, then the fields -- so the length of the note was
taken as the note, and the MAC that should follow was past the end. The
service had accepted the credential, and the answer still came back as "no
note", which is why it looked like a refusal after everything else was right.

The note is tried as a run of bytes first, and the older reading is kept for
anything that still arrives that way.
"""

import pathlib

GATE = pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs")

OLD = '''    let note = written(read).context("read the note the secure world wrote")?;
    read.go(end)?;
    Ok(note)'''

NEW = '''    // The interface hands the note over as a run of bytes. Read as a
    // parcelable of its own, the length it carries was taken for the note and
    // the MAC after it was never reached.
    let at = read.here();
    let raw = read.blob().context("read the note the secure world wrote")?;
    let note = match Token::of(&raw) {
        Ok(note) => note,
        Err(_) => {
            read.go(at)?;
            written(read).context("read the note the secure world wrote")?
        }
    };
    read.go(end)?;
    Ok(note)'''


def main() -> None:
    text = GATE.read_text()
    if NEW in text:
        print("gk-note-bytes: already there")
        return
    if OLD not in text:
        print("gk-note-bytes: no anchor")
        return
    GATE.write_text(text.replace(OLD, NEW, 1))
    print("gk-note-bytes: applied")


if __name__ == "__main__":
    main()
