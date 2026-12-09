# caihong（OnePlus Pad Pro / OPD2404）适配状态

一条记录，供接手的人从结论处继续，不必重走一遍反汇编和抓日志。

## 已解决

- MTP、拔线重连 adb 看门狗。
- 开机读不出启动槽位：补 `android.hardware.boot-service.qti`。
- fastbootd 黑屏：切 fastboot 前 `sys.usb.ffs.ready` 被 `none` 规则清 0，
  由 `zzzzzzzzzzzzz-fastboot-ready.py` 补上。
- 开机等 15 秒：`isDeclared` 空等，由 `zzzzzzzzzzzzzzzzzzzzz-init-props.py`
  实现 `[init].properties` 并设 `skyward.directory.sdk="37"`。
- 自动旋转：已放弃，开关和 `[orientation]` 段均已删除。

## 未解决：图案解锁带锁的 /data

现象：`gatekeeper verify` 走完整条链路，TA 返回 **-10020**。

已确证的部分：

- `gkPassword`（64 字节）与 handle（58 字节）被 TA 端到端认可。
- 按 tid 归属日志后得到的语义：`-38` = 密码被拒，`-30` = 密码对但 handle 不认，
  `-10020` = 两者都对、卡在校验之后的一步。
- `-10020` 是 TA 内部码：四个 HAL 库（`libqtigatekeeper`、`libkeymasterdeviceutils`、
  `libgatekeeper`、`libminkdescriptor`）按 `-10020` 和 `0x2724` 字节扫描，一处都没有。

已排除的原因（勿重试）：

- `failure_counter` 锁死：值为全零。
- TEE 目录缺失：`/data/vendor/tzstorage`、`qtee`、`tui` 在 ColorOS 上也全空，空是常态。
- `/data` 未挂载：`dm-19` → `/data` f2fs rw，由 skyward 自己在开机 32.6 秒挂上。
- `spu_init` 失败：反汇编证明它恒返回 0。
- `libkeymasterdeviceutils.so` 版本不一致。
- keymint 崩溃干扰：把 keymint 冻结会让整条解锁流程卡死，说明它同步参与，
  但它平时响应正常。
- HAL 校验调用者 uid、调错方法号/参数顺序、凭据应为裸 32 字节 scrypt 值。

最后一条未验证的环境差异：recovery 里没有 `ssgtzd`（ColorOS 有，pid 1660 左右），
它是 QTI 给 TA 提供 SSD 安全存储的守护进程。`qseecomd` 在 recovery 里是在跑的。
手动拉起需要 `LD_LIBRARY_PATH=/vendor/lib64:/vendor/lib64/hw:/mnt/system/system/lib64`
（`libdmabufheap.so` 只在 `/mnt/system/system/lib64`），但需要 init 的两个 socket
（`ssgtzd`、`ssgtz_opener`），是否能在 recovery 里常驻未验证。

另外：ColorOS 自带的 recovery 不具备解密功能（只有重启、格式化），没有可对照的官方实现。

## 密码学事实（三重验证过，勿重新推导）

- 图案编码：AOSP `LockPatternUtils.patternToByteArray`，`res[i] = row*3+col+'1'`，
  即 ASCII `'1'..'9'`。
- `.pwd` 布局：`credentialType u32(BE)=1 | scryptLogN=9 | scryptLogR=3 | scryptLogP=1 |
  saltLen u32(BE)=16 | salt(16) | handleLen u32(BE)=58 | handle(58) | pinLength u32(BE)=-1`，共 93 字节。
  由此 N=512、r=8、p=2。
- `stretched`（32 字节）= `scrypt(pattern, salt, n=512, r=8, p=2, dklen=32)`。
- `gkPassword`（64 字节）= `SHA512(zeroPad128(b"user-gk-authentication") || stretched)`。
- `personalized_hash(pers, msg)` = `SHA512(zeroPad128(pers) || msg)`。
- `.spblob` 为 AES-GCM，`0300` + 12 字节 IV + 密文 + 16 字节 tag；AAD 是 gatekeeper
  token，离线绕不过去（候选 key × AAD 组合全部 GCM tag 失败）。
- 本机图案为 `8569`；handle 前 16 字节 = `006d5498b0cd4212550000000000000000`，
  secure_id = `6d5498b0cd421255`。

## 诊断手册

- 抓 HAL 日志：`nc -Uu -l -s /dev/socket/logdw > dump`。**必须 `-Uu`**：liblog 用
  SOCK_DGRAM，只给 `-U` 会 `EPROTOTYPE(-91)`。
- logdw 记录的 framing：`[tid:u16 LE][sec:u32 LE][nsec:u32 LE][prio:u8][tag]\0[msg]\0`。
  没有 pid，但有 tid；不是 28 字节的 `logger_entry` 头，按那个解会全乱码。
- 进程归属：keymint 和 gatekeeper 的 comm 都是 `android.hardwar`（只有 15 字符），
  必须按 tid 归属，或用 `ps -A -o PID,NAME | grep 全名`。
- 反汇编：`objdump` 2.38 不支持 aarch64，用 capstone；`.rela.dyn` 是 APS2 打包格式。

## 历史教训（勿重蹈）

- `VERIFY` 方法号改成 1 就是 `deleteAllUsers`。曾误改一次，删掉了全部用户凭据，
  ColorOS 无法解锁，只能格式化 data。`zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-never-one.py`
  是硬保险，**永远不要动 VERIFY 常量**。
- `push_files` 传空串会把文件清空（发生过三次）。每次推送必须带真实内容。
- 判断一个进程加载了哪个库，只看 `/proc/<pid>/maps`，不要凭库路径推测。
- `/system` 是 tmpfs，重启即还原；`/dev/socket/logdw` 不在了要手工建。
- 补丁是「后加补丁的锚点来自前一补丁生成的文本」，所以链条中间的补丁不能单独删。
  真要停用链尾的补丁，得同时加一个撤销补丁把已经打进源码的改动摘掉，否则改动会留在源码里。

## 现在的调试打点（保留，只打日志不改行为）

- `zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-reply-raw.py`：把 verify 的原始回包打进日志。
- `zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-drop-probe.py`：把三次额外探测摘掉（本文件）。
