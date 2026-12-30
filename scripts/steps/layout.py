"""Helpers for the repository layout checks (G07): what the checkout holds and what shipped code imports."""

import ast
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ["agent-fleet", "agent-fleet-lib", "decision-log", "herdr", "task-management", "work-log"]
PARTS = ["SKILL.md", "scripts", "references", "assets"]
SCAN_FILE = "notes.txt"


def own_packages(root):
    """The module names the skills ship: each `scripts/*/` folder with an `__init__.py`, and each `scripts/*.py`."""
    names = set()
    for name in SKILLS:
        scripts = root / name / "scripts"
        names |= {p.name for p in scripts.glob("*/") if (p / "__init__.py").is_file()}
        names |= {p.stem for p in scripts.glob("*.py")}
    return names


def skill_folders(root):
    """The sorted names of top-level folders that hold a SKILL.md or carry one of the fixed skill names."""
    return sorted(p.name for p in root.iterdir() if p.is_dir() and ((p / "SKILL.md").exists() or p.name in SKILLS))


def missing_parts(root):
    """Each `folder/part` that a skill folder lacks."""
    return [f"{name}/{part}" for name in SKILLS for part in PARTS if not (root / name / part).exists()]


def foreign_imports(sources, own=None):
    """Map each source name to its imports that are neither standard library nor the suite's own."""
    own = own_packages(ROOT) if own is None else own
    found = {}
    for name, text in sources.items():
        modules = []
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Import):
                modules += [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                modules.append(node.module.split(".")[0])
        bad = [m for m in modules if m not in sys.stdlib_module_names and m not in own]
        if bad:
            found[name] = bad
    return found


def shipped_sources(root):
    """The text of every Python file under a skill's `scripts` folder, keyed by its path."""
    return {
        str(path.relative_to(root)): path.read_text(encoding="utf-8")
        for name in SKILLS
        for path in sorted((root / name / "scripts").rglob("*.py"))
    }


def scan(folder, text):
    """Run `just scan-private` in a fresh git repository holding this checkout's justfile and one tracked file."""
    folder.mkdir(parents=True)
    shutil.copy(ROOT / "justfile", folder / "justfile")
    (folder / SCAN_FILE).write_text(text, encoding="utf-8")
    env = {**os.environ, "PRIVATE_PATTERNS_FILE": str(folder / "no-patterns.txt")}
    env.pop("CI", None)
    subprocess.run(["git", "init", "-q"], cwd=folder, check=True)
    subprocess.run(["git", "add", "."], cwd=folder, check=True)
    return subprocess.run(
        ["just", "scan-private"], cwd=folder, env=env, capture_output=True, text=True, check=False,
    )
