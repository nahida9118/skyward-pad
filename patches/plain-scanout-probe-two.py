#!/usr/bin/env python3
"""Count a start the display ended, and say where the flip is waited for.

The first commit the recovery makes returns fine on caihong, and the phone is
gone a moment later, with the flip of that frame never arriving. The account
written by the probe above tells of every commit, but its rule for a death is
a `begin` with no `end` under it, and this death leaves both: the ioctl
returned. So a start is counted as ended when a later frame never came to be
begun, and the wait for the flip says how long it has been waiting, so that a
boot which ends inside that wait is told apart from one that ends earlier.

Applied after plain-scanout-probe.py, whose text it changes; on a tree where
that has not run, there is nothing for it to change.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"

BEGIN_ANCHOR = """        pub fn begin(said: &str) {
            let mut state = state();
            if !state.commit {
                return;
            }
"""

BEGIN_MORE = """        pub fn begin(said: &str) {
            let mut state = state();
            // A frame that reaches this line after another commit watched that
            // commit go through: it is written down, so a start whose commit
            // ended the phone is one with no `alive` in its account.
            if state.made >= 1 {
                say("alive");
            }
            if !state.commit {
                return;
            }
"""

ENDINGS_ANCHOR = """        /// How many starts ended with a commit begun and never finished, as the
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
"""

ENDINGS_MORE = """        /// How many starts a commit ended, as the account tells it: a start
        /// that began a commit and never came to begin another has no `alive`
        /// in what it wrote, whether the commit returned or not.
        fn endings() -> u32 {
            let text = fs::read_to_string(ACCOUNT).unwrap_or_default();
            let (mut endings, mut began, mut alive) = (0, false, false);
            for line in text.lines() {
                if line.starts_with("boot ") {
                    if began && !alive {
                        endings += 1;
                    }
                    began = false;
                    alive = false;
                } else if line.starts_with("begin ") {
                    began = true;
                } else if line.starts_with("alive") {
                    alive = true;
                }
            }
            if began && !alive {
                endings += 1;
            }
            endings
        }
"""

FLIP_ANCHOR = """    fn flipped(card: &Card) -> Result<()> {
        let deadline = Instant::now() + COMMIT_TIMEOUT;
        loop {
            let left = deadline.saturating_duration_since(Instant::now());
"""

FLIP_MORE = """    fn flipped(card: &Card) -> Result<()> {
        let deadline = Instant::now() + COMMIT_TIMEOUT;
        // While the commits are let through, the wait says how long it has
        // been waiting: a start that ends inside this wait is told apart from
        // one that ends before the commit is even made.
        let started = Instant::now();
        let mut told = started;
        loop {
            if !probe::plain() && told.elapsed() >= Duration::from_millis(400) {
                probe::said(&format!("still waiting for the flip, {} ms", started.elapsed().as_millis()));
                told = Instant::now();
            }
            let left = deadline.saturating_duration_since(Instant::now());
"""

src = open(SOURCE).read()
if "still waiting for the flip" in src:
    print(f"{SOURCE}: the wait for the flip already says how long it waits")
elif "skyward-kms-mode" not in src:
    print(f"{SOURCE}: the probe is not here, so nothing to tell")
else:
    for anchor, name in ((BEGIN_ANCHOR, "begin"), (ENDINGS_ANCHOR, "endings"), (FLIP_ANCHOR, "flipped")):
        if src.count(anchor) != 1:
            sys.exit(f"{SOURCE}: expected exactly one {name}, found {src.count(anchor)}")
    src = src.replace(BEGIN_ANCHOR, BEGIN_MORE).replace(ENDINGS_ANCHOR, ENDINGS_MORE).replace(FLIP_ANCHOR, FLIP_MORE)
    open(SOURCE, "w").write(src)
    print(f"{SOURCE}: a start the display ended is counted, and the flip says how long it waits")
