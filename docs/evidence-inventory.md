# 离线证据清单：候选绑定 FDT 门槛

## 范围与结论

这是面向原生 MT6991 UEFI 项目的主机侧清单。本清单不会修改固件、重启或写入设备，也不会把旧版 UniXNU 产物视为项目基线。最初仅证据的检查审阅了 `adaf041`；之后仓库本地 EDK2 package、BootProbe、主机验证和 CI 溯源工作均由 git history 跟踪。当前工作树已不再仅包含文档。

硬件契约文档和历史 FDT 审计记录了两个可解析的 blob：`stock.fdt` 和 `cur.dtb`，但两者都未绑定到一个精确的 MT6991 UEFI/LK 启动候选。它们只能用于历史对照。本仓库未记录目标固件产物、特定候选的 LK 入口日志，或与预期原生 UEFI 启动关联的原始 FDT 捕获。因此，任何地址、拓扑、内存映射、定时器、GIC 或 Linux 交接数值都不会被提升为目标契约。

## 证据分类

| 材料 | 本轮状态 | 可以证明什么 | 不能证明什么 |
|---|---|---|---|
| `docs/hardware-contract.md` 及其引用的项目 DTS / 归档日志 | 仓库中已有文档；源产物未包含在本仓库 | 先前报告的数值及明确的不确定性 | 这些数值与某个特定当前固件候选相符 |
| 项目/共享 DTS 快照 | 仅有源文本；未发现候选绑定 | 预期的平台描述及交叉核对目标 | LK 到 UEFI 运行时 FDT 的实际内容 |
| 归档的启动和内核日志 | 历史记录；此处未证实其与某个候选 commit 及原始 FDT 配对 | 在其溯源经独立确认时，可证明过去的观察结果 | 当前候选的运行时行为 |
| 历史 `stock.fdt` 和 `cur.dtb` | 已在 `docs/fdt-audit-results.md` 中解析并计算哈希；捕获溯源及目标候选绑定未知 | 仅限这些确切 blob 的属性 | 预期原生 UEFI 候选的运行时输入 |

初次检查覆盖了当时可用的共享和挂载证据路径。后续检查在 `/var/minis/mounts/Minis/TMP` 找到了历史 blob；这并不能证明其他位置不存在与候选绑定的捕获。

## 候选绑定门槛

在使用运行时 FDT 更新硬件契约前，必须一并记录以下所有信息：

1. UEFI 源码的精确 commit，以及工作树是否有未提交改动。
2. 精确固件产物文件名、字节数和 SHA-256。
3. 捕获方法与捕获时间，包括这些字节是否为 LK-to-UEFI 入口实际传入的 FDT（而非源 DTS 或之后重建的树）。
4. FDT 字节长度、header totalsize 和 SHA-256；原始字节必须保持不变并留存。
5. 解析器/工具版本及验证输出，包括 FDT header 和结构检查。
6. 为检查而执行的任何转换及其输出哈希；不得用转换后的输出替代原始捕获。

本次仅主机侧检查不要求也不执行设备捕获。未经用户明确授权，不得为了满足此门槛而重启或刷写设备。

## 可在主机上验证的后续工作

- 仅当能够一并记录精确源码版本、镜像身份、LK handoff 日志和匹配的原始 FDT 溯源时，才选择原生 UEFI 目标候选。如果这些输入不可用，则将实现保持在通用 ArmVirt/QEMU 边界，并仅请求进入下一门槛所缺少的具体产物。
- 在主机上解析并验证捕获的 FDT，然后将 `/memory`、`/reserved-memory`、GIC、timer、CPU 拓扑及 display/scanout 节点与现有契约进行比较。
- 在上述产物到候选的绑定完成前，每项结果均标记为 `unverified`；不得根据构建成功或无关的历史日志推断 Linux handoff 正确。

## 已执行的验证

- 历史 FDT 哈希及已解析属性记录于 `docs/fdt-audit-results.md`。
- 原生 package 和 BootProbe 的构建/运行时检查由 CI 跟踪；这些检查仅覆盖 ArmVirt/QEMU。
- 这组证据中没有与特定候选 LK handoff 日志及原始 FDT 捕获配对的精确目标固件产物。
- 本清单不包含设备侧验证、重启或固件写入。

## 初次清单之后发现的历史 FDT 文件

后续搜索在 `/var/minis/mounts/Minis/TMP` 找到了两个类似原始 FDT 的文件：`stock.fdt`（647,261 字节，SHA-256 `cc85f5eec9d8c0bed52a6f1b7f2b807e8e589ec449163f77a9db6dfefd234658`）和 `cur.dtb`（647,265 字节，SHA-256 `93b39dd7dae488ac3485b92d4f506dff963a88e731375a83f84786d4ecafe595`）。因此，按扩展名限定的初次清单并不完整，因为当时未匹配挂载的 TMP 路径中的 `.fdt`/`.dtb` 文件。本节修正该结果。文件系统 mtime 为 2026-12-12，但 mtime 不是捕获溯源证据。

两个 blob 均可解析为 FDT v17。`stock.fdt` 的 totalsize 为 647,261，`cur.dtb` 的 totalsize 为 647,265。二者并非逐字节相同。`tools/audit_fdt.py` 成功解析了两者。它们的共同摘要如下：

- root model/compatible：`MT6991Z/TCZB` / `mediatek,MT6991`；
- `/memory/reg`：基址 `0x80000000`，大小 `0x400000000`（16 GiB）；
- 八个 CPU 节点，MPIDR 为 `0x0, 0x100, 0x200, 0x300, 0x400, 0x500, 0x600, 0x700`；节点标签使用嵌套 cluster/core affinity 编码，`cpu-map` 将其划分为 4+3+1 个 cluster；
- GICv3 `reg`：distributor `0x0c400000/0x40000`，redistributor `0x0c440000/0x200000`；
- architected timer 中断元组为 PPI 13、14、11、10，且 `clock-frequency = 0x0c65d40`（13 MHz）；
- reserved framebuffer 条目 `0xfc990000/0x03660000`。

独立解析 `cur.dtb` 也确认了上述相同数值。两个 blob 完整反编译树的 diff 仅涉及 boot profiling 计数器、`linux,initrd-end`（相差 8 字节）以及 `/chosen/bootargs`（`aee_aed.pureason`：`Watchdog` 与 `kernel_panic`）。这些观察描述的是文件本身，不代表已证明的捕获时间或 UEFI handoff。

历史 LK 日志 `/var/minis/mounts/Minis/TMP/pl_lk_p163.txt` 表示它将地址 `0x87c80000`、大小 647,261 字节的 FDT 交给 Linux。该大小与 `stock.fdt` 完全一致，归档聊天记录也提到了相同地址和大小。这是有用的证据，表明 `stock.fdt` 可能是该历史 p163 启动中 FDT 的保存副本。**但这并未将该 blob 绑定到 UEFI 固件候选**：p163 是一次 Linux kernel 启动实验，且归档记录后来指出 p163/p165 实际上并未按预期执行 B-slot 镜像。文件的捕获方法及副本身份未有记录。本轮未发现 `cur.dtb` 的溯源信息。

因此，这些 blob 仅记录为历史且未绑定候选的证据。其已解析属性可用于指导对照清单，但不符合 UEFI 候选运行时证据的资格。解码出的 CPU MPIDR 和 cluster map 仅是这些 blob 的事实；在完成候选绑定前，不得将其提升为当前固件契约。没有依据这些文件更改任何固件假设。

已执行的主机检查：`file`、`sha256sum`、`fdtdump`、`dtc` 和源码检查。未与设备交互。
