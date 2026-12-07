#!/usr/bin/env python3
"""Show what SSC actually answers, and take a UID written either way.

The sensor is there — "SSC names 1 sensors: accel" — but the subscription that
should follow never comes, so nothing is sampled. The report was read as the
name in field 1 and the UID in field 2, and one of those readings is wrong for
this processor: either the UID is somewhere else, or it is written as varints
where the code only accepted 64-bit words.

So the report is written out field by field, a report that names a sensor
without a readable UID says so, any other message is written out too, and the
UID is taken from either wire type.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward/src/orientation.rs")

OLD_STATIC = """static TOLD_SAMPLE: AtomicBool = AtomicBool::new(false);
"""
NEW_STATIC = """static TOLD_SAMPLE: AtomicBool = AtomicBool::new(false);
static TOLD_NOUID: AtomicBool = AtomicBool::new(false);
static TOLD_OTHER: AtomicBool = AtomicBool::new(false);
"""

HEX_ANCHOR = """fn varint(data: &mut &[u8]) -> Result<u64> {"""

HEX = """fn hex(data: &[u8]) -> String {
    data.iter().map(|byte| format!("{byte:02x}")).collect()
}

fn varint(data: &mut &[u8]) -> Result<u64> {"""

OLD_LOOP = """            for (uid, message, payload) in events(data)? {
                if uid == LOOKUP && message == 768 && self.sensor.is_none() {
                    let fields = fields(payload)?;
                    if told(&TOLD_NAMES) {
                        let names: Vec<_> = fields.iter()
                            .filter(|&&(tag, wire, _)| tag == 1 && wire == 2)
                            .map(|&(_, _, value)| String::from_utf8_lossy(value).into_owned())
                            .collect();
                        let _ = skyward_sys::kmsg(&format!("SSC names {} sensors: {}", names.len(), names.join(", ")));
                    }
                    if !fields.iter().any(|&(tag, wire, value)| tag == 1 && wire == 2 && value == b"accel") { continue; }
                    if let Some(uid) = fields.iter().find_map(|&(tag, wire, value)|
                        (tag == 2 && wire == 2).then(|| sensor_uid(value).ok()).flatten()) {
                        self.sensor = Some(uid);
                        if told(&TOLD_SUBSCRIBED) {
                            let _ = skyward_sys::kmsg(&format!("SSC subscribes to {uid:?}"));
                        }
                        let mut config = vec![0x0d]; // sns_std_sensor_config.sample_rate
                        config.extend_from_slice(&10f32.to_le_bytes());
                        self.request(uid, 513, &config)?;
                    }
                } else if Some(uid) == self.sensor && message == 1025 {
"""

NEW_LOOP = """            for (uid, message, payload) in events(data)? {
                if uid == LOOKUP && message != 768 && message != 1025 && told(&TOLD_OTHER) {
                    let _ = skyward_sys::kmsg(&format!("SSC says {message}: {}", hex(payload)));
                }
                if uid == LOOKUP && message == 768 && self.sensor.is_none() {
                    let fields = fields(payload)?;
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
                        Some(uid) => {
                            self.sensor = Some(uid);
                            if told(&TOLD_SUBSCRIBED) {
                                let _ = skyward_sys::kmsg(&format!("SSC subscribes to {uid:?}"));
                            }
                            let mut config = vec![0x0d]; // sns_std_sensor_config.sample_rate
                            config.extend_from_slice(&10f32.to_le_bytes());
                            self.request(uid, 513, &config)?;
                        }
                        None => {
                            if told(&TOLD_NOUID) {
                                let _ = skyward_sys::kmsg("SSC named a sensor but gave no UID in field 2");
                            }
                        }
                    }
                } else if Some(uid) == self.sensor && message == 1025 {
"""

OLD_WORD = """    let word = |tag| fields.iter().find(|&&(n,w,_)| n == tag && w == 1)
        .map(|&(_,_,v)| u64::from_le_bytes(v.try_into().unwrap())).context("missing sensor UID");
"""
NEW_WORD = """    let word = |tag| fields.iter().find(|&&(n,_,_)| n == tag)
        .and_then(|&(_, wire, value)| match wire {
            0 => { let mut value = value; varint(&mut value).ok() }
            1 => value.try_into().ok().map(u64::from_le_bytes),
            _ => None,
        })
        .context("missing sensor UID");
"""


def once(old: str, new: str, what: str) -> None:
    text = PATH.read_text()
    if new in text:
        print(f"zzzz-orientation-hex: {what}: already there")
        return
    if text.count(old) != 1:
        sys.exit(f"zzzz-orientation-hex: {what}: {text.count(old)} matches in {PATH}")
    PATH.write_text(text.replace(old, new, 1))
    print(f"zzzz-orientation-hex: {what}: applied")


def main() -> None:
    # The same: a later patch takes the reply apart in one piece.
    if "candidates: Vec<[u64; 2]>" in PATH.read_text():
        print("zzzz-orientation-hex: the reply is already taken apart")
        return
    once(OLD_STATIC, NEW_STATIC, "statics")
    once(HEX_ANCHOR, HEX, "hex")
    if "SSC suid {seen}" in PATH.read_text():
        print("zzzz-orientation-hex: loop: already there")
    else:
        once(OLD_LOOP, NEW_LOOP, "loop")
    once(OLD_WORD, NEW_WORD, "word")


if __name__ == "__main__":
    main()
