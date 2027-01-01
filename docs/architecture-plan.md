# MT6991 新方案架构计划（2026-12-29）

## 本方案边界

这是当前唯一活动方向：在本仓库 `gdkssm/mt6991-native-uefi` 内建设 MT6991 原生平台。`localhosts-A/UEFI-Dali` 仅可作为可选备用参考；本项目的架构、代码、验证和 CI 不得依赖其源码、构建步骤、产物或仓库可用性。UniXNU 不是本项目依赖。既有文档中对旧工程的描述仅作为历史审计记录。

短期目标是建立 MT6991 SoC/板级能力与 LK handoff 的可追溯硬件契约，随后依据实际缺口逐项补驱动；后续逐步减少对 LK 遗留状态的依赖。验证工作以本仓库内的源代码、工具和可复现 CI 为主；参考外部资料时必须可跳过，且不得成为构建或验收前置条件。

## 当前仓库状态

当前仓库已有正式 `DaliK80Pkg` DEC/DSC、BootProbe EFI application、FDT header host validator 和可复现 build manifest。固定 EDK2 CI 成功构建应用，并在独立 ArmVirt/QEMU 固件下验证应用入口、FDT configuration table 缺失分支和 UEFI memory map 查询。尚无 MT6991 SEC/PEI/DXE 平台固件、LK handoff entry、设备内存映射、GOP 或可启动目标镜像；QEMU 结果不代表设备适配或启动。

## 与 Mu-MediaTek 的关系

继续借用 Mu-MediaTek 的包分层、EDK2 通用协议、ACPI 组织、GOP/驱动集成方法；不复制 MT6895/MT6989 的 SoC 寄存器或 PHY 初始化。`MT6991Pkg` 负责 SoC 公共硬件事实；`daliPkg` 负责 K80 Ultra 板级、面板、PMIC/按键、payload、BDS 与 ACPI 板级资源。

## 分阶段推进

### 阶段 A：架构基线与安全审计（第一步）

1. 以本仓库提交和 CI 为唯一活动基线；旧 UEFI-Dali 仅作可选参考，不引入为源码或外部固件子模块。
2. 审核 MT6991 SoC/板级分层、LK handoff、Display/GOP ownership 与未来 payload 入口边界。
3. 对照 Mu-MediaTek 只提取可复用的软件包分层方法，不复制其他 SoC 寄存器或 PHY 初始化。
4. 明确硬件地址、中断、拓扑的来源证据，并为无来源项标记 `unverified`。
5. 先提交可离线运行的文档、审计工具和 CI；不刷机、不重启、不触发设备副作用。

### 阶段 B：补齐 MT6991 硬件契约

- 对照可追溯的 Dali DTS、LK handoff 记录和已有只读设备证据，给内存、GIC/timer、framebuffer、按键、RGU、UFS/USB/PMIC 逐项标注来源和可信度。
- 将已验证能力与未实现外设分开；只对存在明确缺口的 SoC/板级驱动提出改动。
- 新增的 payload、BDS 和启动测试必须在本仓库内独立设计与实现；旧 UEFI-Dali 可提供可选参考，但不得成为构建或运行依赖。
- 设备写入/重启仍须单独授权。

### 阶段 C：MT6991 平台事实补齐

优先以公开 vendor kernel/DTS、原厂镜像中的 DTB、LK 传入 FDT 和实机只读信息交叉核实：内存、GIC、CPU topology、timer、display/framebuffer、UFS、USB、PMIC/GPIO、ACPI 资源。每项登记来源、偏移/地址、可信度和验证方法。先复用 LK 已初始化硬件，再逐项把初始化迁入 UEFI，避免一次性实现整套 PHY/面板。

### 阶段 D：原生启动器架构决策

在阶段 A/B 的证据基础上，评估本项目自有的 UEFI application、Boot Manager 与 Linux handoff 设计。遵守标准 UEFI ABI 和事件语义；不调用 UniXNU，不复用其 payload 或 loader。自定义 PE loader 只有在明确 ABI、生命周期和对照测试后才可讨论，不能把绕过标准协议的直接跳入口当默认方案。

## 第一项可执行工作与风险

阶段 A 的仓库与安全审计、通用 BootProbe 闭环已完成。下一项是 native 项目的设备适配准入审查，而不是默认选择旧镜像：从本项目目标固件候选中确认源码 revision、镜像身份、LK 入口约定及匹配的原始 FDT/启动记录。若候选或记录尚未进入本项目证据集，应先补齐这些输入或明确标注阻塞；证据绑定前不添加板级地址、寄存器初始化或目标内存 map。重点核对：

- `MT6991Pkg.dsc.inc` 的 GIC/timer/core 参数来源；
- `PlatformLib` / `MemoryMapLib` 与 LK FDT/启动内存区的吻合；
- `PayloadDxe` 的 FV 资源生命周期和错误处理；
- `DiagnosticBdsDxe` 启动项/恢复策略是否会 reset 或 watchdog；
- `DisplayDxe` 是否对已由 LK 初始化的显示硬件进行了有意接管，是否与 framebuffer ownership 冲突；
- FDF、payload 生成和最终 FV 中 payload 的哈希/偏移闭环。

主要风险：当前本地 UEFI-Dali 仓库带有子模块 `Silicon/Silicium/OpensslPkg/Library/OpensslLib/openssl` 的既存修改，审计和构建不能清理、checkout 或覆盖它；构建过程可能写 Build 产物。提交新方案成果时应使用独立 worktree/分支，并且只提交本任务创建的文件。

## 安全边界

本计划没有执行刷写、重启、设备写入或 CI workflow。用户尚未授权任何新固件设备验证。现有 app 仓库中的未提交修改保持原样。
