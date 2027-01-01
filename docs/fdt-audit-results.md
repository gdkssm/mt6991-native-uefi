# 历史 FDT 对比与主机审计

## 范围

这是面向原生 MT6991 UEFI 证据工作的纯主机分析。它不建立候选固件绑定、运行时 handoff 或设备启动成功的结论。文件仍以只读方式保存在 `/var/minis/mounts/Minis/TMP`，未作为候选产物复制进本仓库。

## 输入与身份

| 文件 | 字节数 / FDT totalsize | SHA-256 | 溯源状态 |
|---|---:|---|---|
| `stock.fdt` | 647,261 / 647,261 | `cc85f5eec9d8c0bed52a6f1b7f2b807e8e589ec449163f77a9db6dfefd234658` | 历史文件；未绑定到精确固件候选 |
| `cur.dtb` | 647,265 / 647,265 | `93b39dd7dae488ac3485b92d4f506dff963a88e731375a83f84786d4ecafe595` | 历史文件；捕获方法及候选均未知 |

两者均可由 `fdtdump` 和 `dtc` 解析为 FDT v17/16。两个文件并非逐字节相同。

## 解析得到的共同平台属性

- 根节点 model 为 `MT6991`，compatible 为 `mediatek,MT6991`。
- `/memory`：基址 `0x80000000`，大小 `0x400000000`（16 GiB）。
- 8 个 CPU MPIDR：`0x0`、`0x100`、`0x200`、`0x300`、`0x400`、`0x500`、`0x600`、`0x700`。
- GICv3 distributor `0x0c400000/0x40000`；redistributor `0x0c440000/0x200000`。
- 架构 timer 频率为 13,000,000 Hz；中断元组编码 PPI 13、14、11、10。
- 保留 framebuffer 范围 `0xfc990000/0x03660000`。

这些是两个历史 blob 的属性，不是当前 UEFI 候选的已批准数值。特别是，FDT 声明的内存范围本身不能确定固件完成自身分配后哪些区域可供 UEFI 使用，也不能确定传给 Linux 的内存描述符。

## 差异审阅

使用 `dtc` 将两个 blob 反编译并比较 DTS，差异包括 boot profiling 计数器、`linux,initrd-end`（相差 8 字节）及 `/chosen/bootargs` 中的 `aee_aed.pureason` 值（`Watchdog` 与 `kernel_panic`）。上列平台字段相同。这些差异不能确定捕获时间、构建身份或 bootargs 不同的原因。

旧 LK 日志 `pl_lk.txt`、`pl_lk_x.txt` 和 `pl_lk_p163.txt` 记录 FDT 地址 `0x87c80000`、大小 647,261 字节。该大小与 `stock.fdt` 相符，但后来的历史聊天记录指出 p163/p165 并未运行预期的 B-slot 镜像。因此，表面上的大小匹配不能证明 B-slot 启动有效，也不能证明发生过 UEFI handoff。

## 可复用审计工具

`tools/audit_fdt.py` 检查基本 FDT header 字段和 block 边界，调用 `fdtdump` 与 `dtc` 解析各 blob，并输出包含文件大小、FDT totalsize、SHA-256、根身份、内存、CPU MPIDR、GICv3 范围、timer 属性及 framebuffer 保留区的简要摘要。

```sh
python3 tools/audit_fdt.py /path/to/candidate.dtb
```

依赖：Python 3，以及 device-tree-compiler 软件包中的 `fdtdump`、`fdtget` 和 `dtc`。这只是主机解析辅助工具，无法证明来源溯源或设备行为。

## 验证

- `python3 -m py_compile tools/audit_fdt.py` 通过。
- 已重新对两份历史 Dali blob 和 `/var/minis/mounts/Minis/crosvm-uefi/vm.dtb` 运行工具。无关的 crosvm DTB 仅用作解析器形状/控制检查（SHA-256 `4e50d68cfea04a3dec63c0b65385b0c96cdb507e8307b4cb6236557ebc282f65`），不是 Dali 证据。
- 三个 blob 均可解析，但候选绑定缺失。没有从本次对比提升任何平台数值。
- 无效文本输入和缺失文件输入均返回状态码 1。
- `git diff --check` 通过。
- 未执行固件构建、重启、刷写或设备侧捕获。

## 下一项证据工作

取得经授权、在精确标识的固件产物对应 LK-to-UEFI 入口处捕获的原始 FDT。将源码 commit/dirty 状态、固件大小与 SHA-256、捕获方法/时间、原始 FDT 大小/totalsize/SHA-256 和解析器版本一并记录。之后才可将 UEFI 对 FDT 的修改、内存图和 Linux handoff 与此历史基线比较。
