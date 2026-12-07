#!/usr/bin/env python3
"""Wait until the service directory knows the descriptions just written
before anything registers with it.

The directory takes in the descriptions a moment after they are written, and a
service that registers before that is turned away: on caihong the key service
was refused at 8.5 s with "Could not find ... in the VINTF manifest", the same
name was known by 118 s, and the bring-up had long given up by then.
"""

import sys

MAIN = "crates/skyward/src/main.rs"

ANCHOR = '''        secure::publish_descriptions(&told)?;
        skyward_sys::kmsg(&format!("the service directory is told of {} of the phone's own services", told.len()))?;
    }
'''

MORE = '''        secure::publish_descriptions(&told)?;
        skyward_sys::kmsg(&format!("the service directory is told of {} of the phone's own services", told.len()))?;
        // The directory takes the descriptions in a moment after they are
        // written, and a service that registers before that is turned away:
        // nothing registers it again, and the bring-up ends there. So it is
        // asked until it knows each of them, which is also what has it read
        // them.
        let binder = skyward_binder::driver::Binder::open()?;
        let until = std::time::Instant::now() + DIRECTORY_KNOWS;
        for name in &told {
            while !skyward_binder::service::declared(&binder, name)? {
                if std::time::Instant::now() >= until {
                    skyward_sys::kmsg(&format!("the service directory still does not know {name} described"))?;
                    break;
                }
                std::thread::sleep(std::time::Duration::from_millis(100));
            }
        }
        skyward_sys::kmsg("the service directory knows every name it was told of")?;
    }
'''

CONST_ANCHOR = '''/// How long logd may take to say it is ready once started.
#[cfg(target_os = "android")]
const LOGD_READY: std::time::Duration = std::time::Duration::from_secs(5);
'''

CONST_MORE = '''/// How long logd may take to say it is ready once started.
#[cfg(target_os = "android")]
const LOGD_READY: std::time::Duration = std::time::Duration::from_secs(5);

/// How long the service directory may take to know the descriptions the
/// recovery just wrote.
#[cfg(target_os = "android")]
const DIRECTORY_KNOWS: std::time::Duration = std::time::Duration::from_secs(15);
'''

src = open(MAIN).read()
if "DIRECTORY_KNOWS" in src:
    print(f"{MAIN}: the bring-up already waits for the directory to know them")
else:
    if src.count(ANCHOR) != 1:
        sys.exit(f"{MAIN}: expected exactly one place that tells the directory")
    if src.count(CONST_ANCHOR) != 1:
        sys.exit(f"{MAIN}: expected exactly one LOGD_READY constant")
    src = src.replace(ANCHOR, MORE).replace(CONST_ANCHOR, CONST_MORE)
    open(MAIN, "w").write(src)
    print(f"{MAIN}: the bring-up waits for the directory to know them")
