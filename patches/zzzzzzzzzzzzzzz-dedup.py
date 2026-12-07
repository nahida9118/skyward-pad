#!/usr/bin/env python3
"""Keep the sensor services in the file once.

Their guard looked for `path = "/vendor/bin/sscrpcd"`, and a later patch
rewrites that line to run the program through a shell so its own words reach a
log. The guard then stopped finding what it watched and appended the whole
block a second time: two pd-mappers, two sensorspds, one of them the old one.
Two sensorspds cannot both own the sensor processor, which is enough on its
own to explain a sensor that registers and then never answers.

This takes the second copy away where one was written; the guard itself is left
as it is, so the pair adds one and removes one and the file stays as it was.
"""

import pathlib

PATH = pathlib.Path("devices-local/caihong.toml")
SEGMENT = "# ---------------------------------------------------------------------------\n# 自动旋转的三块支撑"


def main() -> None:
    text = PATH.read_text()
    first = text.find(SEGMENT)
    second = text.find(SEGMENT, first + 1) if first >= 0 else -1
    if second < 0:
        print("zzzzzzzzzzzzzzz-dedup: one copy")
        return
    PATH.write_text(text[:second].rstrip("\n") + "\n")
    print("zzzzzzzzzzzzzzz-dedup: second copy taken out")


if __name__ == "__main__":
    main()
