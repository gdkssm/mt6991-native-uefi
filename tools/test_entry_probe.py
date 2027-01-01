import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
PROBE_DIR = ROOT / "Platforms/Xiaomi/DaliK80Pkg/EntryProbe"
SOURCE = PROBE_DIR / "EntryProbe.S"
LINKER_SCRIPT = PROBE_DIR / "entryprobe.ld"


class EntryProbeBuildTests(unittest.TestCase):
    def test_source_builds_position_independent_snapshot_binary(self):
        clang = shutil.which("clang")
        lld = shutil.which("ld.lld")
        objcopy = shutil.which("llvm-objcopy") or shutil.which("objcopy")
        readelf = shutil.which("readelf")
        objdump = shutil.which("llvm-objdump") or shutil.which("objdump")
        if not all((clang, lld, objcopy, readelf, objdump)):
            self.skipTest("AArch64 probe toolchain is unavailable")

        with tempfile.TemporaryDirectory() as temp_dir:
            obj = pathlib.Path(temp_dir) / "entryprobe.o"
            elf = pathlib.Path(temp_dir) / "entryprobe.elf"
            binary = pathlib.Path(temp_dir) / "entryprobe.bin"
            subprocess.run(
                [clang, "--target=aarch64-none-elf", "-c", str(SOURCE), "-o", str(obj)],
                check=True,
            )
            subprocess.run(
                [lld, "-T", str(LINKER_SCRIPT), "-o", str(elf), str(obj)],
                check=True,
            )
            subprocess.run([objcopy, "-O", "binary", str(elf), str(binary)], check=True)
            sections = subprocess.check_output([readelf, "-SW", str(elf)], text=True)
            symbols = subprocess.check_output([readelf, "-s", str(elf)], text=True)
            program_headers = subprocess.check_output([readelf, "-l", str(elf)], text=True)
            elf_header = subprocess.check_output([readelf, "-h", str(elf)], text=True)
            relocations = subprocess.check_output([readelf, "-r", str(elf)], text=True)
            disassembly = subprocess.check_output([objdump, "-d", str(elf)], text=True)
            image = binary.read_bytes()

        self.assertRegex(sections, r"\.text\s+PROGBITS\s+0000000000000000\s+[0-9a-f]+\s+[0-9a-f]+\s+00\s+AX")
        self.assertRegex(sections, r"\.probe_record\s+PROGBITS\s+[0-9a-f]+\s+[0-9a-f]+\s+000040\s+00\s+WA")
        self.assertIn("EntryProbe", symbols)
        self.assertIn("EntryProbeRecord", symbols)
        self.assertIn("Entry point address:               0x0", elf_header)
        self.assertIn("LOAD", program_headers)
        self.assertEqual(program_headers.count("LOAD"), 2)
        self.assertNotIn("R_AARCH64_ADR_PREL_PG_HI21", relocations)
        normalized_disassembly = re.sub(
            r"#0x([0-9a-f]+)",
            lambda match: f"#{int(match.group(1), 16)}",
            disassembly,
        )
        self.assertIn("stp\tx0, x1, [x9, #8]", normalized_disassembly)
        self.assertIn("stp\tx2, x3, [x9, #24]", normalized_disassembly)
        self.assertNotRegex(disassembly, r"\b(?:bl|blr)\s")
        self.assertIn('ASSERT(SIZEOF(.probe_record) == 64', LINKER_SCRIPT.read_text())
        self.assertIn('ASSERT(EntryProbeRecord - EntryProbe <= 0x100000', LINKER_SCRIPT.read_text())
        self.assertEqual(len(image), 128)
        self.assertEqual(image[64:72], bytes.fromhex("313045424f525045"))
        self.assertEqual(image[72:], bytes(56))

    def test_probe_captures_all_arguments_before_system_register_reads(self):
        source = SOURCE.read_text()
        x0_capture = source.index("stp     x0, x1")
        x2_capture = source.index("stp     x2, x3")
        current_el = source.index("mrs     x10, CurrentEL")
        self.assertLess(x0_capture, current_el)
        self.assertLess(x2_capture, current_el)
        self.assertRegex(source, r"stp\s+x0, x1, \[x9, #8\]")
        self.assertRegex(source, r"stp\s+x2, x3, \[x9, #24\]")
        self.assertRegex(source, r"str\s+x10, \[x9, #40\]")
        self.assertRegex(source, r"str\s+x10, \[x9, #48\]")
        self.assertRegex(source, r"str\s+x11, \[x9, #56\]")
        self.assertNotRegex(source, r"\b(bl|blr)\b")


if __name__ == "__main__":
    unittest.main()
