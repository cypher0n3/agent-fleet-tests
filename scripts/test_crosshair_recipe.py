"""The CrossHair recipe, `just check-crosshair`.

Serves the gate's contract step (specification agent-fleet-lib: The Gate, step 6) and R-LIB-071: the symbolic
checker reports an input that breaks a function contract, and passes when none does.
"""

import re
import subprocess

from pytest_bdd import scenario

from tests.scripts.steps.g08 import FIXTURE, ROOT, run_recipe

pytest_plugins = ["tests.scripts.steps.g06", "tests.scripts.steps.g08"]

FEATURE = "lib/repository_and_gate.feature"


@scenario(FEATURE, "The symbolic checker finds no input that breaks a contract")
def test_a_sound_contract_passes_the_symbolic_check():
    """R-LIB-071: a contract that holds passes the symbolic check."""


@scenario(FEATURE, "The symbolic checker finds an input that breaks a contract")
def test_a_broken_contract_fails_the_symbolic_check():
    """R-LIB-071: a contract that some input breaks fails and shows that input."""


def test_fixture_with_broken_postcondition_fails_the_recipe():
    """R-LIB-071: the broken-contract fixture fails check-crosshair and names a breaking input."""
    outcome = run_recipe(FIXTURE)
    assert outcome.returncode == 1
    assert re.search(r"when calling negate\([^)\n]*\)", outcome.stdout)
    assert str(FIXTURE) in outcome.stdout


def test_full_library_recipe_checks_every_shipped_scripts_folder():
    """R-LIB-071: the full-library recipe checks every shipped scripts folder, not nothing."""
    shown = subprocess.run(["just", "--show", "check-crosshair-all"], cwd=ROOT, capture_output=True, text=True,
                           check=True, timeout=30).stdout
    assert "*/SKILL.md" in shown and "/scripts" in shown
    assert "exit 0" not in shown


def test_state_machine_module_passes_the_recipe():
    """R-LIB-071: machine.py, whose methods raise MachineError, passes check-crosshair with no counterexample."""
    outcome = run_recipe(ROOT / "agent-fleet-lib" / "scripts" / "agent_fleet_lib" / "machine.py")
    assert not outcome.returncode, outcome.stdout + outcome.stderr
