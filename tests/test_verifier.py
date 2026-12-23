import importlib.util
from pathlib import Path
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("agent_installer", ROOT / "scripts/install_agent.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)

class VerifierTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)

    def test_profile_matches_skill(self):
        profile = tomllib.loads((ROOT / "agents/verifier.toml").read_text(encoding="utf-8"))
        skill = (ROOT / "skills/verifier/SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(profile["name"], "verifier")
        self.assertEqual(profile["developer_instructions"].strip(), skill.split("---\n", 2)[2].strip())
        self.assertNotIn("model", profile)

    def test_preview_install_check(self):
        self.assertIn("Would", installer.install(self.home, "preview"))
        self.assertFalse((self.home / "agents").exists())
        installer.install(self.home, "apply")
        self.assertEqual(installer.install(self.home, "check"), "Verified")
        self.assertEqual(installer.install(self.home, "apply"), "Already up to date")

    def test_preserve_other_profile(self):
        agents = self.home / "agents"
        agents.mkdir()
        other = agents / "explorer.toml"
        other.write_text("custom")
        installer.install(self.home, "apply")
        self.assertEqual(other.read_text(), "custom")

    def test_preserve_local_verifier(self):
        agents = self.home / "agents"
        agents.mkdir()
        target = agents / "verifier.toml"
        target.write_text("custom")
        with self.assertRaises(ValueError):
            installer.install(self.home, "apply")
        self.assertEqual(target.read_text(), "custom")

if __name__ == "__main__":
    unittest.main()
