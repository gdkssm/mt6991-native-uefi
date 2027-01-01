"""Bounded validation for the fixed-size FDT header."""

import struct

MAGIC = 0xD00DFEED
HEADER_SIZE = 40
RESERVE_ENTRY_SIZE = 16


def validate_header(raw):
    if len(raw) < HEADER_SIZE:
        return ["shorter than FDT header"]

    magic, total, struct_off, strings_off, reserve_off, version, last, _, strings_size, struct_size = struct.unpack(">10I", raw[:HEADER_SIZE])
    errors = []
    if magic != MAGIC:
        errors.append(f"bad magic 0x{magic:08x}")
    if total < HEADER_SIZE or total > len(raw):
        errors.append(f"invalid totalsize {total} for file size {len(raw)}")
        return errors
    if version < 16 or last > version:
        errors.append(f"unsupported version pair {version}/{last}")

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
    return errors
