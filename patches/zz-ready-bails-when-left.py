#!/usr/bin/env python3
"""A program the supervising thread gave up on stops holding up the pages.

`services::ready` waited the whole `READY_TIMEOUT` (20 s) for a program to
become what it says it will be, even after `supervise` had started it three
times in a row, watched it end inside a second each time, and parked for
good.  On caihong the gatekeeper service does exactly that (it needs the data
partition's keys, which the loop device will not read), so the first frame
waited 18 of its 31 seconds for a program that was never coming.

The supervising thread now says it gave up, and the wait ends there, once
none of the things it could have become is there.
"""

import pathlib
import sys

PATH = pathlib.Path("crates/skyward/src/services.rs")


def replace_once(text: str, old: str, new: str, what: str) -> str:
    # The new text first: the old one is an anchor a longer text may contain,
    # so on a tree that already has the change it would match again and the
    # change would be written a second time.
    if new in text:
        print(f"zz-ready-bails-when-left: {what}: already there")
        return text
    if old in text:
        print(f"zz-ready-bails-when-left: {what}: applied")
        return text.replace(old, new, 1)
    sys.exit(f"zz-ready-bails-when-left: {what}: neither text found in {PATH}")


def main() -> None:
    text = PATH.read_text()

    text = replace_once(
        text,
        "use std::thread;\n",
        "use std::sync::atomic::{AtomicBool, Ordering};\nuse std::sync::Arc;\nuse std::thread;\n",
        "imports",
    )

    text = replace_once(
        text,
        """        let waiting = s.clone();
        let name = Path::new(&s.path).file_name().map_or_else(|| s.path.clone(), |n| n.to_string_lossy().into_owned());
        thread::Builder::new().name(name).spawn(move || supervise(&s, &who, &given)).context("start a supervising thread")?;
""",
        """        let waiting = s.clone();
        // Whether the supervising thread gave up on the program, which the
        // wait below ends at once rather than at the end of its timeout.
        let left = Arc::new(AtomicBool::new(false));
        let gave_up = Arc::clone(&left);
        let name = Path::new(&s.path).file_name().map_or_else(|| s.path.clone(), |n| n.to_string_lossy().into_owned());
        thread::Builder::new().name(name).spawn(move || supervise(&s, &who, &given, &gave_up)).context("start a supervising thread")?;
""",
        "spawn",
    )

    text = replace_once(
        text,
        "        if let Err(error) = ready(&waiting) {\n",
        "        if let Err(error) = ready(&waiting, &left) {\n",
        "wait call",
    )

    text = replace_once(
        text,
        "fn ready(s: &Service) -> Result<()> {\n",
        "fn ready(s: &Service, left: &AtomicBool) -> Result<()> {\n",
        "ready signature",
    )

    text = replace_once(
        text,
        """        if Instant::now() >= until {
            bail!("{} {waited_on} in {} seconds", s.path, READY_TIMEOUT.as_secs());
        }
""",
        """        // A program the supervising thread left ended will never become
        // what it says it will be, and the pages wait behind this wait: they
        // come up now rather than at the end of the timeout.
        if left.load(Ordering::Relaxed) {
            bail!("{} ended at once {} times and is left ended", s.path, RESTARTS_AT_ONCE);
        }
        if Instant::now() >= until {
            bail!("{} {waited_on} in {} seconds", s.path, READY_TIMEOUT.as_secs());
        }
""",
        "ready loop",
    )

    text = replace_once(
        text,
        "fn supervise(s: &Service, who: &Credentials, given: &Given) -> ! {\n",
        "fn supervise(s: &Service, who: &Credentials, given: &Given, left: &AtomicBool) -> ! {\n",
        "supervise signature",
    )

    text = replace_once(
        text,
        """                loop {
                    thread::park();
                }
""",
        """                left.store(true, Ordering::Relaxed);
                loop {
                    thread::park();
                }
""",
        "supervise park",
    )

    PATH.write_text(text)


if __name__ == "__main__":
    main()
