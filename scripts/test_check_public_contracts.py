"""The public contract presence check, scripts/check_public_contracts.py.

Serves the gate's contract step (specification agent-fleet-lib: The Gate, step 6) and R-LIB-071: every public
function states its preconditions and postconditions as PEP 316 docstring lines or leading assert statements.
"""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
from pytest_bdd import scenario

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
SPEC = importlib.util.spec_from_file_location("check_public_contracts", SCRIPTS / "check_public_contracts.py")
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)

pytest_plugins = ["tests.scripts.steps.g06"]

FEATURE = "lib/repository_and_gate.feature"

BARE = "def add(a, b):\n    return a + b\n"
PRE_ONLY = 'def add(a, b):\n    """Add.\n\n    pre: a >= 0\n    """\n    return a + b\n'
BOTH = 'def add(a, b):\n    """Add.\n\n    pre: a >= 0\n    post: __return__ >= a\n    """\n    return a + b\n'
ASSERTS = "def add(a, b):\n    assert a >= 0\n    return a + b\n"
ASSERT_AFTER_WORK = "def add(a, b):\n    total = a + b\n    assert total >= 0\n    return total\n"
ASSERT_AFTER_DOCSTRING = 'def add(a, b):\n    """Add."""\n    assert a >= 0\n    return a + b\n'


@scenario(FEATURE, "A public function states its contract as a PEP 316 docstring or a leading assert")
def test_a_public_function_with_a_contract_passes():
    """R-LIB-071: a docstring contract or leading asserts satisfy the check."""


def run(tmp_path, source, name="sample.py"):
    """Run the check as a command over one file holding `source`; return the finished process."""
    target = tmp_path / name
    target.write_text(source, encoding="utf-8")
    return subprocess.run([sys.executable, str(SCRIPTS / "check_public_contracts.py"), str(target)],
                          capture_output=True, text=True, check=False)


def test_function_without_contract_is_reported(tmp_path):
    """R-LIB-071: a bare public function fails the check and is named with its line."""
    outcome = run(tmp_path, BARE)
    assert outcome.returncode == 1
    assert f"{tmp_path / 'sample.py'}:1: add" in outcome.stdout
    assert "Error:" in outcome.stderr


@pytest.mark.parametrize("source", [BOTH, ASSERTS, ASSERT_AFTER_DOCSTRING])
def test_stated_contract_passes(tmp_path, source):
    """R-LIB-071: both docstring lines, or leading asserts with or without a docstring, pass."""
    outcome = run(tmp_path, source)
    assert (outcome.returncode, outcome.stdout) == (0, "")


@pytest.mark.parametrize("source", [PRE_ONLY, ASSERT_AFTER_WORK])
def test_partial_contract_is_reported(tmp_path, source):
    """R-LIB-071: a precondition alone, or an assert after other work, is not a stated contract."""
    assert run(tmp_path, source).returncode == 1


def test_only_public_functions_are_checked():
    """R-LIB-071: private names, dunder methods, nested functions, and members of private classes are skipped."""
    source = (
        "def _private():\n    return 1\n\n"
        "class Box:\n    def __init__(self):\n        self.x = 1\n\n"
        "    def _hidden(self):\n        return 1\n\n"
        "class _Hidden:\n    def shown(self):\n        return 1\n\n"
        "def outer():\n    assert True\n\n    def inner():\n        return 1\n    return inner\n"
    )
    assert check.missing_contracts(source) == []


def test_public_method_and_async_function_are_checked():
    """R-LIB-071: a public method and an async function count as public functions."""
    source = "class Box:\n    def shown(self):\n        return 1\n\nasync def fetch():\n    return 1\n"
    assert check.missing_contracts(source) == [(2, "Box.shown"), (5, "fetch")]


def test_unreadable_file_exits_two(tmp_path):
    """R-LIB-071: a file that cannot be parsed is an error, not a pass."""
    assert run(tmp_path, "def broken(:\n").returncode == 2
    missing = subprocess.run([sys.executable, str(SCRIPTS / "check_public_contracts.py"), str(tmp_path / "none.py")],
                             capture_output=True, text=True, check=False)
    assert missing.returncode == 2


def test_public_functions_in_compound_statements_are_checked():
    """R-LIB-071: a public def under try/except, if/else, with, for, or while is reported; a private one is not."""
    source = (
        "try:\n    import tomllib\nexcept ImportError:\n    def load():\n        return 1\n\n"
        "if True:\n    def first():\n        return 1\nelse:\n    def second():\n        return 1\n\n"
        "with open('x') as handle:\n    def third():\n        return 1\n\n"
        "for _ in ():\n    def fourth():\n        return 1\n\n"
        "class Box:\n    if True:\n        def fifth(self):\n            return 1\n\n"
        "if True:\n    def _private():\n        return 1\n"
    )
    assert [name for _, name in check.missing_contracts(source)] == [
        "load", "first", "second", "third", "fourth", "Box.fifth"]


def test_every_path_is_checked_when_one_fails(tmp_path):
    """R-LIB-071: an unparsable path does not stop the run; all misses print and the exit status is 2."""
    broken = tmp_path / "a_broken.py"
    broken.write_text("def broken(:\n", encoding="utf-8")
    bare = tmp_path / "b_bare.py"
    bare.write_text(BARE, encoding="utf-8")
    command = [sys.executable, str(SCRIPTS / "check_public_contracts.py"), str(broken), str(tmp_path / "none.py"),
               str(bare)]
    outcome = subprocess.run(command, capture_output=True, text=True, check=False)
    assert outcome.returncode == 2
    assert f"{bare}:1: add" in outcome.stdout
    assert outcome.stderr.count("cannot check") == 2


def test_default_paths_are_the_shipped_skill_scripts(tmp_path):
    """R-LIB-071: with no paths the check reads every Python file under a skill's scripts folder."""
    for name in ("one", "two"):
        folder = tmp_path / name / "scripts" / "pkg"
        folder.mkdir(parents=True)
        (folder / "mod.py").write_text(BOTH, encoding="utf-8")
        (tmp_path / name / "SKILL.md").write_text("skill", encoding="utf-8")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "dev.py").write_text(BARE, encoding="utf-8")
    found = check.shipped_files(tmp_path)
    assert [path.relative_to(tmp_path).as_posix() for path in found] == [
        "one/scripts/pkg/mod.py", "two/scripts/pkg/mod.py"]


def test_a_folder_argument_is_searched(tmp_path):
    """R-LIB-071: a folder named on the command line is searched for Python files."""
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "mod.py").write_text(BARE, encoding="utf-8")
    outcome = subprocess.run([sys.executable, str(SCRIPTS / "check_public_contracts.py"), str(tmp_path)],
                             capture_output=True, text=True, check=False)
    assert outcome.returncode == 1
    assert "mod.py:1: add" in outcome.stdout


def test_the_shipped_code_states_its_contracts():
    """R-LIB-071: the check passes over the shipped skill code of this checkout."""
    outcome = subprocess.run([sys.executable, str(SCRIPTS / "check_public_contracts.py")],
                             capture_output=True, text=True, check=False, cwd=SCRIPTS.parent)
    assert (outcome.returncode, outcome.stdout) == (0, "")
