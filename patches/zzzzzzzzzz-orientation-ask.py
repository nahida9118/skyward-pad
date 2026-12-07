#!/usr/bin/env python3
"""Ask for the accelerometer by name, and keep listening for its identity.

Narrowed to the default set, one identity comes back and it is the dummy
`0x1111…`. Unnarrowed, ten come back and none of them answers when listened
to. The one query not yet kept open is the first one: "accel" by name. It was
answered with the word and no identity — but it asked for updates, and SSC
answers such a query first with "nothing yet" and with the identity later,
once the sensor processor has registered its sensors. That later reply was
never seen, because the connection was torn down every five seconds.

So the query asks for "accel" with updates, and every reply is written out for
the first twelve, with or without an identity in it.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward/src/orientation.rs")

OLD_QUERY = """                    // No data type and no updates, but narrowed to the
                    // default set: the ten that came back without it carried
                    // no accelerometer, and the default set is the one the
                    // framework would use for turning the screen.
                    let mut query = Vec::new();
                    bytes(&mut query, 1, b"");
                    query.extend_from_slice(&[0x10, 0, 0x18, 1]);
"""

NEW_QUERY = """                    // "accel" by name, with updates: SSC answers at once
                    // with "nothing yet" when the sensor processor is still
                    // registering its sensors, and with the identity later.
                    let mut query = Vec::new();
                    bytes(&mut query, 1, b"accel");
                    query.extend_from_slice(&[0x10, 1, 0x18, 0]);
"""

OLD_SEEN = """                    let seen = SEEN.fetch_add(1, Ordering::Relaxed);
                    // A reply that names the sensor and carries its identity
                    // at once leaves nothing to guess.
"""

NEW_SEEN = """                    let seen = SEEN.fetch_add(1, Ordering::Relaxed);
                    if seen < 12 {
                        let said: Vec<_> = fields.iter()
                            .map(|&(tag, wire, value)| format!("{tag}/{wire}:{}", hex(value)))
                            .collect();
                        let _ = skyward_sys::kmsg(&format!("SSC reply {seen} after {} ms: {}", now, said.join(" ")));
                    }
                    // A reply that names the sensor and carries its identity
                    // at once leaves nothing to guess.
"""


def once(old: str, new: str, what: str) -> None:
    text = PATH.read_text()
    if new in text:
        print(f"zzzzzzzzzz-orientation-ask: {what}: already there")
        return
    if text.count(old) != 1:
        sys.exit(f"zzzzzzzzzz-orientation-ask: {what}: {text.count(old)} matches in {PATH}")
    PATH.write_text(text.replace(old, new, 1))
    print(f"zzzzzzzzzz-orientation-ask: {what}: applied")


def main() -> None:
    once(OLD_QUERY, NEW_QUERY, "query")
    once(OLD_SEEN, NEW_SEEN, "seen")


if __name__ == "__main__":
    main()
