# MT6991 / Dali 硬件契约证据表（2026-12-29）

范围：阶段 B 的只读证据整理。没有设备写入、重启或固件修改。值的“有来源”不等于已由当前 UEFI 构建或在当前固件版本上实测。

## 证据等级

- **A：独立设备/厂商数据**——运行中设备导出的 FDT 或官方 BSP/手册；本轮可用材料未发现 A 级完整原始捕获。
- **B：项目侧 MT6991 DTS**——`/var/minis/shared/tmp_backup_2026-12-13/mt6991.dtsi` 与 `dali.dts`，可作为目标平台设备树参考，但快照来源和与当前固件的对应关系仍需确认。
- **C：固件实现/构建配置**——隔离 UEFI-Dali 基线 `7fd1759281f285050c860ac996f385a8150a3cf1`（branch `mt6991-efi-app-smoke`，干净；另一原始仓库仅有 OpenSSL 子模块 dirty）。证明实现当前假定，不证明硬件事实。
- **D：历史项目笔记/既有验收记录**——可证明曾经的观察，不替代当前二进制的独立复核。

## 契约表

| 项目 | 证据与值 | 当前实现/行为 | 等级与结论 | 下一步 |
|---|---|---|---|---|
| GIC distributor / redistributor | 项目 DTS GICv3 节点 `0x0c400000/0x40000`、`0x0c440000/0x200000`；2026-12-13 归档的设备 kernel log 显示 GICv3 redistributor region 0 从 `0x0c440000` 开始，CPU0-7 依次位于 `0x0c440000` 至 `0x0c520000`（stride `0x20000`） | UEFI PCD 与 MMU map 覆盖到 `0x0c640000`，覆盖 8 个 redistributor frame | B+C+D；设备日志加强了 redistributor base/stride 依据；尚非同版当前 LK FDT，GICD base/size 仍主要依赖项目 DTS | 复核当前 FDT 的 GICD `reg`、redistributor region/frame 数；现有长度足以涵盖日志中的 8 frames |
| 架构 timer | 项目 DTS `clock-frequency=<13000000>`、PPI 13/14/11/10；UEFI PCD 为 27/29/30/26；历史设备日志直接打印 `arch_timer: cp15 timer(s) running at 13.00MHz` | UEFI 使用 architected timer；历史笔记记录 UEFI timer/WaitForEvent 实机通过 | B+C+D；13 MHz 获得设备 kernel log 支持；IRQ 编号与 Linux DTS PPI specifier 对应，但没有本轮当前 UEFI 版本日志 | 读取 EDK2 timer PCD 消费处确认编号语义；不改参数 |
| CPU topology | 项目 DTS 列出 8 个 CPU，MPIDR reg `0,0x100…0x700`，分三 cluster；历史设备 kernel log 的 GIC PPI partition 将 CPU 拆成 4+3+1 | UEFI PCD `CoreCount=1, ClusterCount=1`，当前平台只启 boot CPU | B+C+D；硬件有 8 核拓扑证据；UEFI firmware 不等于多核支持，且 ACPI/PSCI handoff 尚未核实 | 对照当前 UEFI ACPI/MADT 与 DaliShim/LK handoff；未确认前不改 core/cluster PCD |
| LK → UEFI handoff | 项目笔记记录 boot-v4 + legacy LZ4 + DaliShim，FDT 保留在 x0；历史日志记有实机 SEC/MMU/DXE/BDS 和启动基线 | SEC/PlatformLib 从传入 FDT 建内存映射，板级显示从已初始化 LK scanout 接管 | C+D；接口有实现和历史实机证据，但本轮没有抓取当前一次运行时的原始 x0/FDT | 把真实当前 FDT 和启动日志按同一 firmware commit 归档；不通过重启设备采集 |
| DRAM / reserved memory | DTS `/memory` 覆盖地址 0x80000000 起的 16 GiB；归档设备 kernel log 报告 16 GiB physical map，Linux 可用 `15458320K/16777216K`；详细 reserved-memory 中 framebuffer 为 `0xfc990000..0xfffeffff` | UEFI MemoryMapLib 依据传入 FDT 构造内存地图并进行保留区检查 | B+C+D；设备侧 RAM 总量/reserved framebuffer 有运行证据，但 Linux 可用量不能替代 UEFI 可用描述符 | 用同一版本 LK FDT 对比 UEFI memory descriptors、reserved-memory 和 payload/ramoops 交叠；逐区间评审 |
| Framebuffer / GOP | 项目 DTS、归档设备 kernel log 与当前 DisplayDxe 合约一致：scanout/reserved 为 `0xfc990000`、size `0x03660000`（54 MiB）；历史笔记记录 GOP 文本/彩条物理验证 | DisplayDxe 逐项验证 reserved-memory reg/low/high 与 FDT scanout，拒绝越界地址；只在 LK scanout 地址上发布 GOP，不重做 PHY。以 1080×2400、4 B/pixel 约 9.89 MiB，reserved 约 5.46 个 framebuffer，足以容纳多 scanout | B+C+D；基址、大小及容量可交叉验证；仍无本轮固件运行时 FDT/实际 layer 快照 | 继续对照 LK layer offset/stride 与显示提交范围；维持原 ownership，不因 framebuffer 大小改代码 |
| RGU watchdog | 项目 DTS watchdog 节点为 `0x1c010000`；PlatformLib 先检查 FDT 地址再停继承 watchdog；BDS reset 受显式 policy 限制 | 具有真实 MMIO 副作用 | B+C；地址有 DTS 来源，停止时序/寄存器语义需继续依赖厂商资料与既有真机证据 | 维持现有 qualification 门槛；本轮不触碰寄存器、不触发 reset |
| UFS / USB / PMIC / GPIO | 项目 DTS 有大量节点，但并非当前 RAM payload 最小启动路径的必要条件 | 当前阶段复用 LK 初始化 | B/C；设备树节点存在不等于 UEFI 驱动已实现 | 先不实现。只在新方案目标明确要求脱离 LK 负责相应外设时，按一个设备一份契约推进 |

## 结论 / 实施约束

1. 本轮发现 GIC 地址和 timer 频率/IRQ 有项目 DTS 交叉证据；未发现依据支持立即改 PCD。
2. 最重要待补证据是与当前 UEFI commit 对应的**原始运行中 FDT**及其内存/CPU/显示节点。现有共享 DTS 是参考树快照，不可标成当前设备捕获。
3. 不把“节点存在”写成“驱动完成”；UFS/USB/PMIC 暂不扩展。
4. 下一步是离线解析当前设备已保存的 FDT/启动材料（若版本可追溯），并审阅 UEFI ACPI CPU 描述与内存范围；缺少原始捕获时保持 `unverified`，不要求用户为此重启设备。
5. 不改 UEFI 代码、不改 workflow、不刷机、不重启。本记录仅整理可追溯事实与风险。
