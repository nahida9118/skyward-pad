#!/usr/bin/env python3
"""Have the phone's own system's service directory take over before the
hardware services start, and say which Android it was built as.

The recovery's own is built as Android 14 (ro.build.version.sdk=34) while the
phone's hardware services are ColorOS 17's, built as Android 17: Android 16 put
getService2 and checkService2 into IServiceManager, which moved addService from
3 to 5 and isDeclared from 7 to 9. So the key service's addService lands on a
method the older directory answers as something else, no registration ever
happens, and the hardware service does not exit over it: the process runs, the
directory never lists it.

The phone's own servicemanager asks for /system/bin/bootstrap/linker64, which
the recovery's ramdisk has no folder for, and it is built against its own
system's libraries: the recovery's own linker64 at that path, with the phone's
libraries ahead of the recovery's in LD_LIBRARY_PATH, is the one combination
that runs here (measured on caihong: the phone's own bootstrap linker instead
segfaults, as does adding the recovery's /system/lib64 to the path).
"""

import sys

TOML = "devices-local/caihong.toml"

OLD_ARGS = "'setprop ctl.stop servicemanager; n=0; while [ $n -lt 20 ] && pidof servicemanager >/dev/null; do n=$((n+1)); /system/bin/sleep 0.2; done; setprop skyward.directory.sdk 37; echo \"n=$n sdk=$(getprop skyward.directory.sdk)\" > /skyward/directory.log; true'"

NEW_ARGS = "'mkdir -p /system/bin/bootstrap; /system/bin/ln -sf /system/bin/linker64 /system/bin/bootstrap/linker64; setprop ctl.stop servicemanager; n=0; while [ $n -lt 20 ] && pidof servicemanager >/dev/null; do n=$((n+1)); /system/bin/sleep 0.2; done; setprop skyward.directory.sdk 37; echo \"n=$n sdk=$(getprop skyward.directory.sdk) bootstrap=$(/system/bin/readlink /system/bin/bootstrap/linker64)\" > /skyward/directory.log; true'"

OLD_LIBRARIES = '''path = "/mnt/system/system/bin/servicemanager"
libraries = ["/mnt/system/system/lib64", "/system/lib64", "/vendor/lib64"]'''

NEW_LIBRARIES = '''path = "/mnt/system/system/bin/servicemanager"
libraries = ["/mnt/system/system/lib64", "/mnt/system_ext/lib64", "/vendor/lib64"]'''

ANCHOR = '''# TEE 的门房；它设好 vendor.sys.listeners.registered，KeyMint 才跟安全世界
# 说上话。
[[service]]
path = "/vendor/bin/qseecomd"
'''

MORE = '''# ramdisk 自带的 servicemanager 是 Android 14 的构建（ro.build.version.sdk=34），
# 而 ColorOS 17 的 HAL 是 Android 17 的：Android 16 在 IServiceManager 里插了
# getService2 / checkService2，addService 的方法号因此从 3 挪到 5、isDeclared
# 从 7 挪到 9。旧目录把 KeyMint 的 addService 当成别的方法接下，注册从未发生，
# HAL 又不因此退出，于是"进程活着、服务不存在"。
#
# 这里停掉 ramdisk 那份（ctl.stop 之后 init 不会自己再拉起），换已装系统自带的
# 那份接手；skyward.directory.sdk 告诉 Skyward 按 37 编号问它。只改这两点，
# 不动 publish_descriptions：写描述时用的还是旧目录，写完再换人，新目录启动时
# 自己去读 /system/etc/vintf/manifest。
#
# 已装系统那份的 interpreter 是 /system/bin/bootstrap/linker64，ramdisk 里没有
# bootstrap 这个目录，所以先给它补上：用 ramdisk 自己的 linker64（实测 37 版
# bootstrap linker 会 SIGSEGV，34 版反而能跑）；库只走已装系统那三份，把
# /system/lib64 加进去也会 SIGSEGV。
[[service]]
path = "/system/bin/sh"
args = [__ARGS__]
libraries = ["/system/lib64"]
oneshot = true
user = "root"
groups = ["root"]

[[service]]
path = "/mnt/system/system/bin/servicemanager"
libraries = ["/mnt/system/system/lib64", "/mnt/system_ext/lib64", "/vendor/lib64"]
user = "root"
groups = ["root"]

# TEE 的门房；它设好 vendor.sys.listeners.registered，KeyMint 才跟安全世界
# 说上话。
[[service]]
path = "/vendor/bin/qseecomd"
'''

src = open(TOML).read()
changed = False

if NEW_ARGS in src:
    print(f"{TOML}: the phone's own directory already takes over")
    sys.exit(0)

if OLD_ARGS in src:
    src = src.replace(OLD_ARGS, NEW_ARGS)
    changed = True
if OLD_LIBRARIES in src:
    src = src.replace(OLD_LIBRARIES, NEW_LIBRARIES)
    changed = True

if not changed:
    if src.count(ANCHOR) != 1:
        sys.exit(f"{TOML}: expected exactly one place that starts qseecomd")
    src = src.replace(ANCHOR, MORE.replace("__ARGS__", f'"{NEW_ARGS}"'))

open(TOML, "w").write(src)
print(f"{TOML}: the phone's own directory takes over before the hardware services")
