#!/usr/bin/env python3
"""Validate and summarize raw FDT blobs using libfdt command-line tools."""
import argparse
import hashlib
import pathlib
import re
import shutil
import struct
import subprocess
import sys

MAGIC = 0xD00DFEED
HEADER_SIZE = 40
RESERVE_ENTRY_SIZE = 16


def validate_header(raw):
    if len(raw) < HEADER_SIZE:
        return ["shorter than FDT header"]

    words = struct.unpack(">10I", raw[:HEADER_SIZE])
    magic, total, struct_off, strings_off, reserve_off, version, last, _, strings_size, struct_size = words
    errors = []
    if magic != MAGIC:
        errors.append(f"bad magic 0x{magic:08x}")
    if total < HEADER_SIZE or total > len(raw):
        errors.append(f"invalid totalsize {total} for file size {len(raw)}")
    if version < 16 or last > version:
        errors.append(f"unsupported version pair {version}/{last}")
    if total < HEADER_SIZE or total > len(raw):
        return errors

    for label, offset in (("structure", struct_off), ("strings", strings_off), ("reserve map", reserve_off)):
        if offset < HEADER_SIZE or offset >= total:
            errors.append(f"{label} offset out of bounds: {offset}")
    if struct_off <= total and struct_size > total - struct_off:
        errors.append("structure block extends past totalsize")
    if strings_off <= total and strings_size > total - strings_off:
        errors.append("strings block extends past totalsize")
    if HEADER_SIZE <= reserve_off < total:
        reserve_end = reserve_off
        while reserve_end + RESERVE_ENTRY_SIZE <= total:
            address, size = struct.unpack(">QQ", raw[reserve_end:reserve_end + RESERVE_ENTRY_SIZE])
            reserve_end += RESERVE_ENTRY_SIZE
            if address == 0 and size == 0:
                break
        else:
            errors.append("reserve map has no complete terminator within totalsize")
        if reserve_end > total:
            errors.append("reserve map extends past totalsize")
    return errors


def run(args):
    return subprocess.run(args, check=True, text=True, capture_output=True).stdout.strip()


def cells_to_int(text):
    cells = [int(v, 16) for v in text.split()]
    value = 0
    for cell in cells:
        value = (value << 32) | cell
    return value


def prop(blob, node, name, kind="x"):
    try:
        return run(["fdtget", "-t", kind, str(blob), node, name])
    except subprocess.CalledProcessError:
        return None


def decode_reg(text, address_cells, size_cells):
    values = [int(value, 16) for value in text.split()]
    width = address_cells + size_cells
    if width <= 0 or len(values) % width:
        raise ValueError("reg has incomplete address/size tuple")
    ranges = []
    for index in range(0, len(values), width):
        base = cells_to_int(" ".join(f"{v:x}" for v in values[index:index + address_cells]))
        size = cells_to_int(" ".join(f"{v:x}" for v in values[index + address_cells:index + width]))
        ranges.append((base, size))
    return ranges


def read_blob(path):
    try:
        return path.read_bytes()
    except OSError as exc:
        print(f"FAIL {path}: {exc}")
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fdt", nargs="+", type=pathlib.Path)
    args = parser.parse_args()
    missing = [tool for tool in ("fdtdump", "fdtget", "dtc") if not shutil.which(tool)]
    if missing:
        parser.error("required tools missing: " + ", ".join(missing))

    failed = False
    for blob in args.fdt:
        raw = read_blob(blob)
        if raw is None:
            failed = True
            continue
        errors = validate_header(raw)
        if errors:
            failed = True
            print(f"FAIL {blob}: " + "; ".join(errors))
            continue
        words = struct.unpack(">10I", raw[:HEADER_SIZE])
        _, total, _, _, _, version, last, _, _, _ = words
        try:
            run(["fdtdump", str(blob)])
            run(["dtc", "-q", "-I", "dtb", "-O", "dts", str(blob)])
        except subprocess.CalledProcessError as exc:
            message = (exc.stderr or str(exc)).strip().splitlines()[-1]
            failed = True
            print(f"FAIL {blob}: libfdt/dtc rejected blob: {message}")
            continue
        model = prop(blob, "/", "model", "s") or "<unset>"
        compatible = prop(blob, "/", "compatible", "s") or "<unset>"
        root_ac = int(prop(blob, "/", "#address-cells", "u") or "2")
        root_sc = int(prop(blob, "/", "#size-cells", "u") or "2")
        mem_ranges = []
        mem_children = run(["fdtget", "-l", str(blob), "/"]).splitlines()
        for child in mem_children:
            node = "/" + child
            device_type = prop(blob, node, "device_type", "s")
            if child == "memory" or child.startswith("memory@") or device_type == "memory":
                reg = prop(blob, node, "reg")
                if reg:
                    try:
                        mem_ranges.extend(decode_reg(reg, root_ac, root_sc))
                    except ValueError as exc:
                        errors.append(f"{node}/reg: {exc}")
        cpus = []
        try:
            children = run(["fdtget", "-l", str(blob), "/cpus"]).splitlines()
        except subprocess.CalledProcessError:
            children = []
        for child in children:
            reg = prop(blob, "/cpus/" + child, "reg")
            if reg:
                cpus.append((child, "0x" + format(cells_to_int(reg), "x")))
        gic_regs = []
        for node in mem_children:
            path = "/" + node
            compatible_node = prop(blob, path, "compatible", "s") or ""
            if "arm,gic-v3" in compatible_node:
                reg = prop(blob, path, "reg")
                parent = path.rpartition("/")[0] or "/"
                ac = int(prop(blob, parent, "#address-cells", "u") or "2")
                sc = int(prop(blob, parent, "#size-cells", "u") or "2")
                if reg:
                    gic_regs.extend(decode_reg(reg, ac, sc))
        timer_nodes = []
        for node in mem_children:
            path = "/" + node
            compatible_node = prop(blob, path, "compatible", "s") or ""
            if "arm,armv8-timer" in compatible_node:
                timer_nodes.append(path)
        timer_values = [(prop(blob, node, "clock-frequency", "u"), prop(blob, node, "interrupts")) for node in timer_nodes]
        fb = []
        try:
            reserved_children = run(["fdtget", "-l", str(blob), "/reserved-memory"]).splitlines()
        except subprocess.CalledProcessError:
            reserved_children = []
        for node in reserved_children:
            path = "/reserved-memory/" + node
            compatible_node = prop(blob, path, "compatible", "s") or ""
            if "framebuffer" in node.lower() or "framebuffer" in compatible_node.lower():
                reg = prop(blob, path, "reg")
                if reg:
                    fb.extend(decode_reg(reg, 2, 2))
        print(f"FDT {blob}")
        print(f"  bytes={len(raw)} totalsize={total} version={version}/{last} sha256={hashlib.sha256(raw).hexdigest()}")
        print(f"  model={model} compatible={compatible}")
        print("  memory=" + (", ".join(f"0x{base:x}+0x{size:x}" for base, size in mem_ranges) or "unavailable"))
        print("  cpus=" + (", ".join(f"{name}:{mpidr}" for name, mpidr in cpus) or "unavailable"))
        print("  gicv3_reg=" + (", ".join(f"0x{base:x}+0x{size:x}" for base, size in gic_regs) or "unavailable"))
        for index, (frequency, interrupts) in enumerate(timer_values):
            print(f"  timer[{index}] frequency={frequency or 'unavailable'} interrupts=<{interrupts or 'unavailable'}>")
        if not timer_values:
            print("  timer=unavailable")
        print("  framebuffer=" + (", ".join(f"0x{base:x}+0x{size:x}" for base, size in fb) or "unavailable"))
        if total != len(raw):
            print(f"  NOTE trailing bytes={len(raw)-total}; not included in FDT totalsize")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
