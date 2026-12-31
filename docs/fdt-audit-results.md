# Historical FDT Comparison and Host Audit

## Scope

This is host-only analysis for the native MT6991 UEFI evidence track. It does not establish a candidate firmware binding, runtime handoff, or device boot success. The files remain read-only under `/var/minis/mounts/Minis/TMP` and are not copied into this repository as candidate artifacts.

## Inputs and identity

| File | Bytes / FDT totalsize | SHA-256 | Provenance status |
|---|---:|---|---|
| `stock.fdt` | 647,261 / 647,261 | `cc85f5eec9d8c0bed52a6f1b7f2b807e8e589ec449163f77a9db6dfefd234658` | Historical; not bound to an exact firmware candidate |
| `cur.dtb` | 647,265 / 647,265 | `93b39dd7dae488ac3485b92d4f506dff963a88e731375a83f84786d4ecafe595` | Historical; capture method and candidate unknown |

Both parse as FDT v17/16 with `fdtdump` and `dtc`. The files are not byte-identical.

## Parsed common platform properties

- Root model `MT6991`, compatible `mediatek,MT6991`.
- `/memory`: base `0x80000000`, size `0x400000000` (16 GiB).
- Eight CPU MPIDRs: `0x0`, `0x100`, `0x200`, `0x300`, `0x400`, `0x500`, `0x600`, `0x700`.
- GICv3 distributor `0x0c400000/0x40000`; redistributor `0x0c440000/0x200000`.
- Architected timer frequency 13,000,000 Hz; interrupt tuples encode PPIs 13, 14, 11, and 10.
- Reserved framebuffer range `0xfc990000/0x03660000`.

These are properties of these two historical blobs, not approved values for a current UEFI candidate. In particular, the FDT's advertised memory range does not by itself establish which regions are usable by UEFI after its own allocations or which memory descriptors are passed to Linux.

## Difference review

Decompiling both blobs with `dtc` and comparing the DTS showed differences in boot profiling counters, `linux,initrd-end` (8 bytes), and the `/chosen/bootargs` value `aee_aed.pureason` (`Watchdog` versus `kernel_panic`). The reviewed platform fields above were equal. These differences do not establish the capture time, build identity, or why the bootargs differ.

The old LK logs `pl_lk.txt`, `pl_lk_x.txt`, and `pl_lk_p163.txt` report an FDT address `0x87c80000` and size 647,261 bytes. The size matches `stock.fdt`, but the historical conversation record later says p163/p165 did not run the intended B-slot image. Thus the apparent size match is not proof of a valid B-slot run or UEFI handoff.

## Reusable audit tool

`tools/audit_fdt.py` checks basic FDT header fields and block bounds, asks `fdtdump` and `dtc` to parse each blob, and prints a concise summary with file size, FDT totalsize, SHA-256, root identity, memory, CPU MPIDRs, GICv3 ranges, timer properties, and framebuffer reservation.

```sh
python3 tools/audit_fdt.py /path/to/candidate.dtb
```

Requirements: Python 3, `fdtdump`, `fdtget`, and `dtc` from the device-tree-compiler package. This is a host parser aid only; it cannot establish source provenance or device behavior.

## Verification

- `python3 -m py_compile tools/audit_fdt.py` passed.
- The tool accepted both historical Dali blobs and the unrelated crosvm VM DTB (only a parser-shape check).
- Invalid text input and missing-file input returned status 1.
- `git diff --check` passed.
- No firmware build, reboot, flash, or device-side capture was performed.

## Next evidence step

Obtain an authorized raw FDT captured at the LK-to-UEFI entry for a precisely identified firmware artifact. Record source commit/dirty state, firmware size and SHA-256, capture method/time, raw FDT size/totalsize/SHA-256, and parser version together. Only then compare UEFI's FDT edits, memory map, and Linux handoff against this historical baseline.
