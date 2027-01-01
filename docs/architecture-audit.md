# MT6991 / Dali 外部架构历史审计（2026-12-29）

## 范围

本文保留的是对独立 UEFI-Dali 工程 `/tmp/uefi-src/uefi`、基线 `7fd1759281f285050c860ac996f385a8150a3cf1` 的历史只读审计记录，并非本仓库代码或构建基线。用户已明确本项目只在 `gdkssm/mt6991-native-uefi` 内独立实现，不引入 UEFI-Dali/UniXNU 代码、构建步骤或产物；Mu-MediaTek 仅为可选架构参考。未修改外部工程、未刷机、未重启。

## 历史审计结论（非本项目实现）

当时被审计的外部工程包含 `MT6991Pkg + daliPkg + DaliShim + FV 内嵌 RAM FAT`。这只描述外部历史工程，不能作为本仓库 native 架构基线或实现状态。本仓库当前缺少 MT6991 SEC/PEI 设备入口；已有 generic EDK2 package/BootProbe 和 host-only 审计工具，目标设备 handoff ABI 仍未证实。

### 外部审计中记录的平台配置

当时检查的外部文件 `Silicon/MediaTek/MT6991Pkg/MT6991Pkg.dsc.inc` 显式设置：

- CoreCount=1、ClusterCount=1（这是当前固件编译配置，不能据此断言完整 CPU 拓扑已支持）；
- GICD `0x0C400000`、GICR `0x0C440000`；
- Arm generic timer IRQ：virtual 27、secure 29、physical 30、hyp 26。

因此仅能确认该外部历史 DSC 存在这些显式配置；这不能排除本仓库仍缺少目标 GIC/timer 配置，也不能断言硬件拓扑已支持。不得将外部设置直接作为本仓库常量。

当时被审计的外部 MT6991 `MemoryMapLib` 从传入 FDT 建内存地图，PlatformLib 检查 FDT、内存窗口和保留内存；外部 app 仓库 DTS `/var/minis/workspace/dali/kernel/dts/mt6991-xiaomi-dali.dts` 标注 16 GiB 设备及 reserved memory。这些是历史外部实现观察，不是本仓库源码或当前候选 handoff 验证。

### 已有 boot 和 payload 闭环

- 被审计的外部工程含 `BootShim/DaliShim.S`，这是外部历史实现，不在 native 仓库内。当前设备 stock `boot_a` 的 kernel payload 可观察到 LZ4 frame；独立历史 P0 记录为 LK 接受 gzip shim、在 EL1 执行并驻留约 100 s。LK Linux 日志记录 kernel 入口 `0x80000000` 与 FDT `0x87c80000`/647261 B。它们支持对应 Linux handoff/gzip shim 历史，但不能推出本仓库 native UEFI 的 `x0` FDT ABI、cache/MMU 状态或镜像认证契约。
- Native 当前有 EDK2 package DSC、应用级 BootProbe（`Platforms/Xiaomi/DaliK80Pkg/Applications/BootProbe`）和独立 host 构建的 `EntryProbe.S`。EntryProbe 的 64-byte `EPROBE01` record 保存 `x0-x3`（offset 8-39）、entry SP（40）、CurrentEL（48）及 EL1 下的 SCTLR_EL1（56；其他 EL 为 0），随后 WFE；不调用固件或访问 MMIO。CI host 测试验证其 AArch64 ELF/bin 布局，但它尚未接入 SEC、没有 LK 入口集成，也未在设备运行，因此不证明 handoff ABI。候选 payload、入口地址和 FDT 来源绑定后，才进入 SEC/打包集成；当前不生成可刷写镜像。

以下均是当时被审计的外部工程实现描述，不属于本仓库；其中 UniXNU payload 不是本项目依赖或迁移目标：

- 外部 `dali.fdf` 将 RAW payload FAT 镜像嵌入 FV。
- 外部 `PayloadDxe.c` 通过 `GetSectionFromAnyFv()` 取得 RAW section，并以只读 Block I/O 发布。
- 外部 `DiagnosticBdsDxe.c` 检查 payload FAT 卷、唯一性和配置，并安装 FDT configuration table。
- 外部 `DisplayDxe.c` 依据 LK scanout/FDT 参数创建 GOP；无有效线性 scanout 时禁用 GOP。
- 外部 `make_payload.py` 生成 `EFI/UniXNU` FAT payload；其历史体积限制不适用于 native 项目。

### Watchdog / reset 边界

被审计外部工程的 `PlatformLib.c` 在检查 FDT watchdog 节点与地址契约后停止 LK watchdog；外部 `DiagnosticBdsDxe.c` 有显式 policy 控制的 recovery/reset qualification。它们不是本仓库实现。任何未来 native watchdog/reset 代码都必须基于本仓库证据设计，并保守保持默认不触发硬件副作用。

### 还未验收的部分

1. 通用 EDK2 package 和 BootProbe EFI application 已在 ArmVirt/QEMU 构建运行；这不是 MT6991 固件，也不验证设备入口、LK handoff 或目标内存图。
2. GIC/timer、内存、显示等历史值仍需绑定到精确固件候选并形成来源/置信度表；不得由未绑定 FDT 升格为平台常量。
3. UFS、USB、PMIC 等不是第一阶段启动闭环的前置条件；复用 LK 初始化状态时不应为完整性而默认引入这些驱动。

## 建议的下一步

通用 package、BootProbe 和 ArmVirt/QEMU CI 已形成非设备启动闭环。下一阶段只能从 native 项目自身的目标候选建立设备契约：记录准确的源码 revision、镜像格式/身份、LK 到 UEFI 入口寄存器与调用约定、原始 FDT 来源，以及镜像认证/恢复限制。当前证据集未包含绑定到 native 目标候选的完整记录，故目标平台实现仍阻塞；不能用通用 QEMU 成功或历史硬件数值替代。旧工程材料不进入源码、构建或验收依赖。

设备验证仍须单独授权；涉及刷写时必须先备份并执行写后回读校验。

## 历史审计路径（仅用于来源追溯）

以下路径属于 2026-12-29 外部只读审计记录，不是本仓库文件、子模块或构建依赖：

- `/tmp/uefi-src/uefi/Silicon/MediaTek/MT6991Pkg/MT6991Pkg.dsc.inc`
- `/tmp/uefi-src/uefi/Silicon/MediaTek/MT6991Pkg/Library/MemoryMapLib/MemoryMapLib.c`
- `/tmp/uefi-src/uefi/Silicon/MediaTek/MT6991Pkg/Library/PlatformLib/PlatformLib.c`
- `/tmp/uefi-src/uefi/Platforms/Xiaomi/daliPkg/Drivers/PayloadDxe/PayloadDxe.c`
- `/tmp/uefi-src/uefi/Platforms/Xiaomi/daliPkg/Drivers/DiagnosticBdsDxe/DiagnosticBdsDxe.c`
- `/tmp/uefi-src/uefi/Platforms/Xiaomi/daliPkg/Drivers/DisplayDxe/DisplayDxe.c`
- `/tmp/uefi-src/uefi/tools/make_payload.py`
- `/var/minis/workspace/dali/kernel/dts/mt6991-xiaomi-dali.dts`
