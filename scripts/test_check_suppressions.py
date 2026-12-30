"""The suppression scan fails on any lint-suppression comment and ignores look-alike text in strings."""

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_suppressions.py"


def scan(tmp_path, source):
    """Run the scan over one file holding `source`; return the finished process."""
    target = tmp_path / "sample.py"
    target.write_text(source, encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(target)], capture_output=True, text=True, check=False
    )


def test_noqa_comment_fails_the_scan(tmp_path):
    """A `# noqa` comment makes the scan exit 1 and name the file and line."""
    result = scan(tmp_path, "import os  # noqa\n")
    assert result.returncode == 1
    assert "sample.py:1" in result.stdout


def test_each_suppression_form_fails_the_scan(tmp_path):
    """Pylint, type-checker, and coverage pragmas fail the scan the same way."""
    for comment in ("# pylint: disable=all", "#noqa: E501", "# type: ignore", "x = 1  # pragma: no cover"):
        result = scan(tmp_path, f"{comment}\n")
        assert result.returncode == 1, comment


def test_look_alike_text_in_a_string_passes(tmp_path):
    """Text inside a string is not a comment, so it passes."""
    result = scan(tmp_path, 'TEXT = "# noqa and # pylint: disable"\n')
    assert not result.returncode
    assert not result.stdout


def test_plain_comment_passes(tmp_path):
    """An ordinary comment passes."""
    assert not scan(tmp_path, "# a plain note\nx = 1\n").returncode


def test_unreadable_file_is_an_error(tmp_path):
    """A path that is not a file exits 2 with a message on stderr."""
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path / "missing.py")], capture_output=True, text=True, check=False
    )
    assert result.returncode == 2
    assert "missing.py" in result.stderr


def test_no_paths_scans_every_tracked_python_file():
    """With no paths the scan reads the checkout's Python files and finds none to fail."""
    result = subprocess.run(
        [sys.executable, str(SCRIPT)], capture_output=True, text=True, check=False, cwd=SCRIPT.parents[1]
    )
    assert not result.returncode, result.stdout
