"""Build a static Pyodide game from a declarative project manifest."""

import argparse
import json
from pathlib import Path
import shutil


DEFAULT_PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs"
SDK = Path(__file__).resolve().parent


def _relative_file(root: Path, name: str) -> Path:
    if not isinstance(name, str) or not name or Path(name).is_absolute():
        raise ValueError(f"Expected a relative file path: {name!r}")
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"Missing or unsafe file: {name}")
    return path


def build(project: Path, output: Path) -> Path:
    """Copy game assets and the SDK into an independently hosted directory."""
    project = project.resolve()
    output = output.resolve()
    manifest = json.loads(_relative_file(project, "game-assembly.json").read_text())
    web = (project / manifest.get("web", "web")).resolve()
    if not web.is_relative_to(project) or not web.is_dir():
        raise ValueError("web must name a directory inside the project.")
    if output == project or output == web or output.is_relative_to(web):
        raise ValueError("Output cannot replace the project or its web source.")
    entry = manifest.get("entry", {})
    if not isinstance(entry.get("module"), str) or not isinstance(entry.get("factory"), str):
        raise ValueError("entry.module and entry.factory are required.")
    sources = manifest.get("sources", [])
    assets = manifest.get("assets", {})
    if not isinstance(sources, list) or not sources or not isinstance(assets, dict):
        raise ValueError("sources must be a nonempty list and assets must be an object.")
    resolved_sources = [(_relative_file(project, name), name) for name in sources]
    resolved_assets = {key: (_relative_file(project, name), name) for key, name in assets.items()}
    if any(not name.endswith((".py", ".zip")) for _, name in resolved_sources):
        raise ValueError("Sources must be Python files or Python package ZIPs.")
    if any(not name.endswith(".json") for _, name in resolved_assets.values()):
        raise ValueError("Assets must be exported JSON, never pickle files.")
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(web, output, dirs_exist_ok=True)
    runtime = output / "runtime"
    runtime.mkdir(exist_ok=True)
    for source, name in resolved_sources:
        target = runtime / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    sdk_package = runtime / "game_assembly"
    sdk_package.mkdir(exist_ok=True)
    for name in ("__init__.py", "runtime.py"):
        shutil.copy2(SDK / name, sdk_package / name)
    asset_urls = {}
    for key, (source, name) in resolved_assets.items():
        if not isinstance(key, str) or not key:
            raise ValueError("Asset names must be nonempty strings.")
        target = runtime / "assets" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        asset_urls[key] = f"runtime/assets/{name}"
    sdk_static = output / "_game_assembly"
    shutil.copytree(SDK / "static", sdk_static, dirs_exist_ok=True)
    config = {
        "format": 1,
        "pyodide_url": manifest.get("pyodide_url", DEFAULT_PYODIDE),
        "sources": [f"runtime/{name}" for _, name in resolved_sources],
        "assets": asset_urls,
        "entry": entry,
    }
    (output / "game-assembly.json").write_text(json.dumps(config, indent=2) + "\n")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", nargs="?", choices=["build"])
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    target = args.output or args.project / "dist"
    try:
        print(f"Built {build(args.project, target)}")
    except (ValueError, OSError, json.JSONDecodeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
