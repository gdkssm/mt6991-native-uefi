# 原生 MT6991 平台骨架

## 目的与非目标

本文定义本仓库原生 MT6991 EDK2 平台的第一层源码边界。这是接口提案，不是实现，也不代表当前已经能够构建可启动的 MT6991 固件。QEMU ArmVirt CI job 仍仅用于工具链验证。

预期的首个设备里程碑，是建立一条可审计启动路径：接受已证实的 LK handoff、保留输入 FDT、进入 EFI application，并记录返回/状态标记，且不写入设备存储。本仓库尚未实现该设备路径或其入口。它不会初始化 DRAM、显示 PHY/面板、UFS、USB、PMIC 或多核启动；这些内容在另行明确之前均不在范围内。

## Package 职责

采用原生 EDK2 分层，不依赖其他项目 checkout：

- `Silicon/MediaTek/MT6991Pkg/`（未来目录，目前不存在）：只有在每项寄存器/中断假设均有来源及置信度标签后，才放置 SoC 级定义和库。此处不放板级面板或启动策略。
- `Platforms/Xiaomi/DaliK80Pkg/`：目前包含 package DSC/DEC、通用 BootProbe 和独立的 host-only EntryProbe。运行设备身份记录为 Dali/MT6991，但目标板 handoff 尚未验证；目标 SEC/PEI、平台 FDF、启动策略和 ACPI 尚未实现；目录名不表示复用了其他仓库代码。
- `Platforms/Xiaomi/DaliK80Pkg/Applications/BootProbe/`：用于验证入口、协议及返回行为的最小标准 UEFI application。不得跳转到 OS kernel，也不得访问所有权不明的 MMIO。
- `tools/`：用于 FDT 结构、build manifest 和 boot-image metadata 的主机验证工具及其主机测试。`EntryProbe/` 是独立主机构建的 AArch64 快照二进制，不是 EDK2 模块或设备 SEC 入口。主机工具必须操作显式输入文件，且不得改动挂载的证据。

本仓库现在有 package DEC/DSC，并在 CI 中针对固定版本的上游 EDK2 构建 BootProbe。CI 校验 ARM64 EFI image，在独立的 ArmVirt/QEMU 参考固件下运行它，并上传带确定性 JSON build manifest 的 application。这仅验证 package 和 application 工作流，不会构建或启动 MT6991 固件。另有一个通过标准 `FDT_TABLE_GUID` configuration table 读取设备树的 DXE 驱动：它按运行时 FDT 审计到的根节点 compatible `mediatek,MT6991` 识别 SoC，并安装 `DaliPlatformInfo` protocol 供后续 DXE consumer 查询。该证据不证明 Dali 板级 handoff，也未证明 LK 到原生 UEFI 会提供该 configuration table；目标平台入口与运行验证仍未实现。

另有 `Platforms/Xiaomi/DaliK80Pkg/LKEntryProbe/`，它生成带 ARM64 Linux `Image` 头的寄存器快照 payload，供后续验证 LK 常见的 kernel-image 容器路径。该 payload 不是 UEFI，也未实现 Dali SEC/PEI、平台驱动、FDF 或启动策略。QEMU `virt` 仅证明该 payload 可在模拟器被装载执行，不证明 Dali LK 会接受/认证它，更不证明 Dali 入口寄存器契约。CI 产物名明确标为 `not-for-device`，不得刷入设备。

初始实现应避免自定义 PE loader，也不要为了让目录看起来完整而添加硬件驱动。

## Handoff 契约

1. 只有在选定目标 ABI 已经确定后，未来的平台入口才可消费 LK boot-v4 handoff。在 AArch64 上，只有该候选的 boot ABI 确认寄存器契约时，才能将 `x0` 视为不可信 FDT 指针；本仓库尚未确定这一点。
2. 解引用之前，验证指针对齐、FDT magic、totalsize 边界、版本兼容性，以及整个 blob 是否处于允许的地址范围内。遇到无效输入时走有界诊断路径并拒绝；不得猜测替代 FDT。
3. 保留原始 FDT 字节。后续任何 FDT 修改都必须使用独立缓冲区、报告容量/错误，并由主机测试覆盖。原始来源必须可供对照。
4. 不得仅凭 `/memory` 推断 UEFI 可用 RAM。平台内存图必须排除固件分配及所有已证实的保留范围；这些输入绑定到候选之前，不实现目标内存图构造。
5. 第一里程碑仅支持单 CPU。不能仅凭历史 FDT 数值启用 PSCI、SMP release、ACPI MADT、GIC 编程或 timer PCD。
6. 在活动启动的所有权、尺寸、stride、像素格式及可写边界均得到证实前，不发布 GOP，也不接触 scanout。

## 最小 application 验收

BootProbe 是使用标准 UEFI 协议的普通 EFI application。它应当：

- 通过已可用的 console protocol 打印确定性的起始标记；
- 在存在时通过 EDK2 标准 `FDT_TABLE_GUID` configuration-table 条目定位 FDT，使用 `FdtCheckHeader()` 只读校验，并报告 header size/version，不作修改；
- 通过 `GetMemoryMap()` 枚举内存描述符并报告 descriptor type/count 和 map key，但不宣称其与 Linux 可用内存图一致；
- 仅在标准 timer 服务可用时执行有界 event/timer 等待，然后打印完成标记；
- 向 boot manager 返回确定的 EFI status。boot manager 必须记录返回状态，并且仅按显式策略继续；不得隐式触发 reset 或 watchdog 操作。

package smoke test 的验收证据包括主机测试输出、上传的 build manifest 和产物哈希。manifest 记录源码版本、固定的 EDK2 版本、DSC 路径、target、GCC 版本、构建 flags，以及 EFI 大小/SHA-256。设备运行是独立门槛，必须获得明确授权。本里程碑不包含刷写或重启。

## 构建与测试门槛

目标构建必须固定 EDK2 版本，并记录编译器/工具版本、DSC/FDF 路径、构建 flags、源码版本和输出 SHA-256。CI 只能构建本仓库自有平台源码和固定版本的公开 EDK2 输入；不得获取或依赖 UEFI-Dali、UniXNU、payload 或用户挂载文件。

当前主机测试覆盖畸形 FDT header、截断 blob、无效 block offset 及确定性 manifest 内容。平台输入缺失时构建必须 fail closed。实现目标内存图之前，仍需增加 FDT 结构和保留范围测试。ArmVirt 参考产物不能替代目标固件检查。

## 设备候选准入门槛

在添加 MT6991 SEC/PEI 入口、目标内存图或可刷写镜像之前，必须将以下候选记录放入原生仓库证据集：

- 候选名称、精确源码版本/dirty 状态、输出文件名、字节数和 SHA-256。
- 镜像/容器格式，以及 LK 如何选择、认证、解压并进入 payload。
- 候选专属 LK 日志或有源码支撑的 AArch64 入口状态、参数寄存器、异常级别、cache/MMU 状态及栈归属契约。
- 能证明原始 FDT 正是该候选入口收到的 blob 的溯源信息；保留字节、totalsize、哈希和捕获方法。
- handoff 时的 DRAM 与保留区间，并核算固件/镜像分配。
- 后续任何设备测试的恢复路径和授权边界；满足本文档门槛不代表获准写入/重启。

当前证据集包含通用 ArmVirt/QEMU 验证和历史未绑定候选的 FDT，但不包含上述完整记录。当前 Dali 设备观察及其证据边界见 `docs/device-candidate-dali.md`；该台账明确不接纳原生镜像候选。不得用无关历史镜像填补缺口。在识别原生候选及其 handoff 输入之前，本 package 仍是通用 UEFI application 测试 harness，而不是可刷写的 MT6991 固件。
