#!/usr/bin/env python3
"""Write deterministic metadata for a built EDK2 EFI application."""

import argparse
import hashlib
import json
from pathlib import Path


def build_manifest(image_path, *, source_revision, edk2_revision, dsc, target, toolchain, build_flags):
    image_path = Path(image_path)
    image = image_path.read_bytes()
    return {
        "schema_version": 1,
        "artifact": {
            "filename": image_path.name,
            "size_bytes": len(image),
            "sha256": hashlib.sha256(image).hexdigest(),
        },
        "source_revision": source_revision,
        "edk2_revision": edk2_revision,
        "dsc": dsc,
        "target": target,
        "toolchain": toolchain,
        "build_flags": build_flags,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--source-revision", required=True)
    parser.add_argument("--edk2-revision", required=True)
    parser.add_argument("--dsc", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--toolchain", required=True)
    parser.add_argument("--build-flags", required=True)
    args = parser.parse_args()

    manifest = build_manifest(
        args.image,
        source_revision=args.source_revision,
        edk2_revision=args.edk2_revision,
        dsc=args.dsc,
        target=args.target,
        toolchain=args.toolchain,
        build_flags=args.build_flags,
    )
    args.output.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
