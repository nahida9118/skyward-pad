#!/usr/bin/env python3
"""Take out the rotation this port cannot read, and make [init].writes work.

The sensor processor answers the accelerometer query with its name alone and
never sends an identity, and the calibration on persist holds ten other
sensors and no accelerometer. That query holds the first page back for as
long as the processor takes -- 29 seconds in the last run. So the section
goes, and the switch the settings page draws for it.

[init].writes was carried by the schema and read by nothing: a phone asking
for the kernel's policy enforcement to be off found it still on. The writes
are made as the configuration is read, and one that does not land is told in
the log rather than stopping the recovery.
"""

import pathlib
import re

TOML = pathlib.Path("devices-local/caihong.toml")
PAGES = pathlib.Path("crates/skyward-ui/src/pages.rs")
MAIN = pathlib.Path("crates/skyward/src/main.rs")

SWITCH = '''    if s.tablet {
        y = widgets::section(&mut c, t, f, y, l.among("\u5c4f\u5e55\u65b9\u5411", "\u87a2\u5e55\u65b9\u5411", "Screen orientation"));
        let rotation = widgets::list(&mut c, t, f, y, &[
            Row::new(l.among("\u81ea\u52a8\u65cb\u8f6c", "\u81ea\u52d5\u65cb\u8f49", "Auto-rotate")).trail(Trail::Switch(s.auto_rotate)),
        ]);
        out.extend(hits(&rotation.rows, &[Action::Toggle(Switch::AutoRotate)]));
        y = rotation.bottom;
    }
'''

OLD_MAIN = '''        let cfg = DeviceConfig::load(Path::new("/").join(ramdisk::CONFIG))?;
'''

NEW_MAIN = '''        let cfg = DeviceConfig::load(Path::new("/").join(ramdisk::CONFIG))?;
        // What the configuration has written before anything else runs: the
        // kernel's policy off, for the phones that ask for it.
        for one in &cfg.init.writes {
            match std::fs::write(&one.path, &one.value) {
                Ok(()) => skyward_sys::kmsg(&format!("wrote {} to {}", one.value, one.path))?,
                Err(e) => skyward_sys::kmsg(&format!("{} was not written: {e:#}", one.path))?,
            }
        }
'''


def main() -> None:
    text = TOML.read_text()
    heading = re.search(r"(?m)^\[orientation\]\n", text)
    if heading:
        rest = text[heading.end():]
        found = re.search(r"(?m)^\[", rest)
        end = heading.end() + found.start() if found else len(text)
        TOML.write_text((text[:heading.start()] + text[end:]).rstrip("\n") + "\n")
        print("quiet-start: rotation section taken out")
    else:
        print("quiet-start: rotation section already gone")

    page = PAGES.read_text()
    if SWITCH in page:
        PAGES.write_text(page.replace(SWITCH, "", 1))
        print("quiet-start: switch taken out")
    else:
        print("quiet-start: switch already gone")

    main_rs = MAIN.read_text()
    if "for one in &cfg.init.writes" in main_rs:
        print("quiet-start: init writes: already there")
    elif main_rs.count(OLD_MAIN) == 1:
        MAIN.write_text(main_rs.replace(OLD_MAIN, NEW_MAIN, 1))
        print("quiet-start: init writes: applied")
    else:
        raise SystemExit("quiet-start: init writes: no anchor")


if __name__ == "__main__":
    main()
