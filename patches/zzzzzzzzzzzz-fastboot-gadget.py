#!/usr/bin/env python3
"""Retired: the gadget is built by init again.

A hand-built gadget was tried here first: take the port off, symlinks, start
fastbootd, wait for the endpoints, bind the controller. The whole of it is
unnecessary. init already has a rule for "fastboot" that does exactly that;
it waits for `sys.usb.ffs.ready`, which its own rule for "none" has just
cleared and which only adbd ever writes. One property write turns that rule
back on, and zzzzzzzzzzzzz-fastboot-ready makes it.
"""


def main() -> None:
    print("zzzzzzzzzzzz-fastboot-gadget: taken over by zzzzzzzzzzzzz-fastboot-ready")


if __name__ == "__main__":
    main()
