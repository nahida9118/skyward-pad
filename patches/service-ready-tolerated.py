#!/usr/bin/env python3
"""Let the other programs start when one never becomes what it says it will be.

The programs are started in order, and one that names what it will be ready
with holds up those after it until it is. That hold-up was fatal: the start
returned the failure, and every program after the one that never got ready
was never started at all. On caihong the credential service cannot come up
(its key service is there, its own registration is not), so the cap on the
clusters that stood last was never run while the phone sat at 95 °C.

init does not wait this way: a program that never says it is ready leaves the
ones after it to start anyway. Here it says so in the kernel's log and goes on.
"""

import sys

SOURCE = "crates/skyward/src/services.rs"

OLD = """        ready(&waiting)?;
"""

NEW = """        // A program that never becomes what it says it will be is said so in
        // the log and left holding up nothing: as init starts the ones after
        // it, so does this.
        if let Err(error) = ready(&waiting) {
            skyward_sys::kmsg(&format!("{error:#}"))?;
        }
"""

src = open(SOURCE).read()
if "if let Err(error) = ready(&waiting)" in src:
    print(f"{SOURCE}: a program that is never ready holds up nothing")
    sys.exit(0)
if src.count(OLD) != 1:
    sys.exit(f"{SOURCE}: expected exactly one place that waits for a program to be ready")
open(SOURCE, "w").write(src.replace(OLD, NEW))
print(f"{SOURCE}: a program that is never ready no longer holds up the rest")
