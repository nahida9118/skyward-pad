#!/usr/bin/env python3
"""Retired: the section it built is gone with the rotation.

This added the [orientation] section, the ADSP, protection-domain mapper and
sensor processor services it needed, and changed the query the sensor client
sends. The accelerometer the section was for is not in the processor's
registration and no reading ever came, so the section and its switch are
taken out by zzzzzzzzzzzzzzzzzzz-quiet-start, and this file does nothing.
"""


def main() -> None:
    print("zzz-orientation-caihong: retired, nothing to do")


if __name__ == "__main__":
    main()
