#!/usr/bin/env python3
"""A frame that brings the mode with it.

The commit that only changes the planes ends the display inside the blend setup;
the two that brought the mode with them — the mode set itself and the switch to
the fastest refresh — both went through. These frames put the mode back on every
time, the way those two did:

  mk1   the mode blob the surface already has, with ACTIVE and the sub-pixel
        setup and ALLOW_MODESET
  mk2   the same, and a mode blob made for the frame, which is what tells the
        display driver the mode changed and makes it count the mixers again

Applied after plain-scanout-probezzzzzz.py.
"""

import sys

SOURCE = "crates/skyward-ui/src/surface.rs"

PAIRS = []

PAIRS.append((
    """            let commits = matches!(mode.as_str(), "commit" | "samefb" | "splitfb" | "strips");
""",
    """            let commits = matches!(mode.as_str(), "commit" | "samefb" | "splitfb" | "strips" | "mk1" | "mk2");
""",
))

PAIRS.append((
    """        mode_id: property::Handle,
        /// The panel's preferred mode, which it comes up in, and its
""",
    """        mode_id: property::Handle,
        /// The panel's mode, which the frames that put the mode back on every
        /// commit hand to the driver again, as a blob of its own.
        mode: drm::control::Mode,
        /// The panel's preferred mode, which it comes up in, and its
""",
))

PAIRS.append((
    """                mode_id,
                preferred: first,
""",
    """                mode_id,
                mode,
                preferred: first,
""",
))

PAIRS.append((
    """            if self.power == Power::Off {
                req.add_property(self.crtc, self.active, property::Value::Boolean(true));
                req.add_property(self.crtc, self.mode_id, self.preferred);
                if let Some((id, setup)) = self.spr {
                    req.add_property(self.crtc, id, setup);
                }
                flags |= AtomicCommitFlags::ALLOW_MODESET;
            }
""",
    """            if self.power == Power::Off {
                req.add_property(self.crtc, self.active, property::Value::Boolean(true));
                req.add_property(self.crtc, self.mode_id, self.preferred);
                if let Some((id, setup)) = self.spr {
                    req.add_property(self.crtc, id, setup);
                }
                flags |= AtomicCommitFlags::ALLOW_MODESET;
            }
            // A commit that only changes the planes ends the display inside
            // the blend setup; the ones that brought the mode with them went
            // through. These bring it every time.
            if self.power == Power::On {
                let mode = probe::mode();
                if mode == "mk1" || mode == "mk2" {
                    req.add_property(self.crtc, self.mode_id, self.preferred);
                    req.add_property(self.crtc, self.active, property::Value::Boolean(true));
                    if let Some((id, setup)) = self.spr {
                        req.add_property(self.crtc, id, setup);
                    }
                    flags |= AtomicCommitFlags::ALLOW_MODESET;
                }
                if mode == "mk2" {
                    let blob = self.card.create_property_blob(&self.mode).context("create mode blob")?;
                    req.add_property(self.crtc, self.mode_id, blob);
                }
            }
""",
))

src = open(SOURCE).read()
if 'mode == "mk1"' in src:
    print(f"{SOURCE}: the frame already brings the mode with it")
else:
    for anchor, more in PAIRS:
        if src.count(anchor) != 1:
            sys.exit(f"{SOURCE}: expected one of {anchor.splitlines()[0].strip()!r}, found {src.count(anchor)}")
    for anchor, more in PAIRS:
        src = src.replace(anchor, more)
    open(SOURCE, "w").write(src)
    print(f"{SOURCE}: a frame can bring the mode with it, as a blob of its own where asked")
