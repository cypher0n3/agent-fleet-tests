"""Shared fixtures for the lib tests."""
import sys
from pathlib import Path

import pytest
from pytest_bdd import parsers, then

# The library is shipped as a folder of scripts, not an installed package, so tests put it on the module path.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "agent-fleet-lib" / "scripts"))


@pytest.fixture(name="context")
def fixture_context():
    """Return the values one scenario passes from step to step."""
    return {}


@then(parsers.parse("the exit code is {code:d}"))
def then_exit_code(context, code):
    """The result is the code, or the row that holds it."""
    result = context["result"]
    assert (result["code"] if isinstance(result, dict) else result) == code
