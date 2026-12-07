#!/usr/bin/env python3
"""Let the commits through on a phone that is told to, and write down what
each one did before it is made.

The commit after the first one that binds the planes ends caihong inside the
driver's blend setup. Nothing is written down of a phone that does not come
back, so where it ends is unknown. This build reads what to do from a file on
the persist partition, and writes the account of each commit there before it
makes it: a commit the phone does not come back from is then told of at the
next start, and three of those stop the commits for good. Whatever the kernel
kept of a death is copied there too, as soon as there is a partition for it.

`/mnt/vendor/persist/skyward-kms-mode` decides:

  plain   (or no file) the frames go where the first commit put them, as now
  commit  three commits a start are let through, to find where they end
  off     nothing is ever committed again
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"

MOD_ANCHOR = """    use std::os::fd::{AsFd, AsRawFd, BorrowedFd};
    use std::time::{Duration, Instant};
"""

MOD_MORE = MOD_ANCHOR + '''
    /// TEMPORARY, while the display is under question: what the frames do is
    /// taken from a file on a partition that outlives a reboot, and what a
    /// commit did is written there before it is made, so that a commit the
    /// phone does not come back from is told of at the next start.
    mod probe {
        use std::fs::{self, OpenOptions};
        use std::io::Write;
        use std::sync::{Mutex, MutexGuard, OnceLock};

        /// What this build does with the frames. No file reads as `plain`.
        const SWITCH: &str = "/mnt/vendor/persist/skyward-kms-mode";

        /// Where it is written down. A line `boot` starts a start, `begin` is
        /// written and flushed before the commit it names, and `end` after it:
        /// a `begin` with no `end` under it is a commit the phone did not come
        /// back from.
        const ACCOUNT: &str = "/mnt/vendor/persist/kms.log";

        /// How many commits one start may make in all.
        const TRIES: u32 = 3;

        /// How many starts a commit may end before the commits stop for good.
        const ENDINGS: u32 = 3;

        static STATE: OnceLock<Mutex<State>> = OnceLock::new();

        struct State {
            /// Whether the frame goes where the first commit put it, and
            /// nothing more is committed.
            plain: bool,
            /// Whether a commit may still be made this start.
            commit: bool,
            made: u32,
        }

        fn state() -> MutexGuard<'static, State> {
            STATE.get_or_init(|| Mutex::new(decide())).lock().unwrap_or_else(|e| e.into_inner())
        }

        /// Whether the frame goes where the first commit put it, and nothing
        /// more is committed.
        pub fn plain() -> bool {
            state().plain
        }

        /// Write down that a commit is about to be made, and flush it, so that
        /// a commit the phone does not come back from is told of next start.
        pub fn begin(said: &str) {
            let mut state = state();
            if !state.commit {
                return;
            }
            if state.made >= TRIES {
                state.commit = false;
                state.plain = true;
                drop(state);
                say(&format!("gave up after {} commits this start", TRIES));
                return;
            }
            state.made += 1;
            say(&format!("begin {} {said}", state.made));
        }

        /// Write down what the commit did.
        pub fn end(said: &str) {
            say(&format!("end {said}"));
        }

        /// Write down anything else worth knowing.
        pub fn said(said: &str) {
            say(said);
        }

        fn say(said: &str) {
            let Ok(mut file) = OpenOptions::new().create(true).append(true).open(ACCOUNT) else { return };
            let _ = writeln!(file, "{said}");
            let _ = file.sync_data();
        }

        /// How many starts ended with a commit begun and never finished, as the
        /// account tells it.
        fn endings() -> u32 {
            let text = fs::read_to_string(ACCOUNT).unwrap_or_default();
            let (mut endings, mut pending) = (0, false);
            for line in text.lines() {
                if line.starts_with("boot ") {
                    if pending {
                        endings += 1;
                        pending = false;
                    }
                } else if line.starts_with("begin ") {
                    pending = true;
                } else if line.starts_with("end ") || line.starts_with("gave up") {
                    pending = false;
                }
            }
            if pending {
                endings += 1;
            }
            endings
        }

        /// A start after a commit the phone did not come back from carries what
        /// the kernel said as it died, where the kernel keeps it: it is copied
        /// where the rest is, and let go, so it is copied once.
        fn dump_pstore() {
            let Ok(entries) = fs::read_dir("/sys/fs/pstore") else { return };
            for entry in entries.flatten() {
                let path = entry.path();
                let Ok(text) = fs::read_to_string(&path) else { continue };
                say(&format!("pstore {} said:\\n{text}", entry.file_name().to_string_lossy()));
                let _ = fs::remove_file(&path);
            }
        }

        fn decide() -> State {
            let mode = fs::read_to_string(SWITCH).map(|text| text.trim().to_string()).unwrap_or_default();
            let endings = endings();
            // A commit is let through only where the file says so, and only
            // while the starts a commit ended are few enough to be worth it.
            let plain = !(mode == "commit" && endings < ENDINGS);
            dump_pstore();
            say(&format!("boot mode={mode:?} plain={plain} endings={endings} tries={}", TRIES));
            State { plain, commit: !plain, made: 0 }
        }
    }
'''

BACK_ANCHOR = """            if PLAIN_SCANOUT {
                self.back = 0;
            }
"""

BACK_MORE = """            if probe::plain() {
                self.back = 0;
            }
"""

PACE_ANCHOR = "            if PLAIN_SCANOUT && self.power == Power::On {\n"

PACE_MORE = "            if probe::plain() && self.power == Power::On {\n"

COMMIT_ANCHOR = """            self.settle()?;
            self.card.atomic_commit(flags, req).context(if self.power == Power::On { "flip" } else { "turn the display on" })?;
"""

COMMIT_MORE = """            let began = Instant::now();
            probe::begin(&format!("{}x{} planes={} on={}", self.w, self.h, self.planes.len(), self.power == Power::On));
            match self.settle() {
                Ok(()) => probe::said(&format!("the frame before came after {} ms", began.elapsed().as_millis())),
                Err(e) => {
                    probe::said(&format!("the frame before never came: {e}"));
                    return Err(e);
                }
            }
            let committed = self.card.atomic_commit(flags, req);
            probe::end(&match &committed {
                Ok(()) => "committed".to_string(),
                Err(e) => format!("refused: {e}"),
            });
            committed.context(if self.power == Power::On { "flip" } else { "turn the display on" })?;
"""

src = open(SOURCE).read()
if "skyward-kms-mode" in src:
    print(f"{SOURCE}: the commits already answer a switch")
else:
    for anchor, name in ((MOD_ANCHOR, "imports"), (BACK_ANCHOR, "scanout"), (PACE_ANCHOR, "pace"), (COMMIT_ANCHOR, "commit")):
        if src.count(anchor) != 1:
            sys.exit(f"{SOURCE}: expected exactly one {name}, found {src.count(anchor)}")
    src = (
        src.replace(MOD_ANCHOR, MOD_MORE)
        .replace(BACK_ANCHOR, BACK_MORE)
        .replace(PACE_ANCHOR, PACE_MORE)
        .replace(COMMIT_ANCHOR, COMMIT_MORE)
    )
    open(SOURCE, "w").write(src)
    print(f"{SOURCE}: the commits answer a switch, and are written down")
