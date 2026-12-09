from pathlib import Path
import hashlib
import json
import re
import unittest

PROJECT = Path(__file__).resolve().parents[1]
MODEL = PROJECT / "models" / "v1_1a"

class PublicProject(unittest.TestCase):
    def test_public_manifest(self):
        manifest = json.loads((MODEL / "manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(manifest)
        for relative, expected in manifest.items():
            digest = hashlib.sha256((MODEL / relative).read_bytes()).hexdigest()
            self.assertEqual(digest, expected, relative)

    def test_local_markdown_links(self):
        pages = [PROJECT / "README.md", *sorted((PROJECT / "docs").glob("*.md")),
                 MODEL / "README.md"]
        link = re.compile(r"\]\(([^)]+)\)")
        for page in pages:
            for target in link.findall(page.read_text(encoding="utf-8")):
                target = target.split("#", 1)[0]
                if not target or target.startswith(("http://", "https://", "mailto:")):
                    continue
                self.assertTrue((page.parent / target).exists(),
                                f"{page.relative_to(PROJECT)} -> {target}")

if __name__ == "__main__":
    unittest.main()
