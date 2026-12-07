#!/usr/bin/env python3
"""Listen to every sensor the enumeration named, and let the samples choose.

Enumerating with an empty data type answers with a dozen replies, and each one
carries only the sensor's identity — `2/2:09<lo>11<hi>`, a pair of words with
nothing else in it. There is no data type to match on, so no reply could ever
be recognised as the accelerometer by name.

So every identity that parses is taken as a candidate and listened to at 5 Hz,
and the samples decide: the one that feels about a gravity — between 6 and
14 m/s² — is the accelerometer, and only its samples are kept from then on.
A sensor that refuses to be listened to, or answers with fewer than three
axes, is skipped rather than taken as the end of the conversation.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward/src/orientation.rs")

OLD_STRUCT = """struct Connection {
    socket: OwnedFd,
    server: Option<Address>,
    sensor: Option<[u64; 2]>,
    transaction: u16,
    heard: u64,
}
"""

NEW_STRUCT = """struct Connection {
    socket: OwnedFd,
    server: Option<Address>,
    sensor: Option<[u64; 2]>,
    /// Every sensor the enumeration named. The replies carry no data type, so
    /// the samples say which one feels gravity.
    candidates: Vec<[u64; 2]>,
    transaction: u16,
    heard: u64,
}
"""

OLD_OPEN = """        let connection = Self { socket, server: None, sensor: None, transaction: 0, heard: now };
"""

NEW_OPEN = """        let connection = Self { socket, server: None, sensor: None, candidates: Vec::new(), transaction: 0, heard: now };
"""

OLD_BLOCK = """                if uid == LOOKUP && message == 768 && self.sensor.is_none() {
                    let fields = fields(payload)?;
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
                    let sample = acceleration(payload)?;
                    if told(&TOLD_SAMPLE) {
                        let _ = skyward_sys::kmsg(&format!("SSC first sample {sample:?}"));
                    }
                    samples.push(sample);
                    self.heard = now;
                }
"""

NEW_BLOCK = """                if uid == LOOKUP && message == 768 && self.sensor.is_none() {
                    // Enumerating leaves the data type empty, so these replies
                    // carry the identity and nothing else: there is no word to
                    // match on. Every pair that parses is a candidate, and it
                    // is listened to; the samples then say which one feels
                    // gravity, and only that one is kept from then on.
                    let fields = fields(payload)?;
                    let seen = SEEN.fetch_add(1, Ordering::Relaxed);
                    let mut taken = 0;
                    for &(tag, wire, value) in fields.iter() {
                        if wire != 2 { continue; }
                        let Ok(candidate) = sensor_uid(value) else { continue };
                        if candidate == LOOKUP || self.candidates.contains(&candidate) { continue; }
                        self.candidates.push(candidate);
                        taken += 1;
                        if seen < 12 {
                            let _ = skyward_sys::kmsg(&format!(
                                "SSC listens to {seen} {tag}/{wire}:{} {:#018x}:{:#018x}",
                                hex(value), candidate[0], candidate[1]));
                        }
                        let mut config = vec![0x0d]; // sns_std_sensor_config.sample_rate
                        config.extend_from_slice(&5f32.to_le_bytes());
                        self.request(candidate, 513, &config)?;
                    }
                    if taken == 0 && told(&TOLD_NOUID) {
                        let _ = skyward_sys::kmsg("SSC answered with no sensor identity in it");
                    }
                    if seen == 12 && told(&TOLD_NAMES) {
                        let _ = skyward_sys::kmsg(&format!("SSC has {} sensors", self.candidates.len()));
                    }
                } else if message == 1025 && (self.sensor == Some(uid) || self.candidates.contains(&uid)) {
                    // Only three axes are a motion sensor; a one-axis event is
                    // skipped rather than taken as the end of the talk.
                    let Ok(sample) = acceleration(payload) else { continue };
                    let magnitude = (sample[0]*sample[0] + sample[1]*sample[1] + sample[2]*sample[2]).sqrt();
                    match self.sensor {
                        None if (6.0..=14.0).contains(&magnitude) => {
                            self.sensor = Some(uid);
                            let _ = skyward_sys::kmsg(&format!(
                                "SSC picks {:#018x}:{:#018x} as accel ({magnitude:.1} m/s2)", uid[0], uid[1]));
                        }
                        None => continue,
                        Some(picked) if picked != uid => continue,
                        Some(_) => {}
                    }
                    if told(&TOLD_SAMPLE) {
                        let _ = skyward_sys::kmsg(&format!("SSC first sample {sample:?}"));
                    }
                    samples.push(sample);
                    self.heard = now;
                }
"""

OLD_REJECT = """        if data[0] == 2 && tag == 2 {
            ensure!(value == [0,0,0,0], "SSC rejected a request: {value:?}");
        }
"""

NEW_REJECT = """        if data[0] == 2 && tag == 2 {
            // A sensor may refuse to be listened to; the others still are. A
            // refusal must not take the whole conversation down.
            if value != [0,0,0,0] && told(&TOLD_REJECTED) {
                let _ = skyward_sys::kmsg(&format!("SSC rejected a request: {value:?}"));
            }
        }
"""

OLD_STATICS = """static TOLD_SUBSCRIBED: AtomicBool = AtomicBool::new(false);
"""

NEW_STATICS = """static TOLD_REJECTED: AtomicBool = AtomicBool::new(false);
"""


def once(old: str, new: str, what: str) -> None:
    text = PATH.read_text()
    if new in text:
        print(f"zzzzzz-orientation-candidates: {what}: already there")
        return
    if text.count(old) != 1:
        sys.exit(f"zzzzzz-orientation-candidates: {what}: {text.count(old)} matches in {PATH}")
    PATH.write_text(text.replace(old, new, 1))
    print(f"zzzzzz-orientation-candidates: {what}: applied")


def main() -> None:
    # A later patch paces the sends and rewrites what this one wrote into
    # them: once that is in, there is nothing here left to do.
    if "pending: Vec<[u64; 2]>" in PATH.read_text():
        print("zzzzzz-orientation-candidates: the pacing patch has taken over")
        return
    if "candidates: Vec<[u64; 2]>" in PATH.read_text():
        print("zzzzzz-orientation-candidates: struct: already there")
    else:
        once(OLD_STRUCT, NEW_STRUCT, "struct")
    once(OLD_OPEN, NEW_OPEN, "open")
    once(OLD_BLOCK, NEW_BLOCK, "block")
    once(OLD_REJECT, NEW_REJECT, "reject")
    once(OLD_STATICS, NEW_STATICS, "statics")


if __name__ == "__main__":
    main()
