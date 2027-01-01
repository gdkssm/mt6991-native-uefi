# MT6991 原生 UEFI

面向 Xiaomi REDMI K80 Ultra（`dali`，MediaTek MT6991）原生 UEFI 架构的独立研究项目。

本仓库从架构文档和证据出发，不导入旧版 UEFI-Dali 或 UniXNU 源码树。目标是定义并验证一条清晰的原生固件到 Linux 启动路径，明确平台契约，并让硬件假设有证据支撑。

## 文档

- [架构计划](docs/architecture-plan.md)
- [架构审计](docs/architecture-audit.md)
- [硬件契约与证据](docs/hardware-contract.md)
- [Dali 候选证据](docs/device-candidate-dali.md)
- [离线证据清单](docs/evidence-inventory.md)
- [FDT 审计结果](docs/fdt-audit-results.md)
- [Dali 设备候选证据](docs/device-candidate-dali.md)
- [历史 FDT 对比审计](docs/fdt-audit-results.md)
- [原生平台骨架](docs/native-platform-skeleton.md)
- [离线证据清单](docs/evidence-inventory.md)

## 当前限制

- 历史设备日志不能替代从精确固件候选捕获的原始 FDT。
- 不得仅凭固件构建成功，就假定 SMP、ACPI、中断路由、timer、内存映射或 Linux handoff 正确。
- 未经明确授权，不得重启或刷写设备。任何获准的刷写都必须先备份，并在写入后回读校验。
- `localhosts-A/UEFI-Dali` 仅可作为可选参考。本项目不得依赖其源码、产物、构建步骤或可用性；活动代码、验证、提交和 CI 均属于本仓库。UniXNU 不是本项目依赖。
