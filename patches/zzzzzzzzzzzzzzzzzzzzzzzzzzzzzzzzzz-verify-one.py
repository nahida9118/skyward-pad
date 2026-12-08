#!/usr/bin/env python3
"""Ask the method that checks a credential, not the one that forgets a user.

Methods are numbered from one in the order they are declared, and checking is
declared first: enrolling second, taking every credential away third, taking
one away fourth. The call was numbered four, so every try reached the service
as "forget this user" -- answered quietly when nothing was kept under that
number, and with an error when something was. Neither is a check, and the
refusal never came from the secure world at all.

The newer kind's check takes the user, the handle and the proof. The proof
carries no challenge: the answer brings its own. Its reply is a response of
that interface -- whether one is there, its bytes, how it went, how long to
wait -- and those bytes are written down before they are read, so a shape not
yet understood still leaves its own record.
"""

import pathlib

GATE = pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs")

OLD_NUMBER = '''/// The method that checks a credential, as each kind numbers its methods.
const VERIFY: u32 = 4;'''

NEW_NUMBER = '''/// The method that checks a credential, as each kind numbers its methods:
/// checking is declared first, so it is numbered one. Four is the method that
/// makes a user's credential be forgotten, which is what every try reached.
const VERIFY: u32 = 1;'''

OLD_ASK = '''fn ask(slot: u32, enrolled: &[u8], password: &[u8]) -> Parcel {
    let mut call = Parcel::call(INTERFACE);
    call.i32(slot as i32);
    call.i64(0);
    call.blob(enrolled);
    call.blob(password);
    call
}'''

NEW_ASK = '''fn ask(slot: u32, enrolled: &[u8], password: &[u8]) -> Parcel {
    let mut call = Parcel::call(INTERFACE);
    call.i32(slot as i32);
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
    // A response of the newer kind: whether one is there, its bytes, how it
    // went, and how long the caller is asked to wait.
    let there = read.i32().context("read whether the secure world answered")?;
    if there == 0 {
        bail!("the secure world answered with nothing");
    }
    let raw = read.blob().context("read the note the secure world wrote")?;
    let code = read.i32().context("read how the secure world took the credential")?;
    let wait = read.i64().unwrap_or(0);
    // Written down before it is read: a shape this build does not know yet
    // still leaves what it was.
    {
        use std::io::Write;
        if let Ok(mut kept) = std::fs::OpenOptions::new().create(true).append(true).open("/skyward/run/recovery.log") {
            let _ = writeln!(kept, "gatekeeper: code {code}, wait {wait}, note {} bytes {:02x?}", raw.len(), raw);
        }
    }
    // The note arrives as the bytes of the token itself, or as a structure of
    // its own, depending on how the interface was built.
    let note = match Token::of(&raw) {
        Ok(note) => note,
        Err(_) => {
            let mut inside = Reader::new(&raw);
            written(&mut inside).context("read the note the secure world wrote")?
        }
    };
    if code != 0 {
        bail!("the secure world does not recognise that credential, and said {code}");
    }
    Ok(note)
}'''

OLD_TEST = '''        assert_eq!(r.i32().unwrap(), 100_000);
        assert_eq!(r.i64().unwrap(), 0, "no challenge");
        assert_eq!(r.blob().unwrap(), vec![1; 58]);'''

NEW_TEST = '''        assert_eq!(r.i32().unwrap(), 100_000);
        assert_eq!(r.blob().unwrap(), vec![1; 58]);'''


def cut_fn(text: str, head: str):
    """Remove the function that starts at `head`, by counting its braces."""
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
    if "gatekeeper: code {code}" in text:
        print("verify-one: already there")
        return
    for old, new, tag in ((OLD_NUMBER, NEW_NUMBER, "number"), (OLD_ASK, NEW_ASK, "ask"), (OLD_TEST, NEW_TEST, "test")):
        if old not in text:
            print(f"verify-one: no anchor for {tag}")
            return
    cut = cut_fn(text, HEAD)
    if cut is None:
        print("verify-one: no anchor for note")
        return
    text = cut.replace("@@NOTE@@", "\n" + NEW_NOTE + "\n", 1)
    text = text.replace(OLD_NUMBER, NEW_NUMBER, 1)
    text = text.replace(OLD_ASK, NEW_ASK, 1)
    text = text.replace(OLD_TEST, NEW_TEST, 1)
    GATE.write_text(text)
    print("verify-one: applied")


if __name__ == "__main__":
    main()
