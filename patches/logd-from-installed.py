#!/usr/bin/env python3
"""Give the recovery a logd when the stock ramdisk carries none.

init's own description of the logd service is already in the recovery's
init.rc, only the program it names is missing: the installed system runs the
same build, so its program is taken, and the libraries it asks for are put
where the recovery's loader looks. Best effort: the screen does not depend on
it, and every program now writes what it says of itself to a file anyway.
"""

import sys

MAIN = "crates/skyward/src/main.rs"

CONSTS = '''#[cfg(target_os = "android")]
const RECOVERY_LIBRARIES: &str = "/system/lib64";
'''

MORE = '''#[cfg(target_os = "android")]
const RECOVERY_LIBRARIES: &str = "/system/lib64";

/// Where the recovery's init looks for logd, as its own init.rc names it, and
/// where the installed system of the same build keeps one.
#[cfg(target_os = "android")]
const LOGD_PROGRAM: &str = "/system/bin/logd";
#[cfg(target_os = "android")]
const INSTALLED_LOGD: &str = "/mnt/system/bin/logd";

/// The folders of the installed system that logd, and whatever it links
/// against, are taken from.
#[cfg(target_os = "android")]
const INSTALLED_LIBRARIES: [&str; 2] = ["/mnt/system/lib64", "/mnt/system_ext/lib64"];
'''

OLD = '''fn start_logd(logd: &skyward_config::Logd) -> Result<()> {
    for library in &logd.libraries {
'''

NEW = '''fn start_logd(logd: &skyward_config::Logd) -> Result<()> {
    // A stock ramdisk may carry no logd at all, while the init.rc it brings
    // describes the service all the same. The installed system runs the same
    // build, so its program is taken, and the libraries it asks for are put
    // where the recovery's loader looks, that init may start it as described.
    if !Path::new(LOGD_PROGRAM).is_file() {
        let from = Path::new(INSTALLED_LOGD);
        if !from.is_file() {
            return Err(anyhow!("neither the recovery nor the installed system carries {LOGD_PROGRAM}"));
        }
        services::place(from, Path::new("/system/bin")).with_context(|| format!("take {} into the recovery", from.display()))?;
        let own: Vec<PathBuf> = skyward_programs::loaded::OWN_FOLDERS.iter().map(PathBuf::from).collect();
        let elsewhere: Vec<PathBuf> = INSTALLED_LIBRARIES.iter().map(PathBuf::from).collect();
        let beyond = skyward_programs::loaded::beyond(Path::new(LOGD_PROGRAM), &own, &elsewhere, Path::new(RECOVERY_LIBRARIES))?;
        for library in &beyond.elsewhere {
            services::place(library, Path::new(RECOVERY_LIBRARIES)).with_context(|| format!("put {} where logd finds it", library.display()))?;
        }
        for name in &beyond.nowhere {
            skyward_sys::kmsg(&format!("{LOGD_PROGRAM} asks for {name}, which neither side has"))?;
        }
        skyward_sys::kmsg(&format!("logd is taken from the installed system, with {} libraries of its own", beyond.elsewhere.len()))?;
    }
    for library in &logd.libraries {
'''

src = open(MAIN).read()
if "LOGD_PROGRAM" in src:
    print(f"{MAIN}: logd already taken from the installed system")
else:
    if src.count(CONSTS) != 1:
        sys.exit(f"{MAIN}: expected exactly one RECOVERY_LIBRARIES constant")
    if src.count(OLD) != 1:
        sys.exit(f"{MAIN}: expected exactly one start_logd head")
    src = src.replace(CONSTS, MORE).replace(OLD, NEW)
    open(MAIN, "w").write(src)
    print(f"{MAIN}: logd is taken from the installed system when the ramdisk has none")
