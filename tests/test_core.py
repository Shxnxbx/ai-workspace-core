import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("installer", ROOT / "scripts/install_global.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)

class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)

    def test_preview_no_write(self):
        installer.install(self.home, "preview")
        self.assertFalse((self.home / "AGENTS.md").exists())

    def test_apply_and_check(self):
        installer.install(self.home, "apply")
        self.assertEqual(installer.install(self.home, "check"), "Verified")
        self.assertEqual(installer.install(self.home, "apply"), "Already up to date")

    def test_unmanaged_preserved(self):
        target = self.home / "AGENTS.md"
        target.write_text("custom")
        with self.assertRaises(ValueError):
            installer.install(self.home, "apply")
        self.assertEqual(target.read_text(), "custom")

    def test_managed_edited_preserved(self):
        installer.install(self.home, "apply")
        target = self.home / "AGENTS.md"
        edited = target.read_bytes() + b"extra"
        target.write_bytes(edited)
        with self.assertRaises(ValueError):
            installer.install(self.home, "apply")
        self.assertEqual(target.read_bytes(), edited)

    def test_override_blocks_install(self):
        (self.home / "AGENTS.override.md").write_text("override")
        with self.assertRaises(ValueError):
            installer.install(self.home, "apply")

    def test_quality_first(self):
        rules = (ROOT / 'AGENTS.md').read_text(encoding='utf-8').splitlines()
        first = next(line for line in rules if line.startswith('- '))
        self.assertTrue(first.startswith('- Prioridad absoluta: calidad antes que tokens.'))

    def test_budget(self):
        self.assertLessEqual(len((ROOT / "AGENTS.md").read_bytes()), 2048)

if __name__ == "__main__":
    unittest.main()
