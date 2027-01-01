# Native MT6991 Platform Skeleton

## Purpose and non-goals

This document defines the first source-level boundary for a native MT6991 EDK2 platform in this repository. It is an interface proposal, not an implementation or a claim that a bootable MT6991 firmware can currently be built. The QEMU ArmVirt CI job remains toolchain validation only.

The initial milestone is an auditable boot path that accepts the existing LK handoff, preserves the incoming FDT, reaches an EFI application, and records a return/status marker without writing device storage. It does not initialize DRAM, display PHY/panel, UFS, USB, PMIC, or multi-core startup. Those remain LK-owned or out of scope until separately specified.

## Package ownership

Use an EDK2-native split with no dependency on another project checkout:

- `Silicon/MediaTek/MT6991Pkg/`: SoC-wide definitions and libraries only after each register/interrupt assumption has a source and confidence label. No board panel or boot policy here.
- `Platforms/Xiaomi/DaliK80Pkg/`: board identity, platform DSC/FDF, boot policy, and board-specific ACPI only when their ABI and resource inputs are established. The directory name identifies the target board; it does not imply reuse of another repository's code.
- `Platforms/Xiaomi/DaliK80Pkg/Applications/BootProbe/`: a minimal standard UEFI application used to validate entry, protocols, and return behavior. It must not jump to an OS kernel or access unowned MMIO.
- `tools/`: host validators for FDT structure, build manifest, and artifact metadata. Host tools must operate on explicit input files and never alter mounted evidence.

The repository now has a package DEC/DSC and builds BootProbe against the pinned upstream EDK2 revision in CI. CI verifies the ARM64 EFI image, runs it under the separate ArmVirt/QEMU reference firmware, and uploads the application with a deterministic JSON build manifest. This validates the package and application workflow only; it does not build or boot an MT6991 firmware.

Initial implementation should avoid a custom PE loader and avoid adding hardware drivers merely to make the tree look complete.

## Handoff contract

1. The platform entry consumes the documented LK boot-v4 handoff. On AArch64, x0 is treated as an untrusted pointer to an FDT blob only if the selected boot ABI confirms this register contract.
2. Before dereferencing, validate pointer alignment, FDT magic, totalsize bounds, version compatibility, and that the complete blob lies in an allowed address range. Reject invalid input with a bounded diagnostic path; do not guess a replacement FDT.
3. Preserve the original FDT bytes. Any later FDT edits must use a separate buffer, report capacity/errors, and be covered by host tests. The original source must remain available for comparison.
4. Do not infer usable UEFI RAM from `/memory` alone. The platform memory map must exclude firmware allocations and all proven reserved ranges; until those inputs are candidate-bound, target memory-map construction is not implemented.
5. The first milestone is single-CPU only. No PSCI, SMP release, ACPI MADT, GIC programming, or timer PCD is enabled from historical FDT values alone.
6. Do not publish GOP or touch scanout until ownership, dimensions, stride, pixel format, and writable bounds are proven for the active boot.

## Minimal application acceptance

The boot probe is a normal EFI application using standard UEFI protocols. It should:

- print a deterministic start marker through an already available console protocol;
- locate the FDT through EDK2's standard `FDT_TABLE_GUID` configuration-table entry when present, validate it read-only with `FdtCheckHeader()`, and report header size/version without modifying it;
- enumerate memory descriptors using `GetMemoryMap()` and report descriptor type/count and map key, without claiming they match Linux's usable map;
- exercise a bounded event/timer wait only when the standard timer services are available, then print a completion marker;
- return a defined EFI status to the boot manager. The boot manager must log the returned status and continue only according to an explicit policy; no implicit reset or watchdog action.

Acceptance evidence for the package smoke test is host-test output plus the uploaded build manifest and artifact hash. The manifest records the source revision, pinned EDK2 revision, DSC path, target, GCC version, build flags, and EFI size/SHA-256. Device execution is a separate gate and requires explicit authorization. No flash or reboot is part of this milestone.

## Build and test gate

A target build must pin the EDK2 revision and record compiler/tool versions, DSC/FDF paths, build flags, source revision, and output SHA-256. CI must build only repository-owned platform source plus pinned public EDK2 inputs; it must not fetch or depend on UEFI-Dali, UniXNU, payloads, or user-mounted files.

Host tests currently cover malformed FDT headers, truncated blobs, invalid block offsets, and deterministic manifest content. The build must fail closed on missing platform inputs. Additional FDT structure and reserved-range tests remain required before implementing target memory-map construction. The ArmVirt reference artifact is not a substitute for target firmware checks.

## Device-candidate admission gate

Before adding an MT6991 SEC/PEI entry, target memory map, or flashable image, place this candidate record in the native repository evidence set:

- Candidate name, exact source revision/dirty state, output filename, byte size, and SHA-256.
- Image/container format and how LK selects, authenticates, decompresses, and enters the payload.
- Candidate-specific LK log or source-backed contract for AArch64 entry state, argument registers, exception level, cache/MMU state, and stack ownership.
- Raw FDT provenance proving it is the blob supplied at that candidate's entry; retain bytes, totalsize, hash, and capture method.
- DRAM and reserved intervals at handoff, with firmware/image allocations accounted for.
- Recovery path and authorization boundary for any later device test; no write/reboot is implied by satisfying this documentation gate.

The current evidence set contains generic ArmVirt/QEMU validation and historical candidate-unbound FDTs, but no complete record above. Do not select an unrelated historical image to fill that gap. Until a native candidate and its handoff inputs are identified, this package remains a generic UEFI application test harness, not a flashable MT6991 firmware.
