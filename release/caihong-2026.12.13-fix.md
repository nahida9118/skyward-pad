`release/caihong-2026.12.13-archive.md` stopped here: the secure world answered
-10020 where the note for the key service should be, and the untested difference
was that recovery had no `ssgtzd`. That guess was wrong. Three things had to be
fixed, and none of them was in the key chain:

Tested on 一加平板 Pro (OPD2404) running **ColorOS 17.0.1.200** — build
`CP2A.260605.016`, Android 17, security patch 2026-09-01.

1. ColorOS's own sepolicy has no `allow kernel recovery:fd use`, so every read
   through a loop device fails with EIO and `keys::found()` dies before any key
   service starts — which is why `ssgtzd` was never there to begin with.
2. The vendor init scripts on this phone write comments the C way; the parser
   only knew `#`, so reading them failed and took the same chain down.
3. `ro.vendor.build.security_patch` was being set to the system's value even
   when the vendor's own was older, which makes `upgradeKey` answer -38
   (INVALID_ARGUMENT) against a key blob newer than the build we present.

With those three, `/data` opens as `/dev/block/dm-17 on /data type f2fs (rw)`, and
`/data/system` and `/data/media/0` read in the clear.

![before](../../docs/caihong/before-decrypt-error.png)
![after](../../docs/caihong/after-decrypt-ok.png)

The first image is what the phone showed before, the second after. What was
ruled out on the way, and how to get the same evidence again, is in
`docs/caihong-适配状态.md`.
