#!/usr/bin/env python3
"""A pattern is places, not digits.

The page hands the dots over as the numbers one to nine, and the code was
taken as the bytes of those characters: 0x31, 0x34, 0x37. The system keeps a
dot as the place it holds -- rows counted from nothing -- so the same figure
gives 0, 3, 6 there. Stretching one and checking the other can only end in
refusal, however right everything around it is.

A code typed out is already the bytes it stands for; only a pattern has to go
back to its places.
"""

import pathlib

UI = pathlib.Path("crates/skyward/src/ui.rs")

OLD = '''            Effect::Unlock { user, code } => {
                ensure!(self.decryptor.is_none(), "the data partition is being opened already");
                let job = decrypt::Job::Unlock { closed: self.closed.clone(), user, credential: code.into_bytes() };
                self.decryptor = Some(Decryptor::start(job)?);
            }'''

NEW = '''            Effect::Unlock { user, code } => {
                ensure!(self.decryptor.is_none(), "the data partition is being opened already");
                // A pattern is places, not digits: the page counts the dots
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
                };
                let job = decrypt::Job::Unlock { closed: self.closed.clone(), user, credential };
                self.decryptor = Some(Decryptor::start(job)?);
            }'''


def main() -> None:
    text = UI.read_text()
    if NEW in text:
        print("pattern-bytes: already there")
        return
    if OLD not in text:
        print("pattern-bytes: no anchor")
        return
    UI.write_text(text.replace(OLD, NEW, 1))
    print("pattern-bytes: applied")


if __name__ == "__main__":
    main()
