"""The test repository's coverage settings hold the bar the gate requires."""

import configparser
import json
import subprocess
import sys
from pathlib import Path

COVERAGE_RC = Path(__file__).resolve().parents[1] / ".coveragerc"


def test_coverage_floor_is_one_hundred_with_branch():
    """Line and branch coverage must reach 100 percent, or the gate fails."""
    config = configparser.ConfigParser()
    assert config.read(COVERAGE_RC), f"missing coverage config: {COVERAGE_RC}"
    assert config.getboolean("run", "branch")
    assert config.getint("report", "fail_under") == 100


def skill_folders(rc_path):
    """The skill folders the coverage config measures."""
    config = configparser.ConfigParser()
    config.read(rc_path)
    return config.get("run", "source").split()


def listed_python_files(root, folders):
    """The skill Python files git tracks or would track, ignored files left out."""
    out = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard", "-z", "--", *[f"{f}/**/*.py" for f in folders]],
        cwd=root, check=True, capture_output=True, text=True,
    ).stdout
    return {name for name in out.split("\0") if name}


def measured_python_files(root, rc_path):
    """The files the coverage report would list after a run that imports no skill code."""
    run = ["coverage", "run", f"--rcfile={rc_path}", "-m", "platform"]
    subprocess.run([sys.executable, "-m", *run], cwd=root, check=True, capture_output=True)
    report = root / "report.json"
    result = subprocess.run(
        [sys.executable, "-m", "coverage", "json", f"--rcfile={rc_path}", "--fail-under=0", "-o", str(report)],
        cwd=root, capture_output=True, text=True, check=False,
    )
    if result.returncode != 0:
        assert "No data to report" in result.stdout + result.stderr
        return set()
    return set(json.loads(report.read_text(encoding="utf-8"))["files"])


def test_coverage_lists_skill_files_no_test_imports(tmp_path):
    """A skill Python file that no test imports still appears in the report, so it cannot hide at 0 percent."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    for relative in ("herdr/scripts/tool.py", "work-log/scripts/deep/other.py"):
        target = tmp_path / relative
        target.parent.mkdir(parents=True)
        target.write_text("VALUE = 1\n", encoding="utf-8")
    folders = skill_folders(COVERAGE_RC)
    assert measured_python_files(tmp_path, COVERAGE_RC) == listed_python_files(tmp_path, folders)
    assert listed_python_files(tmp_path, folders) == {"herdr/scripts/tool.py", "work-log/scripts/deep/other.py"}


def test_coverage_lists_every_tracked_skill_file():
    """In this checkout, the report lists exactly the skill Python files git holds."""
    root = COVERAGE_RC.parents[1]
    folders = skill_folders(COVERAGE_RC)
    assert measured_python_files(root, COVERAGE_RC) == listed_python_files(root, folders)
