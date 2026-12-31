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

1. `make_payload.py` 当前内置 `HelloPayload.efi`、`SampleDriver.efi`，但它们被放在 `unixnu.toml` 所用目录下，不能单独证明标准 UEFI application 能由 BDS 从 RAM FAT 启动并返回。
2. 当前 BDS 将现有 DarwinBoot/UniXNU 作为启动后端；本审计没有改变此行为。新方向应先增加可选独立测试应用入口，不移除或改写现有后端。
3. GIC/timer、内存、显示等值需形成来源/置信度表：官方 BSP、原厂 DT/FDT、实机只读捕获、当前编译配置、待验证假设分别标记。MT68xx 值只能作为结构参考。
4. UFS、USB、PMIC 等尚非 RAM payload 最小闭环的前置条件；本阶段不应把它们设为默认启动依赖。

## 建议的下一步（固定方案，不扩大范围）

新增一个最小 `UEFI_APPLICATION` 测试程序，输出固定标记和有限的 UEFI 环境摘要后返回 `EFI_SUCCESS`；通过独立 payload policy 选择它，从已存在的只读 RAM FAT 启动。验收应区分：BDS 找到卷/文件、LoadImage 成功、StartImage 进入、应用输出、应用正常返回、BDS 恢复。默认构建和现有 UniXNU 启动路径保持不变。

先在独立 UEFI-Dali 干净 worktree/分支实施和构建，不碰其当前 OpenSSL 子模块修改，也不刷机。构建产物审计通过后，再由用户决定是否进入设备验证；设备验证前仍需明确刷写授权。

## 证据文件

- `/tmp/uefi-src/uefi/Silicon/MediaTek/MT6991Pkg/MT6991Pkg.dsc.inc`
- `/tmp/uefi-src/uefi/Silicon/MediaTek/MT6991Pkg/Library/MemoryMapLib/MemoryMapLib.c`
- `/tmp/uefi-src/uefi/Silicon/MediaTek/MT6991Pkg/Library/PlatformLib/PlatformLib.c`
- `/tmp/uefi-src/uefi/Platforms/Xiaomi/daliPkg/Drivers/PayloadDxe/PayloadDxe.c`
- `/tmp/uefi-src/uefi/Platforms/Xiaomi/daliPkg/Drivers/DiagnosticBdsDxe/DiagnosticBdsDxe.c`
- `/tmp/uefi-src/uefi/Platforms/Xiaomi/daliPkg/Drivers/DisplayDxe/DisplayDxe.c`
- `/tmp/uefi-src/uefi/tools/make_payload.py`
- `/var/minis/workspace/dali/kernel/dts/mt6991-xiaomi-dali.dts`
