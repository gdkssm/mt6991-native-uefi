# Offline Evidence Inventory: Candidate-Bound FDT Gate

## Scope and result

This is a host-side inventory for the native MT6991 UEFI project. It does not modify firmware, reboot or write a device, and it does not treat legacy UniXNU artifacts as the project baseline. The checkout reviewed for this work is `main` at `adaf041` (`docs: establish MT6991 native UEFI project`), clean before this document was added.

The existing hardware-contract document names project DTS snapshots and archived kernel logs, but explicitly says they are not a raw FDT captured from the exact firmware candidate. A bounded inventory of the shared and mounted Dali materials found no standalone `.dtb`, `.dtbo`, or `.fdt` file. Therefore no candidate-bound raw FDT is available in the inspected locations, and no new address, topology, memory-map, timer, GIC, or Linux handoff claim can be promoted from this pass.

## Evidence classification

| Material | Status in this pass | What it can establish | What it cannot establish |
|---|---|---|---|
| `docs/hardware-contract.md` and its cited project DTS / archived logs | Existing repository documentation; source artifacts are not included in this repository | Prior reported values and explicit uncertainty | That values match a particular current firmware candidate |
| Project/shared DTS snapshots | Source text only; no candidate binding found | Intended platform description and cross-check targets | Actual runtime LK-to-UEFI FDT contents |
| Archived boot and kernel logs | Historical records; no proven association here to a candidate commit and raw FDT pair | Past observations, when their provenance is independently established | Current candidate runtime behavior |
| Standalone raw FDT/DTB in inspected shared and mounted Dali paths | Not found by extension inventory | Nothing available to parse in this pass | Any runtime node/property or address assertion |

The inventory was scoped to `/var/minis/shared` and `/var/minis/mounts/Minis/dali-k80-uefi` for DTB-like files. This is a filesystem inventory, not proof that no capture exists elsewhere.

## Candidate-binding gate

Before using a runtime FDT to update the hardware contract, record all of the following together:

1. Exact UEFI source commit and dirty-state result.
2. Exact firmware artifact filename, byte size, and SHA-256.
3. Capture method and capture time, including whether the bytes are the FDT passed at the LK-to-UEFI entry (rather than a source DTS or later reconstructed tree).
4. FDT byte length, header totalsize, and SHA-256; retain the original bytes unchanged.
5. Parser/tool version and validation output, including FDT header and structural checks.
6. Any transformation performed for inspection, with its output hash; never substitute transformed output for the original capture.

No device capture is requested or performed as part of this host-only pass. Do not reboot or flash to satisfy this gate without explicit user authorization.

## Host-verifiable next work

- Add the raw candidate FDT and its provenance to the project evidence set when it is available through an authorized, non-device-write path.
- Parse and validate the captured FDT on the host, then compare `/memory`, `/reserved-memory`, GIC, timer, CPU topology, and display/scanout nodes against the existing contract.
- Keep each result labeled `unverified` until the artifact-to-candidate binding above is complete; do not infer Linux handoff correctness from a build or from an unrelated historical log.

## Verification performed

- Repository baseline and clean status checked before this file was created.
- Inspected the README and all three documents under `docs/`.
- Searched the scoped shared and mounted Dali trees for `.dtb`, `.dtbo`, and `.fdt` files; none were found.
- No firmware build or device-side validation was performed: this repository currently contains documentation only, and no candidate-bound raw FDT is present in the inspected paths.

## Historical FDT files found after initial inventory

A follow-up search found two raw FDT-like files in `/var/minis/mounts/Minis/TMP`: `stock.fdt` (647,261 bytes, SHA-256 `cc85f5eec9d8c0bed52a6f1b7f2b807e8e589ec449163f77a9db6dfefd234658`) and `cur.dtb` (647,265 bytes, SHA-256 `93b39dd7dae488ac3485b92d4f506dff963a88e731375a83f84786d4ecafe595`). The scoped extension-only inventory was therefore incomplete because it did not match `.fdt`/`.dtb` names in the mounted TMP path at that time; this section corrects that result. Filesystem mtimes are 2026-12-12, but mtimes are not capture provenance.

Both blobs parse as FDT v17. `stock.fdt` has totalsize 647,261 and `cur.dtb` totalsize 647,265. They are not byte-identical. `dtc -I dtb -O dts` converted `stock.fdt`; inspection of the emitted source showed:

- root model/compatible: `MT6991Z/TCZB` / `mediatek,MT6991`;
- `/memory/reg`: base `0x80000000`, size `0x400000000` (16 GiB);
- eight CPU nodes with MPIDRs `0x0, 0x100, 0x200, 0x300, 0x400, 0x500, 0x600, 0x700`; node labels use nested cluster/core affinity encoding, and `cpu-map` divides them into 4+3+1 clusters;
- GICv3 `reg`: distributor `0x0c400000/0x40000`, redistributor `0x0c440000/0x200000`;
- architected timer interrupt tuples PPI 13, 14, 11, 10, and `clock-frequency = 0x0c65d40` (13 MHz);
- reserved framebuffer entry `0xfc990000/0x03660000`.

A historical LK log at `/var/minis/mounts/Minis/TMP/pl_lk_p163.txt` says it handed Linux an FDT at `0x87c80000` with size 647,261 bytes. This size exactly matches `stock.fdt`, and the archived chat notes also mention that same address and size. This is useful evidence that `stock.fdt` may be a saved copy of the FDT from that historical p163 boot. It does **not** bind the blob to a UEFI firmware candidate: p163 was a Linux kernel boot experiment, and the archived notes later state p163/p165 did not actually execute the B-slot image as intended. The file's capture method and copy identity are not documented. `cur.dtb` has no provenance found in this pass.

Accordingly, these blobs are recorded as historical candidate-unbound evidence only. Their parsed properties may guide a comparison checklist, but they do not qualify as runtime evidence for a UEFI candidate. The topology line above is intentionally not asserted as a fact; verify each CPU `reg` and cluster structure directly before updating the contract. No hardware contract value or firmware assumption was changed based on these files.

Host checks performed: `file`, `sha256sum`, `fdtdump`, `dtc`, and source inspection. No device interaction occurred.
