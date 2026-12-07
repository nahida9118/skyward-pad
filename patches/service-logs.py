#!/usr/bin/env python3
"""Keep what each program the recovery starts says of itself.

Every program's streams were /dev/null, so a program that ended at once said
why nowhere: that the vendor's own programs could not link against the vndk
bundle took catching their stderr by hand to find. One file for both streams,
named after the program, written in the order the program wrote them.
"""

import sys

SERVICES = "crates/skyward/src/services.rs"

OLD = '''    let mut cmd = Command::new(&s.path);
    cmd.args(&s.args).current_dir("/").stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null());
'''

NEW = '''    let mut cmd = Command::new(&s.path);
    // What the program says of itself goes to a file named after it, beside
    // the recovery's log. A program that ends at once has nowhere else to
    // say why, and reproducing its start by hand is what finding that out
    // used to take.
    let (says, says_after) = spoken(s);
    cmd.args(&s.args).current_dir("/").stdin(Stdio::null()).stdout(says).stderr(says_after);
'''

HELPER_ANCHOR = '''/// Start the program, wait until it ends and give how it ended.
fn to_its_end('''

HELPER = '''/// Where what a program says of itself is kept, named after the program.
const SPOKEN: &str = "/skyward";

/// The streams a program's own words go to: one file for both of them, named
/// after the program, so that the order it wrote them in is kept. A file that
/// cannot be made leaves the streams where init leaves them.
fn spoken(s: &Service) -> (Stdio, Stdio) {
    let name = s.path.rsplit('/').next().filter(|name| !name.is_empty()).unwrap_or("program");
    let made = std::fs::File::create(Path::new(SPOKEN).join(format!("{name}.log"))).and_then(|file| file.try_clone().map(|other| (file, other)));
    match made {
        Ok((out, err)) => (Stdio::from(out), Stdio::from(err)),
        Err(_) => (Stdio::null(), Stdio::null()),
    }
}

'''

src = open(SERVICES).read()
if "fn spoken(" in src:
    print(f"{SERVICES}: every program already says its own words to a file")
else:
    if src.count(OLD) != 1:
        sys.exit(f"{SERVICES}: expected exactly one place that sets the streams")
    if src.count(HELPER_ANCHOR) != 1:
        sys.exit(f"{SERVICES}: expected exactly one to_its_end")
    src = src.replace(OLD, NEW).replace(HELPER_ANCHOR, HELPER + HELPER_ANCHOR)
    open(SERVICES, "w").write(src)
    print(f"{SERVICES}: each program's own words are kept")
