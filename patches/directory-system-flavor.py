#!/usr/bin/env python3
"""Mark the calls to the phone's own service directory as its copy of
libbinder marks them.

The recovery's own programs write RECO into every call header; the phone's own
system's programs write SYST, and each copy refuses a call the other marked.
So from the moment the phone's own directory takes over, the calls go out
marked SYST. The order is the property's: it is set right after the recovery's
own directory is stopped, and every call reads it as it goes.
"""

import sys

TOML = "devices-local/caihong.toml"

ANCHOR = "setprop skyward.directory.sdk 37;"
MORE = "setprop skyward.directory.sdk 37; setprop skyward.parcel.header system;"

src = open(TOML).read()
if "skyward.parcel.header" in src:
    print(f"{TOML}: the calls to the phone's own directory are already marked its way")
else:
    if src.count(ANCHOR) == 1:
        open(TOML, "w").write(src.replace(ANCHOR, MORE))
        print(f"{TOML}: the calls to the phone's own directory are marked its way")
    else:
        print(f"{TOML}: there is no handover yet, nothing to mark")
