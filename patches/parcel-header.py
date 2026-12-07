#!/usr/bin/env python3
"""Write the parcel header the other end was built to read.

libbinder writes a mark into every call header and refuses a call whose mark
is another copy's: "Parcel: Expecting header 0x5245434f but found 0x53595354.
Mixing copies of libbinder?" The recovery's own programs are built from the
recovery copy, which writes RECO; the phone's own system's programs, its
hardware services among them, are built from the system copy, which writes
SYST. So when the phone's own system's service directory takes over, the calls
to it have to be marked as that copy marks them.
"""

import sys

SOURCE = "crates/skyward-binder/src/parcel.rs"

ANCHOR = '''/// The mark libbinder writes into every call header. Both ends have to agree
/// on it: it tells apart the copies of libbinder a phone carries, and the one
/// the recovery's own programs are built from is the recovery copy.
const HEADER: i32 = i32::from_be_bytes(*b"RECO");
'''

MORE = '''/// The mark libbinder writes into every call header. Both ends have to agree
/// on it: it tells apart the copies of libbinder a phone carries, and the one
/// the recovery's own programs are built from is the recovery copy.
const HEADER_RECOVERY: i32 = i32::from_be_bytes(*b"RECO");

/// The mark the phone's own system's copy of libbinder writes, which its
/// hardware services and its own service directory are built from.
const HEADER_SYSTEM: i32 = i32::from_be_bytes(*b"SYST");

/// The property that says whose copy the other end of the call is, where it is
/// not the recovery's own: `system` for the phone's.
const HEADER_TOLD: &str = "skyward.parcel.header";

/// The mark to open a call with, which both ends have to agree on.
fn header() -> i32 {
    match skyward_sys::prop(HEADER_TOLD).unwrap_or_default().as_str() {
        "system" => HEADER_SYSTEM,
        _ => HEADER_RECOVERY,
    }
}
'''

src = open(SOURCE).read()
if "HEADER_SYSTEM" in src:
    print(f"{SOURCE}: the header already follows the other end")
else:
    if src.count(ANCHOR) != 1 or src.count("p.i32(HEADER);") != 1:
        sys.exit(f"{SOURCE}: expected exactly one header constant and one place that writes it")
    src = src.replace(ANCHOR, MORE).replace("p.i32(HEADER);", "p.i32(header());")
    open(SOURCE, "w").write(src)
    print(f"{SOURCE}: the header follows the other end")
