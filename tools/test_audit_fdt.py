import struct
import unittest

from fdt_header import HEADER_SIZE, MAGIC, validate_header


class ValidateHeaderTests(unittest.TestCase):
    def make_blob(self, **overrides):
        fields = {
            "magic": MAGIC,
            "total": 80,
            "struct_off": 56,
            "strings_off": 72,
            "reserve_off": 40,
            "version": 17,
            "last": 16,
            "bootcpu": 0,
            "strings_size": 8,
            "struct_size": 16,
        }
        fields.update(overrides)
        header = struct.pack(
            ">10I",
            fields["magic"], fields["total"], fields["struct_off"],
            fields["strings_off"], fields["reserve_off"], fields["version"],
            fields["last"], fields["bootcpu"], fields["strings_size"],
            fields["struct_size"],
        )
        blob = bytearray(fields["total"])
        blob[:HEADER_SIZE] = header
        if fields["reserve_off"] + 16 <= len(blob):
            struct.pack_into(">QQ", blob, fields["reserve_off"], 0, 0)
        return bytes(blob)

    def test_accepts_valid_header_and_terminated_reserve_map(self):
        self.assertEqual(validate_header(self.make_blob()), [])

    def test_rejects_short_header(self):
        self.assertEqual(validate_header(b"\xd0\x0d"), ["shorter than FDT header"])

    def test_rejects_bad_magic(self):
        errors = validate_header(self.make_blob(magic=0))
        self.assertTrue(any("bad magic" in error for error in errors))

    def test_rejects_totalsize_larger_than_file(self):
        blob = self.make_blob()
        header = bytearray(blob[:HEADER_SIZE])
        struct.pack_into(">I", header, 4, len(blob) + 1)
        errors = validate_header(bytes(header) + blob[HEADER_SIZE:])
        self.assertTrue(any("invalid totalsize" in error for error in errors))

    def test_rejects_overflowing_structure_block(self):
        errors = validate_header(self.make_blob(struct_off=64, struct_size=32))
        self.assertIn("structure block extends past totalsize", errors)

    def test_rejects_out_of_bounds_strings_offset(self):
        errors = validate_header(self.make_blob(strings_off=80))
        self.assertTrue(any("strings offset out of bounds" in error for error in errors))

    def test_rejects_unterminated_reserve_map(self):
        blob = bytearray(self.make_blob(total=72, struct_off=56, strings_off=64, struct_size=8))
        for offset in range(40, 72, 16):
            struct.pack_into(">QQ", blob, offset, 0x1000, 0x1000)
        errors = validate_header(bytes(blob))
        self.assertIn("reserve map has no complete terminator within totalsize", errors)

    def test_rejects_unsupported_version_pair(self):
        errors = validate_header(self.make_blob(version=15, last=16))
        self.assertTrue(any("unsupported version pair" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
