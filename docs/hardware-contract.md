# MT6991 / Dali 硬件契约证据表（2026-12-29）

范围：阶段 B 的只读证据整理。没有设备写入、重启或固件修改。值的“有来源”不等于已由当前 UEFI 构建或在当前固件版本上实测。

## 证据等级

- **A：独立设备/厂商数据**：运行中设备导出的 FDT 或官方 BSP/手册；现有 `stock.fdt` / `cur.dtb` 可解析且含 MT6991 平台字段，但捕获方式、时间和固件候选均未绑定，因此不能视为当前候选的 A 级证据。
- **B：项目侧 MT6991 DTS**：`/var/minis/shared/tmp_backup_2026-12-13/mt6991.dtsi` 与 `dali.dts`，可作为目标平台设备树参考，但快照来源和与当前固件的对应关系仍需确认。
- **C：固件实现/构建配置**：隔离 UEFI-Dali 基线 `7fd1759281f285050c860ac996f385a8150a3cf1`（branch `mt6991-efi-app-smoke`，干净；另一原始仓库仅有 OpenSSL 子模块 dirty）。证明实现当前假定，不证明硬件事实。
- **D：历史项目笔记/既有验收记录**：可证明曾经的观察，不替代当前二进制的独立复核。

## 契约表

| 项目 | 证据与值 | 当前实现/行为 | 等级与结论 | 下一步 |
|---|---|---|---|---|
| GIC distributor / redistributor | 项目 DTS 与 `stock.fdt` / `cur.dtb` 均列出 GICv3 GICD `0x0c400000/0x40000`、GICR `0x0c440000/0x200000`；历史 kernel log 显示 redistributor region 从 `0x0c440000` 开始，CPU0-7 stride `0x20000` | 当前目标固件实现仍未纳入本仓库；历史 UEFI PCD/MMU map 仅说明旧实现假设 | B+C+D，另有两份来源未绑定的历史 FDT 交叉一致；非当前候选验证 | 取得候选绑定 FDT 后复核 GICD/GICR 与 frame 数；在此之前不据此定平台 PCD |
| 架构 timer | 项目 DTS 与两份历史 FDT 均报告 `clock-frequency=13000000`、PPI 13/14/11/10；历史设备 kernel log 报告 13 MHz | 本仓库没有 timer driver 或目标平台 PCD | B+D，另有两份来源未绑定的历史 FDT 交叉一致；频率有设备 log 支持，未验证候选 UEFI timer 配置 | 候选绑定后核对 timer PPI 与固件消费语义；不从 FDT IRQ 值直接推导 UEFI PCD |
| CPU topology | 项目 DTS 与两份历史 FDT 均列出 8 个 MPIDR：`0,0x100…0x700`；FDT cpu-map 表示 4+3+1 clusters，历史 kernel log PPI partition 亦为 4+3+1 | 本仓库没有 CPU bring-up、ACPI/MADT 或 PSCI 实现 | B+D，另有两份来源未绑定的历史 FDT 交叉一致；反映 blob/历史日志，不证明当前固件拓扑 | 需要候选绑定 FDT 及目标启动 ABI；ACPI/PSCI 未核实前保持单核范围，不声称 SMP 支持 |
| LK → UEFI handoff | 当前设备 stock `boot_a` 的 kernel payload 头部可识别为 LZ4 frame。历史 Phase 0 记录描述 306 B gzip shim、boot-v4 包装、EL1 执行及约 100 s 驻留。独立 LK 日志（`pl_lk.txt`、`pl_lk_x.txt`、`pl_lk_p163.txt`）记录 Linux kernel 入口 `0x80000000`、FDT `0x87c80000`/647261 B，并报告跳入 64-bit kernel；`DDG1ENT` 是后续 Linux kernel 进入 `primary_entry`，不是 P0 shim 标记。本地 `uefi_gzip_boot.img`（372736 B，SHA-256 `aea734d66903ea6d8f46aa231715f1245460880b823144483028803413a02417`）为 boot-v4，kernel size 365482 B，gzip 解压为 67112960 B ARM64 Image | 这些记录支持 LK 对 Linux 的 EL1/FDT handoff 和 gzip shim 执行；native SEC/PlatformLib 入口仍未绑定，Linux 的启动参数记录不能证明 UEFI 入口寄存器 ABI | P0 gzip 执行、Linux FDT 地址/大小与跳转日志均为历史证据；gzip 镜像结构已核验；stock LZ4 是当前只读观察。以上不证明 native UEFI boot-v4 封装或入口 ABI | native 候选需明确确认 LK 是否将 FDT 放入 `x0`、EL/cache/MMU 状态及镜像认证行为；复用现有日志做对照，不要求为此找回 P0 源码或重启设备 |
| DRAM / reserved memory | 项目 DTS 与两份历史 FDT 均报告 `/memory` `0x80000000+0x400000000`（16 GiB）；FDT 中 framebuffer reserved range 为 `0xfc990000+0x03660000`；历史 kernel log 报告 16 GiB physical map | 本仓库没有 UEFI MemoryMapLib 或目标内存描述符生成实现 | B+D，另有两份来源未绑定的历史 FDT 交叉一致；不证明 UEFI 可用内存范围或 descriptor | 候选绑定后逐区间比较 LK FDT、UEFI memory descriptors、payload 与 ramoops；Linux 可用量不可替代 UEFI map |
| Framebuffer / GOP | 项目 DTS 与两份历史 FDT 均报告 reserved framebuffer `0xfc990000+0x03660000`（54 MiB）；历史日志/笔记记录既有显示状态 | 本仓库无 GOP 或 scanout ownership 实现 | B+D，另有两份来源未绑定的历史 FDT 交叉一致；范围值可作参考，当前 layer/stride 与 GOP 合约未验证 | 候选绑定后对照 LK layer offset/stride 与可写范围；在所有权明确前不访问显示硬件 |
| RGU watchdog | 项目 DTS watchdog 节点为 `0x1c010000`；PlatformLib 先检查 FDT 地址再停继承 watchdog；BDS reset 受显式 policy 限制 | 具有真实 MMIO 副作用 | B+C；地址有 DTS 来源，停止时序/寄存器语义需继续依赖厂商资料与既有真机证据 | 维持现有 qualification 门槛；本轮不触碰寄存器、不触发 reset |
| UFS / USB / PMIC / GPIO | 项目 DTS 有大量节点，但并非当前 RAM payload 最小启动路径的必要条件 | 当前阶段复用 LK 初始化 | B/C；设备树节点存在不等于 UEFI 驱动已实现 | 先不实现。只在新方案目标明确要求脱离 LK 负责相应外设时，按一个设备一份契约推进 |

## 结论与实施约束

1. `stock.fdt` 与 `cur.dtb` 对 DRAM、CPU MPIDR、GIC、timer 和 framebuffer 字段解析一致；完整 DTS 差异集中在 boot profiling、initrd end 和 bootargs panic reason。
2. 两份文件缺少可追溯的捕获方式与固件候选绑定。它们能支撑历史 MT6991 参考值，不能据此声称当前 LK→UEFI handoff、UEFI memory map、SMP、timer PCD 或 GOP 已验证。
3. 当前仓库没有 MT6991 UEFI source / platform implementation；上述数值只能作为未来实现的输入候选，需逐项标注来源并加入候选绑定门槛。
4. 不把“节点存在”写成“驱动完成”；UFS/USB/PMIC 暂不扩展。没有额外证据时保持 `unverified`，不要求用户重启设备。
5. 本次只整理证据文档；不改固件代码、不刷机、不重启。
