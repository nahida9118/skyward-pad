#!/usr/bin/env python3
"""Say whether the builds that are handed out still write down the pattern.

`no-trace` turns the writes off by opening a file that is not there. A patch
added later that puts the old line back would turn them on again, quietly, and
the first anyone would know is a pattern in a log they handed out. This prints
what is true now and changes nothing.
"""

import pathlib

SITES = [
    pathlib.Path("crates/skyward/src/ui.rs"),
    pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs"),
    pathlib.Path("crates/skyward-ui/src/app/decrypt.rs"),
]

WET = 'std::fs::OpenOptions::new().create(true).append(true).open("/skyward/run/recovery.log")'
QUIET = 'std::fs::OpenOptions::new().create(false).append(true).open("/skyward/run/.trace")'


def main() -> None:
    for site in SITES:
        if not site.exists():
            print(f"quiet-guard: {site} is gone, which this does not know how to read")
            continue
        text = site.read_text()
        wet = text.count(WET)
        quiet = text.count(QUIET)
        if wet:
            print(f"quiet-guard: {site} writes to the recovery log in {wet} place(s) -- a build handed out would keep the pattern")
        else:
            print(f"quiet-guard: {site} quiet in {quiet} place(s)")


if __name__ == "__main__":
    main()
