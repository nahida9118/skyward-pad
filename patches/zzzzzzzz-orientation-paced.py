#!/usr/bin/env python3
"""Send the subscriptions a few per frame, and never drop them all.

Ten subscriptions go out, and the eleventh send says "Try again" (os error 11,
EAGAIN): the phone's QRTR socket takes a handful of sends and then its queue
is full. That one refusal was fatal — the connection was dropped, the socket
closed, and closing it removes every subscription just made — so the next five
seconds repeated: enumerate, subscribe nine times, fail, close. The tablet
never got a sample because it never kept a subscription long enough to get one.

So the identities wait in `pending` and at most three are sent per frame, the
one that fails staying at the front for the next frame. And the wait for a
first sample is longer than the time it takes to get through the list.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward/src/orientation.rs")

OLD_STRUCT = """    /// Every sensor the enumeration named. The replies carry no data type, so
    /// the samples say which one feels gravity.
    candidates: Vec<[u64; 2]>,
"""

NEW_STRUCT = """    /// Every sensor the enumeration named. The replies carry no data type, so
    /// the samples say which one feels gravity.
    candidates: Vec<[u64; 2]>,
    /// Those still to be listened to. The socket takes a few sends and then
    /// says "try again", so they are paced over the frames instead of all at
    /// once.
    pending: Vec<[u64; 2]>,
"""

OLD_OPEN = """        let connection = Self { socket, server: None, sensor: None, candidates: Vec::new(), transaction: 0, heard: now };
"""

NEW_OPEN = """        let connection = Self { socket, server: None, sensor: None, candidates: Vec::new(), pending: Vec::new(), transaction: 0, heard: now };
"""

OLD_BLOCK = """                    let mut taken = 0;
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
"""

NEW_BLOCK = """                    let mut taken = 0;
                    for &(tag, wire, value) in fields.iter() {
                        if wire != 2 { continue; }
                        let Ok(candidate) = sensor_uid(value) else { continue };
                        if candidate == LOOKUP || self.candidates.contains(&candidate) { continue; }
                        self.candidates.push(candidate);
                        self.pending.push(candidate);
                        taken += 1;
                        if seen < 12 {
                            let _ = skyward_sys::kmsg(&format!(
                                "SSC found {seen} {tag}/{wire}:{} {:#018x}:{:#018x}",
                                hex(value), candidate[0], candidate[1]));
                        }
                    }
"""

OLD_READ = """        let mut samples = Vec::new();
        // Bound work per frame even if a driver floods this socket.
"""

NEW_READ = """        let mut samples = Vec::new();
        // A few subscriptions per frame. The socket takes a handful of sends
        // and then says "try again" (EAGAIN); the one that fails stays at the
        // front and goes out next frame. Nothing here may end the connection:
        // closing the socket removes every subscription already made.
        let mut sent = 0;
        while sent < 3 {
            let Some(candidate) = self.pending.first().copied() else { break };
            let mut config = vec![0x0d]; // sns_std_sensor_config.sample_rate
            config.extend_from_slice(&5f32.to_le_bytes());
            if self.request(candidate, 513, &config).is_err() { break; }
            self.pending.remove(0);
            sent += 1;
        }
        if sent > 0 && self.pending.is_empty() && told(&TOLD_SUBSCRIBED) {
            let _ = skyward_sys::kmsg(&format!("SSC listens to all {} sensors", self.candidates.len()));
        }
        // Bound work per frame even if a driver floods this socket.
"""

OLD_TIMEOUT = """        ensure!(now.saturating_sub(self.heard) < 10000, \"SSC stopped reporting acceleration\");
"""

NEW_TIMEOUT = """        ensure!(now.saturating_sub(self.heard) < 25000, \"SSC stopped reporting acceleration\");
"""

OLD_STATICS = """static TOLD_REJECTED: AtomicBool = AtomicBool::new(false);
"""

NEW_STATICS = """static TOLD_REJECTED: AtomicBool = AtomicBool::new(false);
static TOLD_SUBSCRIBED: AtomicBool = AtomicBool::new(false);
"""


OLD_RANGE = """                        None if (6.0..=14.0).contains(&magnitude) => {
"""

NEW_RANGE = """                        // m/s\u00b2 as Android reports it, or g if this
                        // processor does not scale it: either way, the one that
                        // feels gravity is the accelerometer.
                        None if (6.0..=14.0).contains(&magnitude) || (0.5..=1.5).contains(&magnitude) => {
"""


def once(old: str, new: str, what: str) -> None:
    text = PATH.read_text()
    if new in text:
        print(f"zzzzzzzz-orientation-paced: {what}: already there")
        return
    if text.count(old) != 1:
        sys.exit(f"zzzzzzzz-orientation-paced: {what}: {text.count(old)} matches in {PATH}")
    PATH.write_text(text.replace(old, new, 1))
    print(f"zzzzzzzz-orientation-paced: {what}: applied")


def main() -> None:
    if "pending: Vec<[u64; 2]>" in PATH.read_text():
        print("zzzzzzzz-orientation-paced: struct: already there")
    else:
        once(OLD_STRUCT, NEW_STRUCT, "struct")
    once(OLD_OPEN, NEW_OPEN, "open")
    once(OLD_BLOCK, NEW_BLOCK, "block")
    once(OLD_READ, NEW_READ, "read")
    once(OLD_TIMEOUT, NEW_TIMEOUT, "timeout")
    once(OLD_STATICS, NEW_STATICS, "statics")
    once(OLD_RANGE, NEW_RANGE, "range")


if __name__ == "__main__":
    main()
