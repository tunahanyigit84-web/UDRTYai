"""The install archive must stay self-contained, readable and account-independent."""
from pathlib import Path, PurePosixPath
import re
import unittest
from zipfile import ZipFile
from tools.package_skill import build, FILES, OUTPUT, ROOT


class PortableSkill(unittest.TestCase):
    def test_release_matches_source(self):
        self.assertEqual(OUTPUT.read_bytes(), build())

    def test_same_release_version(self):
        from UDRTYai import SURUM
        self.assertRegex(SURUM, r"^\d+\.\d$")
        self.assertIn("UDRTYai v" + SURUM, (ROOT / "README.md").read_text(encoding="utf8"))
        with ZipFile(OUTPUT) as z:
            self.assertIn("TY ai · v" + SURUM, z.read("udr/SKILL.md").decode())
            self.assertIn("Görsel ve grafiği ayrı", z.read("udr/references/evidence.md").decode())

    def test_mandatory_scan_in_both_launchers(self):
        for name in ("CLAUDE.md","AGENTS.md"):
            launch = (ROOT/name).read_text(encoding="utf8")
            self.assertIn("mandatory MCP and Skill scan", launch)
            self.assertIn(".claude/skills/udr/SKILL.md", launch)
        with ZipFile(OUTPUT) as z:
            body = z.read("udr/SKILL.md").decode()
            for token in ("Mandatory MCP and Skill scan", "every accessible page",
                          "Search authorized catalogs", "Actually call", "--pilot",
                          "unavailable catalogs", "UDR sürüm", "UDR kontrol"):
                self.assertIn(token, body)

    def test_install_tree(self):
        with ZipFile(OUTPUT) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.namelist(), ["udr/" + p for p in FILES])
            self.assertEqual(z.read("udr/LICENSE.txt").decode().splitlines(),
                             (ROOT / "LICENSE").read_text().splitlines())
            content = z.read("udr/SKILL.md").decode()
            self.assertTrue(content.startswith("---\nname: udr\n"))
            for link in re.findall(r"\]\(([^)]+)\)",content):
                self.assertIn(str(PurePosixPath("udr") / link), z.namelist())

    def test_no_external_account(self):
        with ZipFile(OUTPUT) as z:
            for name in z.namelist():
                content = z.read(name).decode()
                self.assertNotRegex(content, r"https?://|[A-Za-z]:\\|/home/|/workspace/|/Users/")
                self.assertNotIn("..",PurePosixPath(name).parts)
                self.assertFalse(PurePosixPath(name).is_absolute())


if __name__ == "__main__":
    unittest.main()
