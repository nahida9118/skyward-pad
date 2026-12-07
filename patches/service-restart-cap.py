#!/usr/bin/env python3
"""Leave a program that keeps ending at once ended, instead of starting it forever.

A program is started again whenever it ends, and one that ends within a second
of starting is given a second before it is started again. The credential
service on caihong ends at once, every time: it was started once a second for
as long as the recovery lived, 138 times in 135 seconds, each start a fork, an
exec and a fresh process, and all of it for a program that cannot work here.
After a few such ends it is left ended, with the count in the kernel's log.
"""

import sys

SOURCE = "crates/skyward/src/services.rs"

CONST_OLD = """const RESTART_DELAY: Duration = Duration::from_secs(1);
"""

CONST_NEW = """const RESTART_DELAY: Duration = Duration::from_secs(1);

/// How many times a program that ends within [`RESTART_DELAY`] of starting is
/// started again before it is left ended: one whose hardware never comes up
/// would otherwise be started once a second for as long as the recovery lives.
const RESTARTS_AT_ONCE: u32 = 3;
"""

LOOP_OLD = """fn supervise(s: &Service, who: &Credentials, given: &Given) -> ! {
    loop {
"""

LOOP_NEW = """fn supervise(s: &Service, who: &Credentials, given: &Given) -> ! {
    let mut at_once = 0u32;
    loop {
"""

END_OLD = """        if started.elapsed() < RESTART_DELAY {
            thread::sleep(RESTART_DELAY);
        }
"""

END_NEW = """        if started.elapsed() < RESTART_DELAY {
            at_once += 1;
            if at_once >= RESTARTS_AT_ONCE {
                let _ = skyward_sys::kmsg(&format!(
                    "{}: ended at once {RESTARTS_AT_ONCE} times; leaving it ended",
                    s.path
                ));
                loop {
                    thread::park();
                }
            }
            thread::sleep(RESTART_DELAY);
        } else {
            at_once = 0;
        }
"""

src = open(SOURCE).read()
if "RESTARTS_AT_ONCE" in src:
    print(f"{SOURCE}: a program that keeps ending at once is already left ended")
    sys.exit(0)
for old, name in ((CONST_OLD, "the restart delay"), (LOOP_OLD, "the supervisor's loop"), (END_OLD, "the restart itself")):
    if src.count(old) != 1:
        sys.exit(f"{SOURCE}: expected exactly one {name}")
src = src.replace(CONST_OLD, CONST_NEW).replace(LOOP_OLD, LOOP_NEW).replace(END_OLD, END_NEW)
open(SOURCE, "w").write(src)
print(f"{SOURCE}: a program that keeps ending at once is left ended after {RESTARTS_AT_ONCE} tries")
