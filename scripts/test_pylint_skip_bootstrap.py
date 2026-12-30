"""The pylint plugin keeps the duplicate-code check off the generated bootstrap block and nothing else."""

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

from pylint.checkers import symilar

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("pylint_skip_bootstrap", ROOT / "tools" / "pylint_skip_bootstrap.py")
plugin = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(plugin)
BEGIN, END = plugin.BEGIN, plugin.END

DUPLICATE = '''def shared(values):
    """Sum twice."""
    total = 0
    for value in values:
        total += value
        total += value
    return total
'''
BLOCK = f'''{BEGIN}
import sys
FIRST = sys.argv
SECOND = FIRST
THIRD = SECOND
FOURTH = THIRD
{END}
'''


def run_pylint(bodies):
    """Run only the duplicate-code check over one temporary module for each body."""
    with tempfile.TemporaryDirectory() as folder:
        files = []
        for index, body in enumerate(bodies):
            path = Path(folder) / f"mod{index}.py"
            path.write_text(f'"""Module {index}."""\n\n{body}', encoding="utf-8")
            files.append(str(path))
        return subprocess.run(
            [sys.executable, "-m", "pylint", "--rcfile", str(ROOT / ".pylintrc"), "--disable=all",
             "--enable=duplicate-code", *files], capture_output=True, text=True, check=False, cwd=ROOT)


def test_only_the_marked_block_is_blanked():
    """A complete block, markers included, is blanked; a stray END or a later block is handled in order."""
    lines = ["a = 1", BEGIN, "b = 2", END, "c = 3", END, BEGIN, "d = 4", END]
    assert plugin.blank_generated_block(lines) == ["a = 1", "", "", "", "c = 3", END, "", "", ""]


def test_a_marker_must_match_in_full():
    """A marker that differs in any way blanks nothing."""
    lines = ["# BEGIN agent-fleet entry bootstrap", "b = 2", END, BEGIN + " extra", "c = 3", END]
    assert plugin.blank_generated_block(lines) == lines


def test_a_begin_with_no_end_blanks_nothing():
    """An unmatched BEGIN leaves the rest of the file compared."""
    lines = ["a = 1", BEGIN, "b = 2", "c = 3"]
    assert plugin.blank_generated_block(lines) == lines


def test_register_replaces_the_checker_function(monkeypatch):
    """After `register`, the similarity checker reads lines with the block blanked."""
    monkeypatch.setattr(symilar, "stripped_lines", symilar.stripped_lines)
    plugin.register(None)
    result = symilar.stripped_lines(["x = 1", BEGIN, "y = 2", END], False, False, False, False)
    assert [line.text for line in result] == ["x = 1"]


def test_a_repeated_generated_block_passes_and_a_repeated_function_fails():
    """Pylint with the plugin: a repeated block passes, a repeated function fails."""
    assert not run_pylint([BLOCK, BLOCK, BLOCK]).returncode
    failed = run_pylint([DUPLICATE, DUPLICATE])
    assert failed.returncode
    assert "duplicate-code" in failed.stdout


def test_an_unmatched_begin_leaves_a_later_duplicate_reported():
    """A BEGIN with no END cannot hide a duplicate after it."""
    unmatched = f"{BEGIN}\n{DUPLICATE}"
    failed = run_pylint([unmatched, unmatched])
    assert failed.returncode
    assert "duplicate-code" in failed.stdout
