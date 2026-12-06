#!/usr/bin/env python3
"""Put sgdisk beside ntfs-3g in system/bin.

resources/sgdisk/sgdisk is the aarch64 binary built by
.github/workflows/build-sgdisk.yml: the Android port of gptfdisk links popt
and libc++ statically, so it needs nothing but bionic at run time. The packer
carries it the way it already carries ntfs-3g, so no new argument is needed
and the caihong workflow stays as it is.
"""

import sys

PACKER = sys.argv[1] if len(sys.argv) > 1 else "crates/skyward-pack/src/main.rs"

OLD = """            rd.add("system/bin/ntfs-3g", 0o755, include_bytes!("../../../resources/ntfs-3g/ntfs-3g").to_vec())?;"""
NEW = """            rd.add("system/bin/ntfs-3g", 0o755, include_bytes!("../../../resources/ntfs-3g/ntfs-3g").to_vec())?;
            // sgdisk partitions the disk the second system lives on; it is
            // built for the device by .github/workflows/build-sgdisk.yml.
            rd.add("system/bin/sgdisk", 0o755, include_bytes!("../../../resources/sgdisk/sgdisk").to_vec())?;"""

src = open(PACKER).read()
if NEW in src:
    print(f"{PACKER}: sgdisk already there")
    raise SystemExit(0)
if src.count(OLD) != 1:
    sys.exit(f"{PACKER}: expected exactly one match for:\n{OLD}")
open(PACKER, "w").write(src.replace(OLD, NEW))
print(f"{PACKER}: sgdisk added")
