#!/usr/bin/env python3
"""Put the libc++ the installed system's logd was built against where the
loader that init gives logd will find it.

init starts logd itself, so the folders Skyward hands a service through
LD_LIBRARY_PATH are not there: the loader takes its own folders, and its
/system/lib64/libc++.so carries no __libcpp_verbose_abort, which the installed
system's logd asks for. That one library is put into the recovery's folder
under its own name before init is asked to start logd, so that a program that
already has the recovery's own open keeps it.
"""

import sys

MAIN = "crates/skyward/src/main.rs"

ANCHOR = '''const INSTALLED_LIBRARIES: [&str; 2] = ["/mnt/system/system/lib64", "/mnt/system_ext/lib64"];
'''

MORE = '''const INSTALLED_LIBRARIES: [&str; 2] = ["/mnt/system/system/lib64", "/mnt/system_ext/lib64"];

/// The libc++ of the installed system, which carries the symbol the programs
/// built against it ask for and the recovery's own may not.
#[cfg(target_os = "android")]
const INSTALLED_CPP: &str = "/mnt/system/system/lib64/libc++.so";
'''

OLD = '''    skyward_sys::set_prop("ctl.start", "logd")?;
'''

NEW = '''    // init starts logd itself, and hands it the loader's own folders and no
    // others, so the libc++ the installed system's logd was built against has
    // to be in the recovery's own folder for the loader to find the symbol it
    // asks for.
    let newer = Path::new(INSTALLED_CPP);
    if newer.is_file() {
        services::place(newer, Path::new(RECOVERY_LIBRARIES)).with_context(|| format!("put {} where logd's loader looks", newer.display()))?;
    }
    skyward_sys::set_prop("ctl.start", "logd")?;
'''

src = open(MAIN).read()
if "INSTALLED_CPP" in src:
    print(f"{MAIN}: the newer libc++ is already put where logd's loader looks")
else:
    if src.count(ANCHOR) != 1:
        sys.exit(f"{MAIN}: expected exactly one INSTALLED_LIBRARIES constant")
    if src.count(OLD) != 1:
        sys.exit(f"{MAIN}: expected exactly one place that starts logd")
    src = src.replace(ANCHOR, MORE).replace(OLD, NEW)
    open(MAIN, "w").write(src)
    print(f"{MAIN}: the newer libc++ is put where logd's loader looks")
