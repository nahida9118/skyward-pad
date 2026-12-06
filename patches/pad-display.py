#!/usr/bin/env python3
"""Keep the pages off the commit path, and keep the panel lit.

The caihong kernel ends the phone inside `_sde_crtc_blend_setup`, in the
commit worker, on the commit that changes a plane's framebuffer — the first
page flip. A frame written into the buffer the first commit bound shows
without a commit at all, because the pipeline the bootloader left active keeps
scanning it.

Nothing brings a panel back once it goes dark that way, so the pages keep it
lit: their screen-off choice is put at the last of `SCREEN_OFF`, the one that
never goes dark.

Run from the repository root. Every replacement is asserted.
"""

import pathlib
import sys

SURFACE = pathlib.Path("crates/skyward-ui/src/surface.rs")
UI = pathlib.Path("crates/skyward/src/ui.rs")

PLAIN = """
    /// Temporary, while the panel's driver is under question: a frame is
    /// written into the buffer the first commit bound, and nothing more is
    /// committed. The commit after that first one ends the phone inside the
    /// display driver's blend setup; the panel scans out continuously, so a
    /// buffer written where it reads shows as it is written.
    const PLAIN_SCANOUT: bool = true;
"""

EDITS = [
    (
        SURFACE,
        "    const COMMIT_TIMEOUT: Duration = Duration::from_secs(2);\n\n    struct Card(File);\n",
        "    const COMMIT_TIMEOUT: Duration = Duration::from_secs(2);\n" + PLAIN + "\n    struct Card(File);\n",
    ),
    (
        SURFACE,
        "            let order = self.order;\n            let buf = &self.bufs[self.back];\n",
        "            // Temporary, with PLAIN_SCANOUT: the frame goes where the first\n"
        "            // commit put the planes, so it shows without another commit.\n"
        "            if PLAIN_SCANOUT {\n"
        "                self.back = 0;\n"
        "            }\n"
        "            let order = self.order;\n"
        "            let buf = &self.bufs[self.back];\n",
    ),
    (
        SURFACE,
        "            let mut req = if self.power == Power::Off {\n",
        "            // Temporary, with PLAIN_SCANOUT: nothing is committed, and the\n"
        "            // frame already written above is what the panel shows.\n"
        "            if PLAIN_SCANOUT && self.power == Power::On {\n"
        "                self.flipping = false;\n"
        "                return Ok(());\n"
        "            }\n"
        "            let mut req = if self.power == Power::Off {\n",
    ),
    (
        UI,
        "const REST: Duration = Duration::from_secs(5);\n",
        "const REST: Duration = Duration::from_secs(5);\n"
        "\n"
        "/// Whether the pages keep the panel lit for as long as they run, whatever\n"
        "/// the screen-off setting says. On while the panel's driver is under\n"
        "/// question: the frames are written where the panel reads them and nothing\n"
        "/// is committed, so a screen that goes dark cannot be lit again.\n"
        "const KEEP_AWAKE: bool = true;\n",
    ),
    (
        UI,
        "        app.configure_device(cfg);\n",
        "        app.configure_device(cfg);\n"
        "        // With KEEP_AWAKE, the last choice in SCREEN_OFF, which never goes\n"
        "        // dark: the panel stays lit until the pages stop.\n"
        "        if KEEP_AWAKE {\n"
        "            app.state.screen_off = skyward_ui::app::SCREEN_OFF.len() - 1;\n"
        "        }\n",
    ),
]


def main() -> int:
    texts = {p: p.read_text() for p in {path for path, _, _ in EDITS}}
    for path, old, new in EDITS:
        count = texts[path].count(old)
        if count != 1:
            print(f"refusing: found {count} of\n{old}", file=sys.stderr)
            return 1
        texts[path] = texts[path].replace(old, new)
    for path, text in texts.items():
        path.write_text(text)
    print(f"patched {len(EDITS)} edits in {len(texts)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
