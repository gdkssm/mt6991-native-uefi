import hashlib
import tempfile
import unittest
from pathlib import Path

from build_manifest import build_manifest


class BuildManifestTests(unittest.TestCase):
    def test_manifest_records_artifact_identity_and_build_inputs(self):
        payload = b"example EFI payload"
        with tempfile.TemporaryDirectory() as temp_dir:
            image = Path(temp_dir) / "BootProbe.efi"
            image.write_bytes(payload)
            manifest = build_manifest(
                image,
                source_revision="source-sha",
                edk2_revision="edk2-sha",
                dsc="Platforms/Xiaomi/DaliK80Pkg/DaliK80Pkg.dsc",
                target="DEBUG_AARCH64",
                toolchain="GCC 13.3.0",
                build_flags="-n 2",
            )

        self.assertEqual(manifest["artifact"]["filename"], "BootProbe.efi")
        self.assertEqual(manifest["artifact"]["size_bytes"], len(payload))
        self.assertEqual(manifest["artifact"]["sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(manifest["source_revision"], "source-sha")
        self.assertEqual(manifest["edk2_revision"], "edk2-sha")
        self.assertEqual(manifest["dsc"], "Platforms/Xiaomi/DaliK80Pkg/DaliK80Pkg.dsc")
        self.assertEqual(manifest["target"], "DEBUG_AARCH64")
        self.assertEqual(manifest["toolchain"], "GCC 13.3.0")
        self.assertEqual(manifest["build_flags"], "-n 2")

    def test_same_inputs_produce_equal_manifests(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            image = Path(temp_dir) / "BootProbe.efi"
            image.write_bytes(b"stable")
            inputs = dict(
                source_revision="s",
                edk2_revision="e",
                dsc="p.dsc",
                target="DEBUG_AARCH64",
                toolchain="GCC",
                build_flags="-n 2",
            )
            self.assertEqual(build_manifest(image, **inputs), build_manifest(image, **inputs))


if __name__ == "__main__":
    unittest.main()
