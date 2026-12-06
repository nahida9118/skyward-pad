#!/usr/bin/env python3
"""Add sgdisk to the caihong build and to the recovery it packs.

The Android port of gptfdisk links popt and libc++ statically, so what it
builds needs nothing but bionic at run time and can sit beside ntfs-3g in
system/bin. Its own tools/build-android.sh does the building; only sgdisk is
taken, since gdisk and cgdisk want a terminal and fixparts only mends a table.

Applied by .github/workflows/apply-sgdisk-arg.yml: a push made with the
workflow's own token does not start workflows, and the build cannot be
rebuilt here.
"""

import sys

PACKER = "crates/skyward-pack/src/main.rs"
WORKFLOW = ".github/workflows/caihong.yml"


def edit(path, pairs):
    src = open(path).read()
    for old, new in pairs:
        if src.count(old) != 1:
            sys.exit(f"{path}: expected exactly one match for:\n{old}")
        src = src.replace(old, new)
    open(path, "w").write(src)
    print(f"{path}: done")


edit(
    PACKER,
    [
        (
            """        #[arg(long)]
        system_init: PathBuf,""",
            """        #[arg(long)]
        system_init: PathBuf,
        /// sgdisk, the GPT editor built for the device. The Android port of
        /// gptfdisk links popt and libc++ away, so it needs nothing but
        /// bionic at run time; it goes beside the recovery in system/bin.
        #[arg(long)]
        sgdisk: Option<PathBuf>,""",
        ),
        (
            "Cmd::Recovery { stock, binary, system_init, config, font, mono, mono_license, out } => {",
            "Cmd::Recovery { stock, binary, system_init, sgdisk, config, font, mono, mono_license, out } => {",
        ),
        (
            """            rd.add("system/bin/ntfs-3g", 0o755, include_bytes!("../../../resources/ntfs-3g/ntfs-3g").to_vec())?;""",
            """            rd.add("system/bin/ntfs-3g", 0o755, include_bytes!("../../../resources/ntfs-3g/ntfs-3g").to_vec())?;
            if let Some(sgdisk) = &sgdisk {
                rd.add("system/bin/sgdisk", 0o755, read(sgdisk)?)?;
            }""",
        ),
    ],
)

edit(
    WORKFLOW,
    [
        (
            """  STOCK_REPO: ABC9118/skyward""",
            """  STOCK_REPO: ABC9118/skyward
  # sgdisk has no published binary; its port builds it from source with the
  # NDK, pinned so a build says which source it came from.
  GPTFDISK: https://github.com/henry5450/gptfdisk-for-android
  GPTFDISK_COMMIT: 3e37ba01fb82f541c05668be18513511efd13825""",
        ),
        (
            """      - name: Gather them
        run: |
          mkdir tools
          cp target/aarch64-linux-android/release/skyward target/release/skyward-pack tools/
          cp target/system-init/aarch64-linux-android/release/system-init tools/""",
            """      # gptfdisk for Android is source only. Its own script builds the popt
      # sgdisk parses with and links it and libc++ statically, so the binary
      # needs nothing but bionic in the ramdisk; it builds cgdisk too, which
      # wants ncurses, and that is most of the few minutes this takes.
      # Only sgdisk is taken: gdisk and cgdisk want a terminal, and fixparts
      # only mends a broken table.
      - name: Fetch the sgdisk sources
        run: |
          git clone --filter=blob:none "$GPTFDISK" gptfdisk
          git -C gptfdisk checkout "$GPTFDISK_COMMIT"
      # popt and ncurses take the minutes here and never change for a pinned
      # commit, so they are kept between runs; the sources themselves are not.
      - uses: actions/cache@v5
        with:
          path: gptfdisk/android/deps
          key: gptfdisk-deps-${{ env.GPTFDISK_COMMIT }}
      - name: Build sgdisk for the phone
        run: gptfdisk/tools/build-android.sh --abi arm64-v8a --api 30
      - name: Gather them
        run: |
          mkdir tools
          cp target/aarch64-linux-android/release/skyward target/release/skyward-pack tools/
          cp target/system-init/aarch64-linux-android/release/system-init tools/
          cp gptfdisk/dist/android-arm64-v8a/sgdisk tools/
          ls -l tools/sgdisk""",
        ),
        (
            "run: chmod +x tools/skyward tools/skyward-pack",
            "run: chmod +x tools/skyward tools/skyward-pack tools/sgdisk",
        ),
        (
            """          tools/skyward-pack recovery --stock stock/*.img --binary tools/skyward --system-init tools/system-init \\
            --config""",
            """          tools/skyward-pack recovery --stock stock/*.img --binary tools/skyward --system-init tools/system-init \\
            --sgdisk tools/sgdisk \\
            --config""",
        ),
    ],
)
