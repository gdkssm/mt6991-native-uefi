# MT6991 / Dali 新架构只读审计（2026-12-29）

## 范围

只读审计独立 UEFI-Dali 工程 `/tmp/uefi-src/uefi`，基线 `7fd1759281f285050c860ac996f385a8150a3cf1`，并对照 Mu-MediaTek 与当前 dali DTS。未修改 UEFI-Dali 工程、未刷机、未重启。

## 审计结论

现有 `MT6991Pkg + daliPkg + DaliShim + FV 内嵌 RAM FAT` 是新架构的正确基线。当前缺口不是缺少新平台骨架，而是尚无独立 EFI 应用的启动/返回验收闭环，也缺少参数证据清单集中记录。

### 已明确存在的 MT6991 平台配置

`Silicon/MediaTek/MT6991Pkg/MT6991Pkg.dsc.inc` 显式设置：

- CoreCount=1、ClusterCount=1（这是当前固件编译配置，不能据此断言完整 CPU 拓扑已支持）；
- GICD `0x0C400000`、GICR `0x0C440000`；
- Arm generic timer IRQ：virtual 27、secure 29、physical 30、hyp 26。

因此之前“GIC/timer 可能没有显式配置”的疑点已排除。仍应把这些值的证据来源列入硬件契约文档，并确认多核拓扑对目标 XNU/其他 OS 的影响。

MT6991 `MemoryMapLib` 从传入 FDT 建内存地图；PlatformLib 对 FDT、内存窗口和保留内存作检查。DTS 在 app 仓库 `/var/minis/workspace/dali/kernel/dts/mt6991-xiaomi-dali.dts`，其内容标注 16 GiB 设备并包含 Dali reserved memory。该 DTS 是项目侧证据，不等同于 UEFI 当前实机完整 handoff 验证。

### 已有 boot 和 payload 闭环

- `BootShim/DaliShim.S` 适配 LK boot-v4 / legacy LZ4 后定位并进入 FD。
- `dali.fdf` 将 RAW payload FAT 镜像嵌入 FV。
- `PayloadDxe.c` 通过 `GetSectionFromAnyFv()` 取得 RAW section，并以只读 Block I/O 发布。
- `DiagnosticBdsDxe.c` 检查 payload FAT 卷、唯一性和配置，并安装 FDT configuration table。
- `DisplayDxe.c` 依据验证过的 LK scanout/FDT 参数创建 GOP；无有效线性 scanout 时禁用 GOP。
- `make_payload.py` 生成 `EFI/UniXNU` 目录和 FAT payload，并检查体积；带 XNU 时上限 24 MiB，原因是 48 MiB 曾导致 DXE 连续分配失败。

### Watchdog / reset 边界

MT6991 `PlatformLib.c` 在 FDT watchdog 节点与地址契约通过检查后停止 LK 继承的 watchdog；代码注释称 RGU 契约来自 MT6991 官方 BSP。`DiagnosticBdsDxe.c` 有基于显式 policy 的 recovery/reset qualification 路径。此行为具有实际硬件影响，后续任何代码改动都应维持现有资格门槛，不应为架构整理改变默认 reset policy。

### 还未验收的部分

1. 通用 EDK2 package 和 BootProbe EFI application 已在 ArmVirt/QEMU 构建运行；这不是 MT6991 固件，也不验证设备入口、LK handoff 或目标内存图。
2. GIC/timer、内存、显示等历史值仍需绑定到精确固件候选并形成来源/置信度表；不得由未绑定 FDT 升格为平台常量。
3. UFS、USB、PMIC 等不是第一阶段启动闭环的前置条件；复用 LK 初始化状态时不应为完整性而默认引入这些驱动。

## 建议的下一步

通用 package、BootProbe 和 ArmVirt/QEMU CI 已形成非设备启动闭环。下一阶段只能从 native 项目自身的目标候选建立设备契约：记录准确的源码 revision、镜像格式/身份、LK 到 UEFI 入口寄存器与调用约定、原始 FDT 来源，以及镜像认证/恢复限制。当前证据集未包含绑定到 native 目标候选的完整记录，故目标平台实现仍阻塞；不能用通用 QEMU 成功或历史硬件数值替代。旧工程材料不进入源码、构建或验收依赖。

设备验证仍须单独授权；涉及刷写时必须先备份并执行写后回读校验。

## 证据文件

- `/tmp/uefi-src/uefi/Silicon/MediaTek/MT6991Pkg/MT6991Pkg.dsc.inc`
- `/tmp/uefi-src/uefi/Silicon/MediaTek/MT6991Pkg/Library/MemoryMapLib/MemoryMapLib.c`
- `/tmp/uefi-src/uefi/Silicon/MediaTek/MT6991Pkg/Library/PlatformLib/PlatformLib.c`
- `/tmp/uefi-src/uefi/Platforms/Xiaomi/daliPkg/Drivers/PayloadDxe/PayloadDxe.c`
- `/tmp/uefi-src/uefi/Platforms/Xiaomi/daliPkg/Drivers/DiagnosticBdsDxe/DiagnosticBdsDxe.c`
- `/tmp/uefi-src/uefi/Platforms/Xiaomi/daliPkg/Drivers/DisplayDxe/DisplayDxe.c`
- `/tmp/uefi-src/uefi/tools/make_payload.py`
- `/var/minis/workspace/dali/kernel/dts/mt6991-xiaomi-dali.dts`
