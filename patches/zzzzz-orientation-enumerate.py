#!/usr/bin/env python3
"""Ask SSC for every sensor at once, and read the reply either way round.

With "accel" asked for by name, the answer was a single field: `1/2:616363656c`
— the word "accel" and nothing else, no UID to subscribe to. Either this
processor puts the data type in field 1 and the UID in field 2, in which case
the UID was simply not sent for a named query, or the query has to be made
without a name and the answer lists every sensor.

So the query names no data type, asks for no updates and is not narrowed to a
default, and every reply is written out (up to twelve) field by field. The
sensor is then whichever reply carries "accel" in any field, and its UID is
whichever other field parses as a pair of words.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward/src/orientation.rs")

OLD_IMPORTS = "use std::sync::atomic::{AtomicBool, Ordering};\n"
NEW_IMPORTS = "use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};\n"

STATIC_ANCHOR = "/// What has been said once already: how far the talk with SSC got. A recovery\n"
STATIC = """/// How many SUID replies have been written out: the list is enumerated once,
/// and a flood of them would fill the kernel log.
static SEEN: AtomicUsize = AtomicUsize::new(0);
/// What has been said once already: how far the talk with SSC got. A recovery
"""

OLD_QUERY = """                    let mut query = Vec::new();
                    bytes(&mut query, 1, b"accel");
                    query.extend_from_slice(&[0x10, 1, 0x18, 1]); // updates, default sensor only
"""
NEW_QUERY = """                    // No data type, no updates, not narrowed to a default:
                    // the whole list comes back, and shows how this
                    // processor lays a SUID reply out.
                    let mut query = Vec::new();
                    bytes(&mut query, 1, b"");
                    query.extend_from_slice(&[0x10, 0, 0x18, 0]);
"""

OLD_BLOCK = """                    let fields = fields(payload)?;
                    if told(&TOLD_NAMES) {
                        let said: Vec<_> = fields.iter()
                            .map(|&(tag, wire, value)| format!("{tag}/{wire}:{}", hex(value)))
                            .collect();
                        let _ = skyward_sys::kmsg(&format!("SSC report: {}", said.join(" ")));
                    }
                    if !fields.iter().any(|&(tag, wire, value)| tag == 1 && wire == 2 && value == b"accel") { continue; }
                    // The UID comes as two words in field 2, written either as
                    // 64-bit fields or as varints.
                    match fields.iter().find_map(|&(tag, wire, value)|
                        (tag == 2 && wire == 2).then(|| sensor_uid(value).ok()).flatten()) {
"""

NEW_BLOCK = """                    let fields = fields(payload)?;
                    let seen = SEEN.fetch_add(1, Ordering::Relaxed);
                    if seen < 12 {
                        let said: Vec<_> = fields.iter()
                            .map(|&(tag, wire, value)| format!("{tag}/{wire}:{}", hex(value)))
                            .collect();
                        let _ = skyward_sys::kmsg(&format!("SSC suid {seen}: {}", said.join(" ")));
                    } else if seen == 12 && told(&TOLD_NAMES) {
                        let _ = skyward_sys::kmsg("SSC has more sensors than were written out");
                    }
                    // Whichever field carries the word is the data type;
                    // whichever other field parses as a pair of words is the
                    // UID, in whichever layout this processor writes it.
                    if !fields.iter().any(|&(_, wire, value)| wire == 2 && value == b"accel") { continue; }
                    match fields.iter().find_map(|&(_, wire, value)|
                        (wire == 2 && value != b"accel").then(|| sensor_uid(value).ok()).flatten()) {
"""


def once(old: str, new: str, what: str) -> None:
    text = PATH.read_text()
    if new in text:
        print(f"zzzzz-orientation-enumerate: {what}: already there")
        return
    if text.count(old) != 1:
        sys.exit(f"zzzzz-orientation-enumerate: {what}: {text.count(old)} matches in {PATH}")
    PATH.write_text(text.replace(old, new, 1))
    print(f"zzzzz-orientation-enumerate: {what}: applied")


def main() -> None:
    # A later patch may have taken the reply apart: the pieces this one
    # writes are gone with it, and the query it writes stays as it left it.
    if "candidates: Vec<[u64; 2]>" in PATH.read_text():
        print("zzzzz-orientation-enumerate: the reply is already taken apart")
        return
    once(OLD_IMPORTS, NEW_IMPORTS, "imports")
    once(STATIC_ANCHOR, STATIC, "static")
    once(OLD_QUERY, NEW_QUERY, "query")
    once(OLD_BLOCK, NEW_BLOCK, "block")


if __name__ == "__main__":
    main()
