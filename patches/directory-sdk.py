#!/usr/bin/env python3
"""Number the lookups as the directory the recovery actually talks to does.

ro.build.version.sdk is the recovery's own, Android 14's, while the directory
that takes over on a phone whose hardware services are newer is the phone's own
system's. skyward.directory.sdk says which, and is left unset on phones where
the recovery's own directory stays.
"""

import sys

SOURCE = "crates/skyward-binder/src/service.rs"

ANCHOR = '''fn methods() -> Result<Methods> {
    let sdk = skyward_sys::prop(SDK).with_context(|| format!("the recovery says no {SDK}"))?;
    Ok(methods_of(sdk.parse().with_context(|| format!("{SDK} is {sdk:?}"))?))
}
'''

MORE = '''/// The number the directory was built as, where the recovery has the phone's
/// own system's directory take over from its own: the phone's hardware
/// services are that system's, and number their methods as it does.
pub const SDK_DIRECTORY: &str = "skyward.directory.sdk";

fn methods() -> Result<Methods> {
    let told = skyward_sys::prop(SDK_DIRECTORY).unwrap_or_default();
    if !told.is_empty() {
        return Ok(methods_of(told.parse().with_context(|| format!("{SDK_DIRECTORY} is {told:?}"))?));
    }
    let sdk = skyward_sys::prop(SDK).with_context(|| format!("the recovery says no {SDK}"))?;
    Ok(methods_of(sdk.parse().with_context(|| format!("{SDK} is {sdk:?}"))?))
}
'''

src = open(SOURCE).read()
if "SDK_DIRECTORY" in src:
    print(f"{SOURCE}: the lookups already follow the directory that takes over")
else:
    if src.count(ANCHOR) != 1:
        sys.exit(f"{SOURCE}: expected exactly one methods()")
    open(SOURCE, "w").write(src.replace(ANCHOR, MORE))
    print(f"{SOURCE}: the lookups follow the directory that takes over")
