"""The suppression scan fails on any lint-suppression comment and ignores look-alike text in strings."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_suppressions.py"
SPEC = importlib.util.spec_from_file_location("check_suppressions", SCRIPT)
scan_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scan_module)

FORMS = [
    "import os  # noqa",
    "#noqa: E501",
    "x = 1  # NOQA",
    "# pylint: disable=all",
    "# type: ignore",
    "x = 1  # pragma: no cover",
    "x = 1  # nosec",
    "x = 1  # NoSec B101",
    "x = 1  # pyright: ignore[reportGeneralTypeIssues]",
    "# mypy: ignore-errors",
    "# MYPY: disable-error-code=attr-defined",
    "x = 1  # fmt: skip",
    "# fmt: off",
    "# FMT: OFF",
]


def scan(tmp_path, source):
    """Run the scan as a command over one file holding `source`; return the finished process."""
    target = tmp_path / "sample.py"
    target.write_text(source, encoding="utf-8")
    return subprocess.run([sys.executable, str(SCRIPT), str(target)], capture_output=True, text=True, check=False)


def test_noqa_comment_fails_the_scan(tmp_path):
    """A `# noqa` comment makes the scan exit 1 and name the file and line."""
    result = scan(tmp_path, "import os  # noqa\n")
    assert result.returncode == 1
    assert "sample.py:1" in result.stdout


@pytest.mark.parametrize("comment", FORMS)
def test_each_suppression_form_fails_the_scan(tmp_path, comment):
    """Every suppression form, in any letter case, fails the scan."""
    assert scan(tmp_path, f"{comment}\n").returncode == 1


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


def test_find_suppressions_returns_line_and_comment():
    """The finder reports the line number and the comment text, and only for suppressions."""
    source = "a = 1\nb = 2  # noqa: E501\n# plain\n"
    assert scan_module.find_suppressions(source) == [(2, "# noqa: E501")]


def test_main_returns_one_and_reports_on_stderr(tmp_path, capsys):
    """`main` returns 1 for a hit, printing `path:line: text` and an error line."""
    target = tmp_path / "bad.py"
    target.write_text("x = 1  # nosec\n", encoding="utf-8")
    assert scan_module.main([str(target)]) == 1
    captured = capsys.readouterr()
    assert captured.out == f"{target}:1: # nosec\n"
    assert "suppression comments are not allowed" in captured.err


def test_main_returns_zero_for_a_clean_file(tmp_path):
    """`main` returns 0 when nothing is found."""
    target = tmp_path / "ok.py"
    target.write_text("x = 1\n", encoding="utf-8")
    assert not scan_module.main([str(target)])


@pytest.mark.parametrize("content", [b"\xff\xfe = 1\n", b"x = (\n"])
def test_main_returns_two_for_a_file_it_cannot_scan(tmp_path, capsys, content):
    """Undecodable or untokenizable text is a scan error, not a pass."""
    target = tmp_path / "broken.py"
    target.write_bytes(content)
    assert scan_module.main([str(target)]) == 2
    assert "cannot scan" in capsys.readouterr().err


def test_main_with_no_paths_scans_tracked_and_untracked_files(tmp_path, monkeypatch, capsys):
    """With no paths `main` scans the checkout's files that git tracks or would track, and skips ignored ones."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_text("ignored.py\n", encoding="utf-8")
    (tmp_path / "ignored.py").write_text("x = 1  # noqa\n", encoding="utf-8")
    (tmp_path / "clean.py").write_text("x = 1\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert not scan_module.main([])
    (tmp_path / "new.py").write_text("x = 1  # noqa\n", encoding="utf-8")
    assert scan_module.main([]) == 1
    assert "new.py:1" in capsys.readouterr().out
