"""Read-only structural audit for Android boot images."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

BOOT_MAGIC = b"ANDROID!"
PAGE_SIZE = 4096
LZ4_MAGIC = b"\x02\x21\x4c\x18"
GZIP_MAGIC = b"\x1f\x8b"


def audit_boot_image(image):
    raw = Path(image).read_bytes()
    if len(raw) < PAGE_SIZE or raw[:8] != BOOT_MAGIC:
        raise ValueError("not an Android boot image with a complete first page")
    version = struct.unpack_from("<I", raw, 40)[0]
    if version != 4:
        raise ValueError(f"expected boot header v4, found version {version}")
    kernel_size, ramdisk_size = struct.unpack_from("<II", raw, 8)
    signature_size = struct.unpack_from("<I", raw, 1580)[0]
    page = lambda size: ((size + PAGE_SIZE - 1) // PAGE_SIZE) * PAGE_SIZE
    kernel_offset = PAGE_SIZE
    kernel_end = kernel_offset + kernel_size
    if kernel_end > len(raw):
        raise ValueError("kernel payload extends beyond image")
    kernel = raw[kernel_offset:kernel_end]
    ramdisk_offset = kernel_offset + page(kernel_size)
    signature_offset = ramdisk_offset + page(ramdisk_size)
    if signature_offset + signature_size > len(raw):
        raise ValueError("boot signature extends beyond image")
    if kernel.startswith(GZIP_MAGIC):
        compression = "gzip"
    elif kernel.startswith(LZ4_MAGIC):
        compression = "lz4-frame-or-legacy (magic is shared)"
    else:
        compression = "unknown"
    return {
        "filename": Path(image).name,
        "size_bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "header_version": version,
        "page_size": PAGE_SIZE,
        "kernel": {
            "offset": kernel_offset,
            "size_bytes": kernel_size,
            "end_offset": kernel_end,
            "prefix_hex": kernel[:16].hex(),
            "compression_magic": compression,
        },
        "ramdisk": {"offset": ramdisk_offset, "size_bytes": ramdisk_size},
        "signature": {"offset": signature_offset, "size_bytes": signature_size},
        "note": "Structural inspection only; does not establish LK acceptance or signature validity.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    try:
        report = audit_boot_image(args.image)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
