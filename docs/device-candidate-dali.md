# Dali 设备候选证据

状态：仅为证据台账。本记录不接纳任何原生启动候选。

## 当前设备身份

| 项目 | 观察结果 | 证据边界 |
|---|---|---|
| 产品 | Xiaomi/Redmi `25060RK16C`，设备/产品 `dali` | 在当前会话中从 Android 设备属性读取。 |
| SoC | `mt6991` / `MT6991`，8 个 CPU 处理器 | 从 Android 设备属性读取；用于识别正在运行的设备，不能确定启动镜像的源码版本。 |
| 构建 | Android 17，`Redmi/dali/dali:17/CP2A.260605.016/OS4.0.3.0.XONCNXM:user/release-keys` | 当前运行时指纹。 |
| Slot/安全状态 | Slot `_a`，verified boot 为 `green`，vbmeta 设备状态为 `locked`，secureboot 为 `1` | 只读属性。未执行镜像接受或签名测试。 |
| 运行时 FDT | `/sys/firmware/fdt`，647261 字节，SHA-256 `eb04cac0ff67a95985ab98cef59aee28bd3ac81464e45d4dc07183701b2b1b4a` | Linux 运行时 FDT；未证明与传入原生 UEFI 入口的 blob 逐字节相同。 |
| FDT 保留区 | pstore `0xaec00000 + 0x410000`；framebuffer `0xfc990000 + 0x3660000` | 运行时 FDT 数值；两者均与先前 Dali 笔记一致，但不能确定 LK 阶段的空闲 RAM。 |

## 启动与交接证据

| 主张 | 证据 | 状态 |
|---|---|---|
| 原厂 Android 启动镜像格式 | 活动的 `boot_a` header 为 Android boot v4；原厂 kernel payload 以 LZ4 frame magic 开头。 | 对当前分区 header/payload 的只读检查。这不是自定义原生 payload 契约。 |
| Gzip payload 路径 | 本地 `uefi_gzip_boot.img` 为 372736 字节，SHA-256 `aea734d66903ea6d8f46aa231715f1245460880b823144483028803413a02417`；boot v4 kernel size 为 365482 字节；payload 以 gzip magic 开头且通过 gzip 校验。 | 已在本地核验产物结构。不能证明当前处于锁定状态的设备接受了它，也不能确定 LK 入口的全部状态。 |
| 现有 `test103-log_boot.img` | 581632 字节，SHA-256 `81da8f36755b97cdb5fa7c06c73beb1c864e8fc585c126070e7d55129074ba54`；Android boot v4，kernel size 573762 字节，payload magic `02 21 4c 18`（LZ4 frame/legacy 系列）。 | 仅结构审计。这是历史 Linux 测试镜像，不是原生 UEFI 候选；不据此推断 LK 接受过它。 |
| 现有 `k80_uefi_boot.img` | 9129984 字节，SHA-256 `6e7cbf21c70c419a58c2f967a0b1c2c40b77833d3d8fd045603ebeabc02c64ab`；Android boot v4，kernel size 9123699 字节，payload magic `02 21 4c 18`（LZ4 frame/legacy 系列），解析出的 header 中 ramdisk/signature 字段为零。 | 只读结构检查。文件名不能证明它是本仓库原生候选，也不能证明锁定设备接受过它。 |
| 现有 `uefi_gzip_boot.img` | 372736 字节，SHA-256 `aea734d66903ea6d8f46aa231715f1245460880b823144483028803413a02417`；Android boot v4，kernel size 365482 字节，gzip payload，解析出的 header 中 ramdisk/signature 字段为零。 | 先前已检查结构与 gzip 完整性。历史 P0 身份/来源绑定及当前 LK 接受情况仍未证实。 |
| P0 shim 执行 | 历史笔记描述 306 字节 gzip shim、boot-v4 封装、在 EL1 执行，并在复位前驻留约 100 秒。 | 历史用户/设备结果；已检查的本地产物集中没有原始 P0 镜像和构建脚本。`DDG1ENT` 来自之后 Linux kernel `primary_entry` 的 breadcrumb，不是 P0 shim 标记。 |
| LK Linux handoff | 历史 `pl_lk*.txt` 日志记录 kernel 入口 `0x80000000`、FDT `0x87c80000`（647261 字节），并记录跳入 64-bit kernel。 | 仅为 Linux 路径的 LK 日志证据。不能证明原生 UEFI 使用相同寄存器 ABI。 |

## 原生入口契约状态

现在有一个独立、由主机构建的 AArch64 入口探针，位于 `Platforms/Xiaomi/DaliK80Pkg/EntryProbe/`。其 64 字节镜像内记录布局为：offset 0 是 `EPROBE01` magic，offset 8-39 是 `x0-x3`，offset 40 是入口 SP，offset 48 是 `CurrentEL`；若从 EL1 进入，offset 56 保存 `SCTLR_EL1`，否则为零。随后探针等待。主机测试核验 ELF/raw-binary 布局及捕获顺序。探针未链接进 EDK2、未封装为 Android boot 镜像，也未在设备上运行，因此没有新增设备 ABI 证据。任何执行测试之前，必须确保链接后的记录在实际入口转换环境下可寻址且可写。探针不清理数据缓存；若读取方不在同一一致性域，且入口时缓存开启，外部读取可能看不到快照。没有明确缓存可见性方案时，不能将外部读到零值判定为入口失败。

| 契约项目 | 当前状态 |
|---|---|
| 原生镜像/源码版本、大小、SHA-256 | 缺失；尚无原生设备镜像候选。 |
| LK 对原生 payload 的选择/认证行为 | 缺失。设备当前处于锁定状态且 verified boot 为 green；这不意味着做过自定义镜像接受测试。 |
| 压缩/容器层 | 有历史 gzip shim 和 boot-v4 证据；精确原生封装/入口绑定缺失。原厂 LZ4 是另一项独立观察。 |
| 入口地址与参数寄存器（`x0-x3`） | 原生 UEFI 情况缺失。LK 日志中的 Linux FDT 地址不能确定入口使用哪个寄存器。 |
| 异常级别、栈归属、cache/MMU 状态 | 历史 P0 shim 记录为 EL1 执行；其余状态及候选绑定缺失。 |
| 原生入口处 FDT 身份 | 缺失。上文记录了 Linux 运行时 FDT 哈希，但没有原生入口捕获证明身份。 |
| handoff 时可用内存图及完整保留区核算 | 缺失。不能假定运行时 `/proc/iomem` 和 FDT 保留区等同于 LK 到 UEFI handoff 时的可用范围。 |
| 恢复路径与设备测试授权 | 本候选记录未登记设备写入/重启授权。 |

## 决策

设备身份及若干板级内存数值与 Dali/MT6991 历史记录一致，但证据不足以接纳原生 UEFI 启动候选或实现目标 SEC 入口。下一步准入工作必须将一个原生镜像绑定到其精确容器、LK 行为、入口状态和 FDT 来源。在此之前，原生 package 应保持为通用 EDK2 应用测试 harness，不生成或刷写目标镜像。
