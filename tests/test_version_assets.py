from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import version_assets


class VersionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root/"browser").mkdir()
        (self.root/"runtime").mkdir()
        self.write("index.html", '<link href="browser/style.css?v=1"><script src="browser/atelier.js"></script>')
        self.write("browser/style.css", "body {}")
        self.write("browser/atelier.js", 'import { a } from "./interface.js?v=7";\nimport { b } from "./leaf.js";')
        self.write("browser/interface.js", "export const a = 1;")
        self.write("browser/leaf.js", "export const b = 1;")
        self.write("browser/worker.js", "// worker")
        self.archive("print(1)")
        version_assets.update(self.root)

    def write(self, name, text):
        (self.root/name).write_text(text, encoding="utf-8")

    def archive(self, text):
        with ZipFile(self.root/"runtime"/"atelier.zip", "w") as archive:
            archive.writestr("main.py", text)

    def test_a_second_run_changes_nothing(self):
        self.assertEqual(version_assets.outdated(self.root), [])

    def test_a_change_reaches_everything_that_loads_the_file(self):
        self.write("browser/leaf.js", "export const b = 2;")
        self.assertEqual(version_assets.outdated(self.root), ["browser/atelier.js", "index.html"])

    def test_worker_and_archive_belong_to_the_interface(self):
        self.write("browser/worker.js", "// new worker")
        self.assertEqual(version_assets.outdated(self.root), ["browser/atelier.js", "index.html"])
        version_assets.update(self.root)
        self.archive("print(2)")
        self.assertEqual(version_assets.outdated(self.root), ["browser/atelier.js", "index.html"])

    def test_styles_only_change_the_page(self):
        self.write("browser/style.css", "body { margin: 0 }")
        self.assertEqual(version_assets.outdated(self.root), ["index.html"])


class ShippedFilesTests(unittest.TestCase):
    def test_every_module_import_is_versioned(self):
        for path in (version_assets.ROOT/"browser").glob("*.js"):
            for match in version_assets.MODULE.finditer(path.read_text(encoding="utf-8")):
                with self.subTest(file=path.name, module=match[2]):
                    self.assertIn("?v=", match[0])


if __name__ == "__main__":
    unittest.main()
