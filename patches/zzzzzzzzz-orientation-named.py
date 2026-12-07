#!/usr/bin/env python3
"""Ask for the default sensors, and take a name and an identity from one reply.

Ten identities came back and all ten were listened to, and the tablet still got
nothing: `SSC listens to all 10 sensors`, then silence. The ten came from an
enumeration that was not narrowed to a default (`default_only = 0`), and this
processor's default set is the one that has the accelerometer in it.

So the query asks for the default set, and a reply that carries the word
"accel" and a pair of words at once picks the sensor outright. Any event that
arrives is written out for the first few, so that "no samples" and "samples
that cannot be read" stop looking the same.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward/src/orientation.rs")

OLD_QUERY = """                    // No data type, no updates, not narrowed to a default:
                    // the whole list comes back, and shows how this
                    // processor lays a SUID reply out.
                    let mut query = Vec::new();
                    bytes(&mut query, 1, b"");
                    query.extend_from_slice(&[0x10, 0, 0x18, 0]);
"""

NEW_QUERY = """                    // No data type and no updates, but narrowed to the
                    // default set: the ten that came back without it carried
                    // no accelerometer, and the default set is the one the
                    // framework would use for turning the screen.
                    let mut query = Vec::new();
                    bytes(&mut query, 1, b"");
                    query.extend_from_slice(&[0x10, 0, 0x18, 1]);
"""

OLD_BLOCK = """                    // Enumerating leaves the data type empty, so these replies
                    // carry the identity and nothing else: there is no word to
                    // match on. Every pair that parses is a candidate, and it
                    // is listened to; the samples then say which one feels
                    // gravity, and only that one is kept from then on.
                    let fields = fields(payload)?;
                    let seen = SEEN.fetch_add(1, Ordering::Relaxed);
                    let mut taken = 0;
"""

NEW_BLOCK = """                    let fields = fields(payload)?;
                    let seen = SEEN.fetch_add(1, Ordering::Relaxed);
                    // A reply that names the sensor and carries its identity
                    // at once leaves nothing to guess.
                    let mut named = false;
                    let mut beside = None;
                    for &(_, wire, value) in fields.iter() {
                        if wire != 2 { continue; }
                        if value == b"accel" { named = true; continue; }
                        if beside.is_none() { beside = sensor_uid(value).ok(); }
                    }
                    if named {
                        let names: Vec<_> = fields.iter()
                            .filter(|&&(_, wire, _)| wire == 2)
                            .map(|&(_, wire, value)| String::from_utf8_lossy(&hex(value)).to_string())
                            .collect();
                        let _ = skyward_sys::kmsg(&format!("SSC names it {names:?}"));
                        if let Some(uid) = beside {
                            self.sensor = Some(uid);
                            self.candidates.clear();
                        }
                    }
                    let mut taken = 0;
"""

OLD_EVENT = """                    if !(self.sensor == Some(uid) || self.candidates.contains(&uid)) { continue; }
                    // Only three axes are a motion sensor; a one-axis event is
                    // skipped rather than taken as the end of the talk.
                    let Ok(sample) = sample else { continue };
"""

NEW_EVENT = """                    if !(self.sensor == Some(uid) || self.candidates.contains(&uid)) { continue; }
                    if EVENTS.fetch_add(1, Ordering::Relaxed) < 3 {
                        let _ = skyward_sys::kmsg(&format!("SSC event for {uid:?}: {} fields, {} bytes", fields.len(), payload.len()));
                    }
                    // Only three axes are a motion sensor; a one-axis event is
                    // skipped rather than taken as the end of the talk.
                    let Ok(sample) = sample else { continue };
"""

OLD_STATIC = """static TOLD_SUBSCRIBED: AtomicBool = AtomicBool::new(false);
"""

NEW_STATIC = """static TOLD_SUBSCRIBED: AtomicBool = AtomicBool::new(false);
/// How many events have arrived: the first few are written out, the rest are
/// not, or the log would fill.
static EVENTS: AtomicUsize = AtomicUsize::new(0);
"""


def once(old: str, new: str, what: str) -> None:
    text = PATH.read_text()
    if new in text:
        print(f"zzzzzzzzz-orientation-named: {what}: already there")
        return
    if text.count(old) != 1:
        sys.exit(f"zzzzzzzzz-orientation-named: {what}: {text.count(old)} matches in {PATH}")
    PATH.write_text(text.replace(old, new, 1))
    print(f"zzzzzzzzz-orientation-named: {what}: applied")


def main() -> None:
    # A later patch asks for the accelerometer by name; it has taken this
    # query over, and neither the old nor the new text is left to match.
    if 'bytes(&mut query, 1, b"accel");' in PATH.read_text():
        print("zzzzzzzzz-orientation-named: query: already there")
    else:
        once(OLD_QUERY, NEW_QUERY, "query")
    if "SSC names it {names:?}" in PATH.read_text():
        print("zzzzzzzzz-orientation-named: block: already there")
    else:
        once(OLD_BLOCK, NEW_BLOCK, "block")
    once(OLD_EVENT, NEW_EVENT, "event")
    once(OLD_STATIC, NEW_STATIC, "static")


if __name__ == "__main__":
    main()
