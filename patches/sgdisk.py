#!/usr/bin/env python3
"""Put sgdisk beside ntfs-3g in system/bin.

resources/sgdisk/sgdisk is the aarch64 binary built by
.github/workflows/build-sgdisk.yml from the Android port of gptfdisk at
commit 3e37ba0, which is GPL-2.0-or-later; the build fetches that source and
says where it came from. The port links popt and libc++ statically, so the
binary needs only libc, libm and libdl, which a recovery ramdisk has. The
packer carries it the way it already carries ntfs-3g, so the caihong workflow
needs no new argument.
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
