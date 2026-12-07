#!/usr/bin/env python3
"""Stop restarting a service directory that is replaced a moment later.

`publish_descriptions` restarts the service directory whenever it does not
know one of the descriptions just written, then has every service that had
registered register again.  On caihong the configuration then starts the
installed system's own servicemanager as a service, and the oneshot before it
stops the recovery's: the restarted directory is thrown away before the first
frame, and the installed one reads these same descriptions as it starts.

Measured on the phone, that restart and re-registering was 4.4 s of the 11 s
between the kernel handing over and the first frame: metadata mounted at
3.46 s, the descriptions written at 7.91 s, the directory stopped at 8.32 s.
"""

import pathlib
import sys

SECURE = pathlib.Path("crates/skyward/src/secure.rs")
MAIN = pathlib.Path("crates/skyward/src/main.rs")


def replace_once(path: pathlib.Path, old: str, new: str, what: str) -> None:
    text = path.read_text()
    # The new text first: an anchor the new text contains would match again on
    # a tree that already has the change, and the change would be written twice.
    if new in text:
        print(f"zz-descriptions-when-replaced: {what}: already there")
        return
    if old in text:
        path.write_text(text.replace(old, new, 1))
        print(f"zz-descriptions-when-replaced: {what}: applied")
        return
    sys.exit(f"zz-descriptions-when-replaced: {what}: neither text found in {path}")


def main() -> None:
    replace_once(
        SECURE,
        "pub fn publish_descriptions(wanted: &[String]) -> Result<()> {\n",
        "pub fn publish_descriptions(wanted: &[String], replaced: bool) -> Result<()> {\n",
        "signature",
    )

    replace_once(
        SECURE,
        """    if unknown || rewritten > 0 {
        // It comes back knowing nothing of what had registered with it,
""",
        """    if (unknown || rewritten > 0) && replaced {
        // A directory the configuration starts from the installed system reads
        // these as it starts, and the one init started is stopped before it:
        // having that one read them again is work thrown away.
        skyward_sys::kmsg("the service directory starts again from the installed system, which reads these as it does")?;
    }
    if (unknown || rewritten > 0) && !replaced {
        // It comes back knowing nothing of what had registered with it,
""",
        "restart skipped",
    )

    replace_once(
        MAIN,
        "        secure::publish_descriptions(&told)?;\n",
        """        // A configuration that starts the service directory from the installed
        // system replaces the one the recovery's init started before the first
        // frame, so what that one knows of these is not worth a restart.
        let replaced = cfg.services.iter().any(|service| service.path.ends_with("/servicemanager"));
        secure::publish_descriptions(&told, replaced)?;
""",
        "call site",
    )


if __name__ == "__main__":
    main()
