#!/usr/bin/env python3
"""A pattern goes as the characters of its dots, which is what the system uses.

The system serialises a pattern with patternToByteArray, and that adds '1' to
the place each dot holds: a dot at the top left becomes the character '1', not
the number zero. byteArrayToPattern subtracts '1' again on the way back. The
bytes stretched are therefore the characters of the dots, one to nine.

An earlier change read them as places counted from zero. The same figure then
gave 0,3,6,2 instead of '7','4','5','8', and no answer but a refusal could
follow. A pattern is typed after all: it is the characters that are kept.
"""

import pathlib

UI = pathlib.Path("crates/skyward/src/ui.rs")

OLD = '''                // A pattern is places, not digits: the page counts the dots
                // one to nine, the system counts them from nothing across the
                // rows. Sent as characters, the bytes stretched are the bytes
                // of the characters, and no answer but a refusal can come.
                let pattern = matches!(&self.app.state.data, Data::Locked { keys: Keys::Pattern, .. });
                let credential = if pattern {
                    let mut places = code.into_bytes();
                    for place in places.iter_mut() {
                        *place -= b'1';
                    }
                    places
                } else {
                    code.into_bytes()
                };'''

NEW = '''                // A pattern goes as the characters of its dots: the system adds
                // '1' to the place each one holds, so the bytes it stretches are
                // the characters one to nine, and so are the ones here.
                let credential = code.into_bytes();'''


def main() -> None:
    text = UI.read_text()
    if NEW in text:
        print("pattern-ascii: already there")
        return
    if OLD not in text:
        print("pattern-ascii: no anchor")
        return
    UI.write_text(text.replace(OLD, NEW, 1))
    print("pattern-ascii: applied")


if __name__ == "__main__":
    main()
