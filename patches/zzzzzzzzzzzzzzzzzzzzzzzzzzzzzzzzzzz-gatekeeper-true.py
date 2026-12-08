#!/usr/bin/env python3
"""Number the check fourth, and read the answer the shape it really has.

The interface declares, in this order: taking every credential away, taking one
away, enrolling, checking. Checking is therefore the fourth, and it is the only
one that takes a challenge besides the user and the two runs of bytes. Numbered
one, the call reached the method that takes every credential away, which takes
nothing and answers nothing -- four bytes of status and no more.

What it answers is a verify response of that interface: the note's bytes, how
it went, and how long to wait. The note inside is laid out with its signature
first, then the numbers and the time, which is not the layout the newer world
writes, so both are tried.
"""

import pathlib

GATE = pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs")

OLD_NUMBER = '''/// The method that checks a credential, as each kind numbers its methods:
/// checking is declared first, so it is numbered one. Four is the method that
/// makes a user's credential be forgotten, which is what every try reached.
const VERIFY: u32 = 1;'''

NEW_NUMBER = '''/// The method that checks a credential, as each kind numbers its methods. The
/// interface declares them in this order: every credential taken away, one
/// credential taken away, enrolling, then checking -- so checking is fourth,
/// and the only one that takes a challenge as well as the user and two runs of
/// bytes.
const VERIFY: u32 = 4;'''

OLD_ASK = '''fn ask(slot: u32, enrolled: &[u8], password: &[u8]) -> Parcel {
    let mut call = Parcel::call(INTERFACE);
    call.i32(slot as i32);
    call.blob(enrolled);
    call.blob(password);
    call
}'''

NEW_ASK = '''fn ask(slot: u32, enrolled: &[u8], password: &[u8]) -> Parcel {
    let mut call = Parcel::call(INTERFACE);
    call.i32(slot as i32);
    call.i64(0);
    call.blob(enrolled);
    call.blob(password);
    call
}'''

HEAD = "fn note(read: &mut Reader) -> Result<Token> {"

NEW_NOTE = '''fn note(read: &mut Reader) -> Result<Token> {
    if let Err(e) = status::ok(read) {
        return Err(match status::refused_with(&e) {
            Some(RETRY_TIMEOUT) => e.context("the phone is holding off further tries"),
            Some(_) => e.context("the secure world does not recognise that credential"),
            None => e.context("have the secure world check the credential"),
        });
    }
    // The answer: the note's bytes, how it went, and how long the caller is
    // asked to wait. None of it is framed.
    let raw = read.blob().context("read the note the secure world wrote")?;
    let code = read.i32().context("read how the secure world took the credential")?;
    let wait = read.i32().unwrap_or(0);
    // Written down before it is read: a shape this build does not know still
    // leaves what it was.
    {
        use std::io::Write;
        if let Ok(mut kept) = std::fs::OpenOptions::new().create(true).append(true).open("/skyward/run/recovery.log") {
            let _ = writeln!(kept, "gatekeeper: code {code}, wait {wait}, note {} bytes {:02x?}", raw.len(), raw);
        }
    }
    if code != 0 && code != 1 {
        bail!("the secure world does not recognise that credential, and said {code}");
    }
    match Token::of(&raw) {
        Ok(note) => Ok(note),
        Err(_) => laid_out(&raw),
    }
}

/// A note as the older world lays it out: the signature first, then the
/// numbers it was asked for and when it was written, every one packed.
fn laid_out(raw: &[u8]) -> Result<Token> {
    if raw.len() < 68 {
        bail!("the secure world's note is {} bytes, too few to hold one", raw.len());
    }
    let own = |at: usize| i64::from_le_bytes(raw[at..at + 8].try_into().expect("eight bytes"));
    Ok(Token {
        mac: raw[..32].to_vec(),
        challenge: own(32),
        user: own(40),
        authenticator: own(48),
        kind: i32::from_le_bytes(raw[56..60].try_into().expect("four bytes")),
        when: own(60),
    })
}'''

OLD_TEST = '''        assert_eq!(r.i32().unwrap(), 100_000);
        assert_eq!(r.blob().unwrap(), vec![1; 58]);'''

NEW_TEST = '''        assert_eq!(r.i32().unwrap(), 100_000);
        assert_eq!(r.i64().unwrap(), 0, "no challenge");
        assert_eq!(r.blob().unwrap(), vec![1; 58]);'''


def cut_fn(text: str, head: str):
    if head not in text:
        return None
    start = text.index(head)
    i = text.index("{", start)
    depth = 0
    j = i
    while j < len(text):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return text[:start] + "@@NOTE@@" + text[j + 1:]
        j += 1
    return None


def main() -> None:
    text = GATE.read_text()
    if "fn laid_out(raw: &[u8])" in text:
        print("gatekeeper-true: already there")
        return
    for old, new, tag in ((OLD_NUMBER, NEW_NUMBER, "number"), (OLD_ASK, NEW_ASK, "ask"), (OLD_TEST, NEW_TEST, "test")):
        if old not in text:
            print(f"gatekeeper-true: no anchor for {tag}")
            return
    cut = cut_fn(text, HEAD)
    if cut is None:
        print("gatekeeper-true: no anchor for note")
        return
    text = cut.replace("@@NOTE@@", "\n" + NEW_NOTE + "\n", 1)
    text = text.replace(OLD_NUMBER, NEW_NUMBER, 1)
    text = text.replace(OLD_ASK, NEW_ASK, 1)
    text = text.replace(OLD_TEST, NEW_TEST, 1)
    GATE.write_text(text)
    print("gatekeeper-true: applied")


if __name__ == "__main__":
    main()
