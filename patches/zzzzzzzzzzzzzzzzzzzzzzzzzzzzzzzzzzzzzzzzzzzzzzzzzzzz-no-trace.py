#!/usr/bin/env python3
"""Leave the debug writes off in a build that is handed out.

Three of the lines these builds wrote down are not ones to ship: the pattern
as it is drawn, the place each dot was tapped, and the hash the pattern
stretches to. The last one is enough to find the pattern again offline, and the
first two are the pattern itself.

The writes stay in the source and come back when the file they append to is
there. Without it they open nothing and say nothing. Touching it again is what
to do on a phone that is being looked into:

    adb shell 'touch /skyward/run/.trace'

A reboot takes the file with it, so a phone that starts again is quiet.
"""

import pathlib

# Every place that wrote to the recovery log on the way to the unlock.
SITES = [
    pathlib.Path("crates/skyward/src/ui.rs"),
    pathlib.Path("crates/skyward-crypto/src/gatekeeper.rs"),
    pathlib.Path("crates/skyward-ui/src/app/decrypt.rs"),
]

# It used to make the file if it was not there. Now it only opens one that is,
# and never the one the recovery itself keeps.
OLD = 'std::fs::OpenOptions::new().create(true).append(true).open("/skyward/run/recovery.log")'
NEW = 'std::fs::OpenOptions::new().create(false).append(true).open("/skyward/run/.trace")'


def main() -> None:
    for site in SITES:
        text = site.read_text()
        if NEW in text:
            print(f"no-trace: {site} already quiet")
            continue
        if OLD not in text:
            print(f"no-trace: {site} has nothing to quiet")
            continue
        site.write_text(text.replace(OLD, NEW))
        print(f"no-trace: {site} quiet now")


if __name__ == "__main__":
    main()
