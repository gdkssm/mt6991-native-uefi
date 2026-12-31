# MT6991 Native UEFI

Independent research project for a native UEFI architecture on the Xiaomi REDMI K80 Ultra (`dali`, MediaTek MT6991).

This repository starts from architecture documents and evidence. It does not import the legacy UEFI-Dali or UniXNU source tree. The goal is to define and validate a clean native firmware-to-Linux boot path, with explicit platform contracts and evidence-backed hardware assumptions.

## Documents

- [Architecture plan](docs/architecture-plan.md)
- [Architecture audit](docs/architecture-audit.md)
- [Hardware contract and evidence](docs/hardware-contract.md)

## Current constraints

- Historical device logs are not a substitute for a raw FDT captured from the exact firmware candidate.
- Do not assume SMP, ACPI, interrupt routing, timer, memory-map, or Linux handoff correctness from a successful firmware build.
- Do not reboot or flash a device without explicit authorization. Any authorized flash requires backups and readback verification.
- `localhosts-A/UEFI-Dali` may be consulted as an optional reference only. This project must not require its source, artifacts, build steps, or availability; active code, validation, commits, and CI belong to this repository. UniXNU is not a project dependency.
