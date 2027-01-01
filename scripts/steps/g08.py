"""Steps for the symbolic contract check (R-LIB-071): CrossHair run through the just recipe."""

import re
import subprocess
from pathlib import Path

from pytest_bdd import given, then, when

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "broken_contract.py"
ROOT = Path(__file__).resolve().parents[3]
SOUND = '''def double(number: int) -> int:
    """Return twice ``number``.

    pre: isinstance(number, int)
    post: __return__ == number * 2
    """
    return number * 2
'''


def run_recipe(path):
    """Run `just check-crosshair` on `path` from the repository root."""
    return subprocess.run(["just", "check-crosshair", str(path)], cwd=ROOT, capture_output=True, text=True,
                          check=False, timeout=180)


@given("a public function with a contract that no input breaks", target_fixture="source")
def _sound_contract():
    return SOUND


@given("a public function with a contract that some input breaks", target_fixture="source")
def _broken_contract():
    return FIXTURE.read_text(encoding="utf-8")


@when("I run the symbolic check", target_fixture="outcome")
def _run_the_check(source, tmp_path):
    path = tmp_path / "sample.py"
    path.write_text(source, encoding="utf-8")
    return run_recipe(path)


@then("the check fails and shows a breaking input")
def _check_fails(outcome):
    assert outcome.returncode == 1
    assert re.search(r"when calling \w+\([^)\n]*\)", outcome.stdout)
