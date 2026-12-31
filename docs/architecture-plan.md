# MT6991 新方案架构计划（2026-12-29）

## 本方案边界

这是当前唯一活动方向：基于独立 UEFI-Dali 项目建设 MT6991 原生平台。旧 UniXNU `LoadImage → StartImage` framebuffer 诊断实验已移至 `archive/legacy-unixnu-diagnostics/`，旧 patch 不再由活动 CI 自动应用。

HelloPayload、SampleDriver、UEFI 菜单/返回，以及 source-built XNU 的若干真机结果，依据 `notes_uefi_dali_research.md` 作为既有基线，不重复实现或重复验证。短期目标是建立 MT6991 SoC/板级能力与 LK handoff 的可追溯硬件契约，随后依据实际缺口逐项补驱动；后续逐步减少对 LK 遗留状态的依赖。

## 已有实现（本地只读审阅）

独立工程：`/tmp/uefi-src/uefi`
远端：`https://github.com/localhosts-A/UEFI-Dali.git`
审阅基线：`7fd1759281f285050c860ac996f385a8150a3cf1`

已存在 MT6991 SoC 包：

- `Silicon/MediaTek/MT6991Pkg/MT6991Pkg.dsc.inc`
- `Silicon/MediaTek/MT6991Pkg/MT6991Pkg.dec`
- `Silicon/MediaTek/MT6991Pkg/Sec/`
- `Silicon/MediaTek/MT6991Pkg/Library/PlatformLib/`
- `Silicon/MediaTek/MT6991Pkg/Library/MemoryMapLib/`
- `Silicon/MediaTek/MT6991Pkg/Library/RamoopsSerialPortLib/`

已存在 Xiaomi 板级包：

- `Platforms/Xiaomi/daliPkg/dali.dsc`
- `Platforms/Xiaomi/daliPkg/dali.fdf`
- `Platforms/Xiaomi/daliPkg/Drivers/PayloadDxe/`
- `Platforms/Xiaomi/daliPkg/Drivers/DiagnosticBdsDxe/`
- `Platforms/Xiaomi/daliPkg/Drivers/DisplayDxe/`
- `Platforms/Xiaomi/daliPkg/Library/KeypadDeviceLib/`

`dali.dsc` 已 include `MT6991Pkg/MT6991Pkg.dsc.inc`，并声明 MT6991 SMBIOS、内存/栈 PCD、平台组件。MT6991 include 当前采用 GIC `0x0C400000` / `0x0C440000`、架构 timer PCD，以及自有 MemoryMapLib、PlatformLib、ramoops serial；这部分参数仍需按设备事实核对，不能因编译通过就视为正确。

`PayloadDxe.c` 从固件 FV 的 RAW section 取出 FAT 镜像，校验长度/BPB/签名，发布只读 Block I/O。`dali.fdf` 把 `$(DALI_PAYLOAD_IMAGE)` 作为 RAW section 放进 FV。`DiagnosticBdsDxe.c` 独立扫描唯一 UniXNU 配置卷、注册启动项、执行诊断 BDS 策略。该设计与“固件内嵌 payload、减少运行时文件系统变量”的新方向吻合，但当前 UniXNU 启动仍最终经过标准 `LoadImage/StartImage`；本计划不把它误称为已绕过旧调用链。

## 与 Mu-MediaTek 的关系

继续借用 Mu-MediaTek 的包分层、EDK2 通用协议、ACPI 组织、GOP/驱动集成方法；不复制 MT6895/MT6989 的 SoC 寄存器或 PHY 初始化。`MT6991Pkg` 负责 SoC 公共硬件事实；`daliPkg` 负责 K80 Ultra 板级、面板、PMIC/按键、payload、BDS 与 ACPI 板级资源。

## 分阶段推进

### 阶段 A：架构基线与安全审计（第一步）

1. 固定独立 UEFI-Dali 基线、submodule revision、dirty 状态；不触碰 app 工作树的现有杂项。
2. 审核 MT6991 SoC/板级分层边界、FDF payload 入口、BDS 注册和启动策略、DaliShim/LK handoff、Display/GOP ownership。
3. 对照 Mu-MediaTek 找公共层和硬件特定层；输出“已存在/缺失/待实测”表。
4. 明确 `MT6991Pkg` 中每项地址/中断/拓扑的来源证据，并为无来源项标记 `unverified`。
5. 只提交文档或测试 harness；不刷机、不重启、不触发设备副作用。

### 阶段 B：补齐 MT6991 硬件契约

- 对照最新 UEFI-Dali、Dali DTS、LK handoff 和已有真机日志，给内存、GIC/timer、framebuffer、按键、RGU、UFS/USB/PMIC 逐项标注来源和可信度。
- 将已验证能力与未实现外设分开；只对存在明确缺口的 SoC/板级驱动提出改动。
- 维持当前 payload、BDS 和已通过启动路径作为回归基线，不因新平台化重复造 EFI loader 测试。
- 后续代码变更在独立 UEFI-Dali worktree 验证；设备写入/重启仍须单独授权。

### 阶段 C：MT6991 平台事实补齐

优先以公开 vendor kernel/DTS、原厂镜像中的 DTB、LK 传入 FDT 和实机只读信息交叉核实：内存、GIC、CPU topology、timer、display/framebuffer、UFS、USB、PMIC/GPIO、ACPI 资源。每项登记来源、偏移/地址、可信度和验证方法。先复用 LK 已初始化硬件，再逐项把初始化迁入 UEFI，避免一次性实现整套 PHY/面板。

### 阶段 D：后续 loader 架构选项（独立决策点）

在阶段 A/B 的证据基础上，再决定是否要把 UniXNU 改为 firmware built-in EFI module、标准 Boot Manager application、或自定义 PE loader。手动调用 PE entry 不是默认架构：它绕过标准 UEFI ABI/事件语义，风险高，必须先有最小 EFI app 的对照证据和明确入口 ABI。不能仅凭旧链现象就把直接跳入口当修复方案。

## 第一项可执行工作与风险

第一项是阶段 A 的只读审计，不直接改启动代码。重点核对：

- `MT6991Pkg.dsc.inc` 的 GIC/timer/core 参数来源；
- `PlatformLib` / `MemoryMapLib` 与 LK FDT/启动内存区的吻合；
- `PayloadDxe` 的 FV 资源生命周期和错误处理；
- `DiagnosticBdsDxe` 启动项/恢复策略是否会 reset 或 watchdog；
- `DisplayDxe` 是否对已由 LK 初始化的显示硬件进行了有意接管，是否与 framebuffer ownership 冲突；
- FDF、payload 生成和最终 FV 中 payload 的哈希/偏移闭环。

主要风险：当前本地 UEFI-Dali 仓库带有子模块 `Silicon/Silicium/OpensslPkg/Library/OpensslLib/openssl` 的既存修改，审计和构建不能清理、checkout 或覆盖它；构建过程可能写 Build 产物。提交新方案成果时应使用独立 worktree/分支，并且只提交本任务创建的文件。

## 安全边界

本计划没有执行刷写、重启、设备写入或 CI workflow。用户尚未授权任何新固件设备验证。现有 app 仓库中的未提交修改保持原样。
