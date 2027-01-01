import struct
import tempfile
import unittest
from pathlib import Path

from audit_boot_image import PAGE_SIZE, audit_boot_image


def make_image(kernel, ramdisk=b"", signature=b""):
    header = bytearray(PAGE_SIZE)
    header[:8] = b"ANDROID!"
    struct.pack_into("<II", header, 8, len(kernel), len(ramdisk))
    struct.pack_into("<I", header, 40, 4)
    struct.pack_into("<I", header, 1580, len(signature))
    pad = lambda data: data + bytes((-len(data)) % PAGE_SIZE)
    return bytes(header) + pad(kernel) + pad(ramdisk) + signature


class BootImageAuditTests(unittest.TestCase):
    def audit_bytes(self, payload):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "boot.img"
            path.write_bytes(payload)
            return audit_boot_image(path)

    def test_reports_gzip_kernel_and_v4_offsets(self):
        report = self.audit_bytes(make_image(b"\x1f\x8bpayload", b"ramdisk", b"sig"))
        self.assertEqual(report["header_version"], 4)
        self.assertEqual(report["kernel"]["compression_magic"], "gzip")
        self.assertEqual(report["kernel"]["offset"], PAGE_SIZE)
        self.assertEqual(report["ramdisk"]["offset"], PAGE_SIZE * 2)
        self.assertEqual(report["signature"]["size_bytes"], 3)

    def test_does_not_claim_lz4_variant_from_shared_magic(self):
        report = self.audit_bytes(make_image(b"\x02\x21\x4c\x18payload"))
        self.assertEqual(report["kernel"]["compression_magic"],
                         "lz4-frame-or-legacy (magic is shared)")

    def test_rejects_truncated_kernel(self):
        image = bytearray(make_image(b"kernel"))
        struct.pack_into("<I", image, 8, PAGE_SIZE * 2)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "boot.img"
            path.write_bytes(image)
            with self.assertRaisesRegex(ValueError, "kernel payload extends"):
                audit_boot_image(path)

    def test_rejects_non_android_image(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "boot.img"
            path.write_bytes(bytes(PAGE_SIZE))
            with self.assertRaisesRegex(ValueError, "not an Android boot image"):
                audit_boot_image(path)


if __name__ == "__main__":
    unittest.main()
