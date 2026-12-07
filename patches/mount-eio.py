#!/usr/bin/env python3
"""Let mount_ro go on to the next filesystem when one says EIO.

erofs reads the image's first block, finds no magic of its own and gives up
with EIO, whereas ext4 and f2fs answer a foreign image with EINVAL. An apex
payload is ext4, so on a phone whose bundles are ext4 the first filesystem
tried ended the search before ext4 was tried at all: the vndk bundle never
opened, and with it went every library the vendor's own programs link
against, libdmabufheap.so first among them.
"""

import sys

MOUNT = "crates/skyward-block/src/mount.rs"

OLD = """                Some(libc::EINVAL | libc::ENODEV) => refused.push(format!("{fs}: {e}")),"""
NEW = """                // A filesystem the image is not says so with EINVAL, and erofs
                // says so with EIO: it reads the first block, finds no magic of
                // its own and gives up. Both mean the next of FILESYSTEMS is
                // worth a try, which is how the ext4 payload of an apex is
                // reached at all.
                Some(libc::EINVAL | libc::ENODEV | libc::EIO) => refused.push(format!("{fs}: {e}")),"""

src = open(MOUNT).read()
if "libc::EIO) => refused" in src:
    print(f"{MOUNT}: EIO already taken as a refusal")
else:
    if src.count(OLD) != 1:
        sys.exit(f"{MOUNT}: expected exactly one place that refuses a filesystem")
    open(MOUNT, "w").write(src.replace(OLD, NEW))
    print(f"{MOUNT}: a filesystem saying EIO no longer ends the search")
