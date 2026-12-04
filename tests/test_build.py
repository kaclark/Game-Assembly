"""Static bundle validation and path safety."""

import json
from pathlib import Path
import tempfile
import unittest

from game_assembly.build import build


class BuildTests(unittest.TestCase):
    def test_example_bundle_contains_runtime_and_browser_modules(self):
        example = Path(__file__).resolve().parents[1] / "examples" / "grid_chase"
        with tempfile.TemporaryDirectory() as temp:
            output = build(example, Path(temp) / "site")
            manifest = json.loads((output / "game-assembly.json").read_text())
            self.assertEqual(manifest["entry"], {"module": "game", "factory": "create_game"})
            for name in ("index.html", "app.js", "runtime/game.py", "runtime/game_assembly/runtime.py",
                         "_game_assembly/worker.js", "_game_assembly/client.js", "_game_assembly/render.js"):
                self.assertTrue((output / name).is_file(), name)

    def test_rejects_source_outside_project(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp) / "project"
            (project / "web").mkdir(parents=True)
            (project / "game-assembly.json").write_text(json.dumps({
                "entry": {"module": "game", "factory": "create_game"},
                "sources": ["../secret.py"], "assets": {}
            }))
            (Path(temp) / "secret.py").write_text("secret")
            with self.assertRaises(ValueError):
                build(project, Path(temp) / "site")


if __name__ == "__main__":
    unittest.main()
