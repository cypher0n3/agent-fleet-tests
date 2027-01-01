"""The CrossHair recipe, `just check-crosshair`.

Serves the gate's contract step (specification agent-fleet-lib: The Gate, step 6) and R-LIB-071: the symbolic
checker reports an input that breaks a function contract, and passes when none does.
"""

import re
import subprocess
from pathlib import Path

from pytest_bdd import scenario

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "broken_contract.py"
ROOT = Path(__file__).resolve().parents[2]

pytest_plugins = ["tests.scripts.steps.g06", "tests.scripts.steps.g08"]

FEATURE = "lib/repository_and_gate.feature"


def _run(path):
    """Run `just check-crosshair` on `path` from the repository root."""
    return subprocess.run(["just", "check-crosshair", str(path)], cwd=ROOT, capture_output=True, text=True,
                          check=False, timeout=180)


@scenario(FEATURE, "The symbolic checker finds no input that breaks a contract")
def test_a_sound_contract_passes_the_symbolic_check():
    """R-LIB-071: a contract that holds passes the symbolic check."""


@scenario(FEATURE, "The symbolic checker finds an input that breaks a contract")
def test_a_broken_contract_fails_the_symbolic_check():
    """R-LIB-071: a contract that some input breaks fails and shows that input."""


def test_fixture_with_broken_postcondition_fails_the_recipe():
    """R-LIB-071: the broken-contract fixture fails check-crosshair and names a breaking input."""
    outcome = _run(FIXTURE)
    assert outcome.returncode == 1
    assert re.search(r"when calling negate\([^)\n]*\)", outcome.stdout)
    assert str(FIXTURE) in outcome.stdout


def test_recipe_without_a_path_checks_the_shipped_library():
    """R-LIB-071: with no PATH the recipe checks agent-fleet-lib/scripts instead of passing with nothing checked."""
    shown = subprocess.run(["just", "--show", "check-crosshair"], cwd=ROOT, capture_output=True, text=True,
                           check=True, timeout=30).stdout
    assert 'check-crosshair PATH="agent-fleet-lib/scripts":' in shown
    assert "exit 0" not in shown
