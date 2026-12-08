#!/usr/bin/env python3
"""Make [init].properties work, and set the directory's Android before asking it.

`[init].properties` was in the schema and read by nothing, as `[init].writes`
was. The one that matters here is `skyward.directory.sdk`: it says which
Android the service directory was built as, and so where `isDeclared` sits in
its method table. It used to be set by a service, a moment after the recovery
asks the directory whether it knows the phone's services described -- the ask
went to the wrong method, every name came back unknown, and the recovery
waited out its whole 15 seconds before asking again, by then right.

Set as the configuration is read, the first ask is right and the wait is over.
"""

import pathlib

TOML = pathlib.Path("devices-local/caihong.toml")
MAIN = pathlib.Path("crates/skyward/src/main.rs")

OLD_TOML = 'properties = { "vendor.gatekeeper.disable_spu" = "true" }'
NEW_TOML = 'properties = { "vendor.gatekeeper.disable_spu" = "true", "skyward.directory.sdk" = "37" }'

OLD_MAIN = '''        let cfg = DeviceConfig::load(Path::new("/").join(ramdisk::CONFIG))?;
'''

NEW_MAIN = '''        let cfg = DeviceConfig::load(Path::new("/").join(ramdisk::CONFIG))?;
        // The properties the configuration asks for before anything else runs:
        // which Android the phone's own service directory was built as, so
        // that asking it about a service lands on the right method.
        for (key, value) in &cfg.init.properties {
            skyward_sys::set_prop(key, value)?;
        }
'''


def main() -> None:
    # A tree the patches were already run on says neither: the property is
    # set, only differently, and the line in main is there. Leave both as they
    # are instead of stopping the whole run.
    text = TOML.read_text()
    if NEW_TOML in text:
        print("init-props: toml: already there")
    elif OLD_TOML in text:
        TOML.write_text(text.replace(OLD_TOML, NEW_TOML, 1))
        print("init-props: toml: applied")
    else:
        print("init-props: toml: set another way, left as it is")

    main_rs = MAIN.read_text()
    if "for (key, value) in &cfg.init.properties" in main_rs:
        print("init-props: main: already there")
    elif main_rs.count(OLD_MAIN) == 1:
        MAIN.write_text(main_rs.replace(OLD_MAIN, NEW_MAIN, 1))
        print("init-props: main: applied")
    else:
        print("init-props: main: nothing to add")


if __name__ == "__main__":
    main()
