"""Steps of the public contract presence scenario (R-LIB-071): the check run as a real program."""

import subprocess
import sys
from pathlib import Path

from pytest_bdd import given, then, when

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "check_public_contracts.py"

DOCSTRING_CONTRACT = '''def double(number):
    """Return twice `number`.

    pre: isinstance(number, int)
    post: __return__ == number * 2
    """
    return number * 2
'''

ASSERT_CONTRACT = '''def half(number):
    assert number % 2 == 0
    result = number // 2
    assert result * 2 == number
    return result
'''


@given("a public function whose preconditions and postconditions are a PEP 316 docstring or leading assert statements",
       target_fixture="sources")
def _contracted_functions():
    return [DOCSTRING_CONTRACT, ASSERT_CONTRACT]


@when("I run the public contract check", target_fixture="outcome")
def _run_the_check(sources, tmp_path):
    paths = []
    for number, source in enumerate(sources):
        path = tmp_path / f"sample_{number}.py"
        path.write_text(source, encoding="utf-8")
        paths.append(str(path))
    return subprocess.run([sys.executable, str(SCRIPT), *paths], capture_output=True, text=True, check=False)


@then("the check passes")
def _check_passes(outcome):
    assert (outcome.returncode, outcome.stdout) == (0, "")
